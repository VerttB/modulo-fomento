from uuid import UUID
import importlib.util
from pathlib import Path

import httpx
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from src.commands import preencher_imagens_pesquisadores as command
from src.core.enums import PesquisadorStatus
from src.models import FotoPesquisador, Pesquisador, TerritorioIdentidade
from src.schemas.pesquisador import PesquisadorRead
from src.services.ingest_lookup import _extrair_perfil_completo


@pytest.fixture
def ambiente(monkeypatch):
    engine = create_engine("sqlite://")
    TerritorioIdentidade.__table__.create(engine)
    Pesquisador.__table__.create(engine)
    FotoPesquisador.__table__.create(engine)
    monkeypatch.setattr(command, "SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr(command.settings, "simcc_researchers_url", "https://simcc.test/researchers")
    monkeypatch.setattr(command.settings, "simcc_researchers_v2_url", "https://simcc.test/v2/researcher")
    requests = []
    responses = []
    client_class = httpx.Client

    def responder(request):
        requests.append(request)
        return responses.pop(0)

    monkeypatch.setattr(command.httpx, "Client", lambda **kw: client_class(
        transport=httpx.MockTransport(responder), **kw
    ))
    with Session(engine) as db:
        db.add_all([
            Pesquisador(id=UUID(int=(10 << 124) + 1), lattes="111", nome="Já aprovado", cidade="Salvador",
                        status=PesquisadorStatus.APROVADO),
            Pesquisador(id=UUID(int=(10 << 124) + 2), lattes="222", nome="Outro"),
            Pesquisador(id=UUID(int=(10 << 124) + 3), lattes="333", imagem="https://local.test/existente.jpg"),
            Pesquisador(id=UUID(int=(10 << 124) + 4), nome="Sem Lattes"),
        ])
        db.commit()
    yield engine, requests, responses
    engine.dispose()


def test_todos_cadastros_e_retomada_apos_falha(ambiente, tmp_path):
    engine, requests, responses = ambiente
    checkpoint = tmp_path / "imagens.json"
    responses.extend([httpx.Response(200, headers={"content-type": "image/jpeg"}), httpx.Response(503)])
    assert command.executar(checkpoint, tamanho_lote=1) == 1
    assert command.ler_checkpoint(checkpoint)["ultimo_id"] == str(UUID(int=(10 << 124) + 1))
    responses.append(httpx.Response(404))
    assert command.executar(checkpoint, tamanho_lote=1) == 0
    assert [request.url.path for request in requests] == [
        "/v2/researcher/111/image", "/v2/researcher/222/image", "/v2/researcher/222/image"
    ]
    with Session(engine) as db:
        first = db.get(Pesquisador, UUID(int=(10 << 124) + 1))
        assert first.imagem == "https://simcc.test/v2/researcher/111/image"
        assert (first.nome, first.cidade, first.status) == ("Já aprovado", "Salvador", PesquisadorStatus.APROVADO)
        assert PesquisadorRead.model_validate(first).imagem == first.imagem
        assert db.get(Pesquisador, UUID(int=(10 << 124) + 2)).imagem is None
        assert db.get(Pesquisador, UUID(int=(10 << 124) + 3)).imagem == "https://local.test/existente.jpg"
    assert command.ler_checkpoint(checkpoint)["concluido"] is True
    assert command.executar(checkpoint) == 0
    assert len(requests) == 3


def test_reutiliza_foto_antiga(ambiente, tmp_path):
    engine, requests, responses = ambiente
    with Session(engine) as db:
        db.add(FotoPesquisador(pesquisador_id=UUID(int=(10 << 124) + 1), url="https://antiga.test/111.jpg"))
        db.commit()
    responses.append(httpx.Response(404))
    assert command.executar(tmp_path / "checkpoint.json") == 0
    assert [request.url.path for request in requests] == ["/v2/researcher/222/image"]
    with Session(engine) as db:
        assert db.get(Pesquisador, UUID(int=(10 << 124) + 1)).imagem == "https://antiga.test/111.jpg"


@pytest.mark.parametrize("response", [
    httpx.Response(200, text="<html>indisponível</html>"),
    httpx.Response(200, json={"lattes_id": "outro", "image": "https://simcc.test/outro.jpg"}),
])
def test_resposta_invalida_nao_avanca_cursor(ambiente, tmp_path, response):
    _, _, responses = ambiente
    responses.append(response)
    checkpoint = tmp_path / "checkpoint.json"
    assert command.executar(checkpoint) == 1
    assert command.ler_checkpoint(checkpoint)["ultimo_id"] is None


@pytest.mark.parametrize("value", ["javascript:alert(1)", "https:///sem-host", "https://site.test/a\nb.jpg"])
def test_imagem_insegura_e_marca_de_instituicao_nao_sao_fotos(value):
    profile = _extrair_perfil_completo({
        "name": "Pessoa", "image_university": "https://site.test/logo.png", "image": value,
    })
    assert profile[3] is None


def test_pesquisador_sem_nome_tambem_recebe_imagem(ambiente, tmp_path):
    engine, requests, responses = ambiente
    with Session(engine) as db:
        item = db.get(Pesquisador, UUID(int=(10 << 124) + 1))
        item.nome = None
        db.commit()
    responses.extend([httpx.Response(200, headers={"content-type": "image/png"}), httpx.Response(404)])
    assert command.executar(tmp_path / "checkpoint.json") == 0
    assert requests[0].url.path == "/v2/researcher/111/image"
    with Session(engine) as db:
        assert db.get(Pesquisador, UUID(int=(10 << 124) + 1)).imagem.endswith("/111/image")


def test_migration_preserva_fotos_existentes():
    metadata = MetaData()
    TerritorioIdentidade.__table__.to_metadata(metadata)
    previous = Pesquisador.__table__.to_metadata(metadata)
    previous._columns.remove(previous.c.imagem)
    FotoPesquisador.__table__.to_metadata(metadata)
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    path = Path(__file__).parents[1] / "migrations/versions/0019_pesquisador_imagem_adiciona_imagem_ao_pesquisador.py"
    spec = importlib.util.spec_from_file_location("migration_imagem", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO pesquisadores (id, lattes) VALUES ('abc', '111')"))
        connection.execute(text("INSERT INTO fotos_pesquisadores (id, pesquisador_id, url) VALUES ('def', 'abc', 'https://simcc.test/111.jpg')"))
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
        assert connection.scalar(text("SELECT imagem FROM pesquisadores")) == "https://simcc.test/111.jpg"
        assert connection.scalar(text("SELECT count(*) FROM fotos_pesquisadores")) == 1
    engine.dispose()
