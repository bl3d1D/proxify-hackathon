"""Apply Alembic revisions to the configured database."""

from pathlib import Path

from alembic.config import Config

from alembic import command
from app.core.database import ensure_sqlite_parent

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def upgrade_database(database_url: str) -> None:
    ensure_sqlite_parent(database_url)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "head")
