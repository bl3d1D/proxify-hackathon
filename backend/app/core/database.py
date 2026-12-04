"""Synchronous SQLAlchemy sessions.

SQLite is a local file. A synchronous ``Session`` is the unit of work for one
request: it loads rows, tracks changes, and commits once. Async sessions would
not make this faster, and calling blocking SQLite code inside an ``async def``
route would stall the event loop. FastAPI runs plain ``def`` routes in a
worker thread, which matches this session.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings

SessionLocal: sessionmaker[Session] | None = None


def ensure_sqlite_parent(database_url: str) -> None:
    """Create the directory for a file-backed SQLite URL.

    ``sqlite3`` does not create missing parent directories, so the first boot
    would fail before Alembic could create the file.
    """

    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return
    raw_path = database_url[len(prefix) :]
    if raw_path in {"", ":memory:"}:
        return
    Path(raw_path).expanduser().parent.mkdir(parents=True, exist_ok=True)


def init_engine(settings: Settings) -> Engine:
    global SessionLocal
    ensure_sqlite_parent(settings.database_url)
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    return engine


@contextmanager
def session_scope() -> Iterator[Session]:
    if SessionLocal is None:
        raise RuntimeError("Database engine is not initialized.")
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_session() -> Iterator[Session]:
    with session_scope() as session:
        yield session
