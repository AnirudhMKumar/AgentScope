"""Alembic baseline smoke tests."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import inspect

from alembic import command
from app.db.session import get_engine

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def alembic_config() -> Config:
    config = Config(BACKEND_ROOT / "alembic.ini")
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    return config


@pytest.mark.integration
def test_baseline_migration_upgrades_and_downgrades_without_business_tables() -> None:
    config = alembic_config()

    command.downgrade(config, "base")
    command.upgrade(config, "head")
    try:
        tables = set(inspect(get_engine()).get_table_names())
        assert tables <= {"alembic_version"}
    finally:
        command.downgrade(config, "base")
