from datetime import date
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.core.database import get_db
from src.core.enums import BolsaStatus, PesquisadorStatus
from src.main import app
from src.models import Bolsa, Instituicao, Pesquisador, Projeto


@pytest.fixture
def client():
    # Banco efêmero próprio: não usa a conexão configurada nem migrations.
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    with engine.begin() as connection:
        for statement in (
            "CREATE TABLE areas_conhecimento (id TEXT, pai_id TEXT, tipo TEXT, termo TEXT, termo_normalizado TEXT)",
            "CREATE TABLE projetos (id TEXT PRIMARY KEY, nome TEXT, resumo TEXT, busca TEXT, area_conhecimento_id TEXT)",
            "CREATE TABLE instituicoes (id TEXT PRIMARY KEY, nome TEXT, cep TEXT, sigla TEXT)",
            "CREATE TABLE territorios_identidade (id TEXT, nome TEXT, nome_normalizado TEXT)",
            "CREATE TABLE pesquisadores (id TEXT PRIMARY KEY, nome TEXT, lattes TEXT, imagem TEXT, cidade TEXT, territorio_identidade_id TEXT, status TEXT)",
            "CREATE TABLE bolsas (id TEXT PRIMARY KEY, pesquisador_id TEXT, projeto_id TEXT, instituicao_id TEXT, modalidade TEXT, nome_curso TEXT, quando_iniciou DATE, quando_terminou DATE, data_saida_pesquisador DATE, cep_referencia TEXT, ingestao_id TEXT, linha_origem INTEGER, is_conflict BOOLEAN, status TEXT)",
        ):
            connection.exec_driver_sql(statement)
    with Session(engine) as db:
        db.add(Projeto(id=UUID(int=10), nome="Projeto"))
        db.add(Instituicao(id=UUID(int=20), nome="Universidade"))
        for number in (1, 2, 3):
            db.add(Pesquisador(id=UUID(int=number), nome=f"Pessoa {number}", status=PesquisadorStatus.PENDENTE))
        for number, researcher, modality, status in (
            (100, 1, "IC", BolsaStatus.REGULAR),
            (101, 1, "Mestrado", BolsaStatus.RESOLVIDA),
            (102, 2, "IC", BolsaStatus.REGULAR),
            (103, 2, "IC", BolsaStatus.PENDENTE_REVISAO),
            (104, 3, "IC", BolsaStatus.REGULAR),
            (105, 1, "IC", BolsaStatus.DESCARTADA),
        ):
            db.add(Bolsa(id=UUID(int=number), pesquisador_id=UUID(int=researcher),
                         projeto_id=UUID(int=10), instituicao_id=UUID(int=20),
                         modalidade=modality, quando_iniciou=date(2020, 1, 1), status=status))
        db.commit()

    def override_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def test_ids_multiplos_com_modalidade_e_paginacao(client):
    params = [("pesquisador_id", str(UUID(int=1))), ("pesquisador_id", str(UUID(int=2))),
              ("modalidade", "IC"), ("page", "1"), ("size", "1")]
    first = client.get("/api/v1/bolsas/", params=params)
    assert first.status_code == 200
    data = first.json()
    assert data["total"] == 2
    assert data["pages"] == 2
    assert data["items"][0]["id"] == str(UUID(int=100))
    second = client.get("/api/v1/bolsas/", params=[(k, "2" if k == "page" else v) for k, v in params])
    assert second.status_code == 200
    assert second.json()["items"][0]["id"] == str(UUID(int=102))


def test_id_unico_conflitos_e_descartadas(client):
    response = client.get("/api/v1/bolsas/", params={"pesquisador_id": str(UUID(int=2)), "incluir_conflitos": "true"})
    assert response.status_code == 200
    assert {item["status"] for item in response.json()["items"]} == {"REGULAR", "PENDENTE_REVISAO"}
    response = client.get("/api/v1/bolsas/", params={"pesquisador_id": str(UUID(int=1)), "incluir_conflitos": "true"})
    assert response.json()["total"] == 2
    assert all(item["status"] != "DESCARTADA" for item in response.json()["items"])


def test_sem_ids_preserva_consulta_e_uuid_inexistente_nao_traz_outros(client):
    assert client.get("/api/v1/bolsas/").json()["total"] == 4
    assert client.get("/api/v1/bolsas/", params={"pesquisador_id": str(UUID(int=999))}).json()["total"] == 0


@pytest.mark.parametrize("params", [
    {"pesquisador_id": "invalido"}, {"page": 0}, {"size": 101},
    [("pesquisador_id", str(UUID(int=1)))] * 101,
])
def test_parametros_invalidos_retornam_422(client, params):
    assert client.get("/api/v1/bolsas/", params=params).status_code == 422
