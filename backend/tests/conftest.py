"""Shared test fixtures for the platform and observability modules."""

from collections.abc import AsyncGenerator, Generator
from pathlib import Path

import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from alembic import command
from app.db.session import get_engine
from app.main import create_app

BACKEND_ROOT = Path(__file__).resolve().parents[1]
BUSINESS_TABLES = ("artifacts", "events", "spans", "traces", "sessions", "agents", "projects")


def alembic_config() -> Config:
    config = Config(BACKEND_ROOT / "alembic.ini")
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    return config


@pytest.fixture
def anyio_backend() -> str:
    """Run async API tests on the installed asyncio backend only."""
    return "asyncio"


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an in-process client with exceptions rendered as responses."""
    transport = ASGITransport(app=create_app(), raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


@pytest.fixture
def clean_database() -> Generator[None, None, None]:
    """Migrate to head and isolate a PostgreSQL integration test's business rows."""
    command.upgrade(alembic_config(), "head")
    table_list = ", ".join(BUSINESS_TABLES)
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE TABLE {table_list} CASCADE"))
    yield
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE TABLE {table_list} CASCADE"))
