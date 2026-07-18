"""Settings validation tests."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def valid_settings() -> dict[str, object]:
    return {
        "DATABASE_URL": "postgresql+psycopg://user:password@localhost:5432/database",
        "POSTGRES_USER": "user",
        "POSTGRES_PASSWORD": "password",
        "POSTGRES_DB": "database",
        "POSTGRES_PORT": 5432,
        "POSTGRES_HOST": "localhost",
        "SECRET_KEY": "test-secret-key-long-enough",
    }


def test_settings_accept_valid_postgresql_configuration() -> None:
    settings = Settings(_env_file=None, **valid_settings())

    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.postgres_port == 5432
    assert settings.secret_key.get_secret_value() == "test-secret-key-long-enough"


def test_settings_reject_non_postgresql_database_url() -> None:
    values = valid_settings()
    values["DATABASE_URL"] = "sqlite:///local.db"

    with pytest.raises(ValidationError, match="postgresql\\+psycopg"):
        Settings(_env_file=None, **values)


def test_settings_reject_invalid_postgresql_port() -> None:
    values = valid_settings()
    values["POSTGRES_PORT"] = 0

    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)
