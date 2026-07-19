"""Alembic baseline and Phase 2 migration smoke tests."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import inspect

from alembic import command
from app.db.session import get_engine

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PHASE2_TABLES = {"projects", "agents", "sessions", "traces", "spans", "events", "artifacts"}


def alembic_config() -> Config:
    config = Config(BACKEND_ROOT / "alembic.ini")
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    return config


@pytest.mark.integration
def test_baseline_migration_upgrades_and_downgrades_without_business_tables() -> None:
    config = alembic_config()
    command.downgrade(config, "base")
    command.upgrade(config, "0001_phase1_baseline")
    try:
        tables = set(inspect(get_engine()).get_table_names())
        assert tables <= {"alembic_version"}
    finally:
        command.upgrade(config, "head")


@pytest.mark.integration
def test_phase2_migration_upgrades_and_downgrades_observability_tables() -> None:
    config = alembic_config()
    command.downgrade(config, "0001_phase1_baseline")
    command.upgrade(config, "head")
    assert set(inspect(get_engine()).get_table_names()) == PHASE2_TABLES | {"alembic_version"}

    command.downgrade(config, "0001_phase1_baseline")
    assert set(inspect(get_engine()).get_table_names()) <= {"alembic_version"}
    command.upgrade(config, "head")
