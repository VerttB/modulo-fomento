from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory

from src.core.config import BACKEND_ROOT
from src.core.database import engine


def main() -> None:
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    esperado = set(ScriptDirectory.from_config(config).get_heads())
    with engine.connect() as connection:
        atual = set(MigrationContext.configure(connection).get_current_heads())
    if atual != esperado:
        raise SystemExit(
            f"Deploy bloqueado: banco nas revisões {sorted(atual)}, aplicação exige {sorted(esperado)}. "
            "Revise e aplique as migrations manualmente."
        )
    print("Schema atualizado; deploy liberado.")


if __name__ == "__main__":
    main()
