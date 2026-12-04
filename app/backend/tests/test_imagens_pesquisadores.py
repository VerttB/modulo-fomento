from uuid import UUID
import importlib.util
from pathlib import Path

import httpx
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from src.commands import preencher_imagens_pesquisadores as command
from src.core.enums import PesquisadorStatus
from src.models import FotoPesquisador, Pesquisador, TerritorioIdentidade
from src.schemas.pesquisador import PesquisadorRead
from src.services.simcc_imagem import montar_url_imagem


def id_teste(number):
    return UUID(int=(10 << 124) + number)


@pytest.fixture
def ambiente(monkeypatch):
    engine = create_engine("sqlite://")
    TerritorioIdentidade.__table__.create(engine)
    Pesquisador.__table__.create(engine)
    monkeypatch.setattr(command, "SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr(command.settings, "simcc_researchers_v2_url", "https://simcc.test/v2/researcher")

    def proibir_http(*args, **kwargs):
        pytest.fail("Preencher URLs não deve fazer requisições HTTP")
    monkeypatch.setattr(httpx.Client, "send", proibir_http)
    with Session(engine) as db:
        db.add_all([
            Pesquisador(id=id_teste(1), lattes="111", nome="Já aprovado", cidade="Salvador",
                        status=PesquisadorStatus.APROVADO),
            Pesquisador(id=id_teste(2), lattes="222", nome=None),
            Pesquisador(id=id_teste(3), lattes="333", imagem="https://local.test/existente.jpg"),
            Pesquisador(id=id_teste(4), nome="Sem Lattes"),
            Pesquisador(id=id_teste(5), lattes=" ", nome="Lattes vazio"),
        ])
        db.commit()
    yield engine
    engine.dispose()


def test_preenche_urls_sem_http_e_preserva_dados(ambiente):
    assert command.executar(tamanho_lote=1) == 0
    with Session(ambiente) as db:
        first = db.get(Pesquisador, id_teste(1))
        assert first.imagem == "https://simcc.test/v2/researcher/111/image"
        assert (first.nome, first.cidade, first.status) == ("Já aprovado", "Salvador", PesquisadorStatus.APROVADO)
        assert PesquisadorRead.model_validate(first).imagem == first.imagem
        assert db.get(Pesquisador, id_teste(2)).imagem.endswith("/222/image")
        assert db.get(Pesquisador, id_teste(3)).imagem == "https://local.test/existente.jpg"
        assert db.get(Pesquisador, id_teste(4)).imagem is None
        assert db.get(Pesquisador, id_teste(5)).imagem is None
    assert command.executar() == 0


def test_falha_retoma_pelos_registros_ainda_vazios(ambiente, monkeypatch):
    original = command.preencher_lote_imagens
    calls = []
    def falhar_segundo_lote(db, tamanho):
        calls.append(1)
        if len(calls) == 2:
            raise SQLAlchemyError("falha simulada")
        return original(db, tamanho)
    with monkeypatch.context() as patch:
        patch.setattr(command, "preencher_lote_imagens", falhar_segundo_lote)
        assert command.executar(tamanho_lote=1) == 1
    with Session(ambiente) as db:
        assert db.get(Pesquisador, id_teste(1)).imagem is not None
        assert db.get(Pesquisador, id_teste(2)).imagem is None
    assert command.executar(tamanho_lote=1) == 0
    with Session(ambiente) as db:
        assert db.get(Pesquisador, id_teste(2)).imagem.endswith("/222/image")


def test_lote_sem_commit_nao_grava_parcialmente(ambiente, monkeypatch):
    def falhar_commit(self):
        raise SQLAlchemyError("commit indisponível")
    with monkeypatch.context() as patch:
        patch.setattr(Session, "commit", falhar_commit)
        assert command.executar(tamanho_lote=100) == 1
    with Session(ambiente) as db:
        assert db.get(Pesquisador, id_teste(1)).imagem is None
        assert db.get(Pesquisador, id_teste(2)).imagem is None


def test_url_escapa_lattes_e_remove_espacos(ambiente):
    assert montar_url_imagem(" 111/222 ") == "https://simcc.test/v2/researcher/111%2F222/image"


@pytest.mark.parametrize("base", ["", "javascript:alert(1)", "https:///sem-host"])
def test_base_invalida_nao_preenche_imagens(ambiente, monkeypatch, base):
    monkeypatch.setattr(command.settings, "simcc_researchers_v2_url", base)
    with pytest.raises(ValueError):
        command.executar()
    with Session(ambiente) as db:
        assert db.get(Pesquisador, id_teste(1)).imagem is None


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
