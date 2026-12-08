from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.factory import create_app


@pytest.fixture
def client(tmp_path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """HTTP client for the app.

    Recent httpx ASGI transports are async-only. ``TestClient`` is the
    synchronous httpx client FastAPI provides for ``def`` routes, so the tests
    stay ordinary pytest functions.
    """

    database_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    monkeypatch.setenv("LLM_ENABLED", "false")
    get_settings.cache_clear()
    app = create_app()
    with TestClient(app) as http:
        yield http
    get_settings.cache_clear()
