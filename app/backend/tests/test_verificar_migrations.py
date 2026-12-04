import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text

from src.commands import verificar_migrations as command
from src.core.config import BACKEND_ROOT


@pytest.mark.parametrize("atualizado", [True, False])
def test_schema_gate_nao_altera_banco(monkeypatch, atualizado):
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    head = ScriptDirectory.from_config(config).get_current_head()
    version = head if atualizado else "0018_foto_pesquisador"
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)"))
        connection.execute(text("INSERT INTO alembic_version VALUES (:version)"), {"version": version})
    monkeypatch.setattr(command, "engine", engine)
    if atualizado:
        command.main()
    else:
        with pytest.raises(SystemExit, match="Deploy bloqueado"):
            command.main()
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == version
    engine.dispose()
