from pathlib import Path

from sqlalchemy.dialects import postgresql

from src.services.bolsa import _construir_consulta_bolsas
from src.services.populacao_municipios import carregar_populacao_municipios, normalizar_municipio
from src.services.territorio_identidade import listar_cidades_bahia
from src.use_cases.v1.reports.bolsas import _filtered


def test_reports_read_the_materialized_view_and_apply_filters():
    source = _filtered(2024, 2025, ["IC"], ["Salvador"], None, None, None, None, None)
    statement = source.select().compile(dialect=postgresql.dialect())

    assert "mv_bolsas_metricas" in str(statement)
    assert "ano_inicio" in str(statement)
    assert "cidade" in str(statement)


def test_bahia_population_dataset_has_all_municipalities_and_normalizes_names():
    dataset = Path(__file__).resolve().parents[1] / "data/referencias/IBGE_Cidades_Bahia.csv"
    municipalities = carregar_populacao_municipios(str(dataset))

    assert len(municipalities) == 417
    assert municipalities[normalizar_municipio("Água Fria")]["populacao_estimada"] == 14798


def test_all_bahia_cities_have_population_and_identity_territory():
    cities = listar_cidades_bahia()

    assert len(cities) == 417
    assert all(city["populacao_estimada"] for city in cities)
    assert all(city["territorio_identidade"] for city in cities)


def test_scholarship_search_covers_related_entities():
    statement = _construir_consulta_bolsas(termo="Salvador").compile(
        dialect=postgresql.dialect()
    )
    sql = str(statement).casefold()

    assert "ilike" in sql
    assert "pesquisadores" in sql
    assert "projetos" in sql
    assert "instituicoes" in sql
