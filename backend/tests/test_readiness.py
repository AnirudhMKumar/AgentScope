"""PostgreSQL readiness endpoint tests."""

from collections.abc import Generator
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError

from app.db.session import get_db_session
from app.main import create_app


@pytest.mark.anyio
async def test_ready_verifies_postgresql_connection(client: AsyncClient) -> None:
    response = await client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "connected"}


class UnavailableSession:
    """Session double that fails the exact readiness query."""

    def execute(self, *_args: Any, **_kwargs: Any) -> None:
        raise OperationalError("SELECT 1", {}, ConnectionError("database unavailable"))


def unavailable_session() -> Generator[UnavailableSession, None, None]:
    yield UnavailableSession()


@pytest.mark.anyio
async def test_ready_fails_with_standard_error_when_postgresql_is_unavailable() -> None:
    app = create_app()
    app.dependency_overrides[get_db_session] = unavailable_session
    transport = ASGITransport(app=app, raise_app_exceptions=False)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "database_unavailable",
            "message": "PostgreSQL is unavailable.",
            "details": None,
        }
    }
