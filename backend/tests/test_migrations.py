"""Alembic baseline, observability, and review migration smoke tests."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import inspect

from alembic import command
from app.db.session import get_engine

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PHASE2_TABLES = {"projects", "agents", "sessions", "traces", "spans", "events", "artifacts"}
PHASE4_TABLES = PHASE2_TABLES | {"review_runs", "review_findings"}
PHASE5_TABLES = PHASE4_TABLES | {"benchmarks", "benchmark_runs", "metrics", "scores"}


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
        assert set(inspect(get_engine()).get_table_names()) <= {"alembic_version"}
    finally:
        command.upgrade(config, "head")


@pytest.mark.integration
def test_phase2_migration_contains_only_observability_tables() -> None:
    config = alembic_config()
    command.downgrade(config, "0001_phase1_baseline")
    command.upgrade(config, "0002_phase2_observability")
    assert set(inspect(get_engine()).get_table_names()) == PHASE2_TABLES | {"alembic_version"}
    command.upgrade(config, "head")


@pytest.mark.integration
def test_phase4_migration_upgrades_and_downgrades_review_tables() -> None:
    config = alembic_config()
    command.downgrade(config, "0002_phase2_observability")
    command.upgrade(config, "0004_phase4_evidence_integrity")
    assert set(inspect(get_engine()).get_table_names()) == PHASE4_TABLES | {"alembic_version"}
    foreign_keys = {
        item["name"] for item in inspect(get_engine()).get_foreign_keys("review_findings")
    }
    assert {
        "fk_review_findings_run_session_project_review_runs",
        "fk_review_findings_claim_session_project_events",
        "fk_review_findings_test_session_project_events",
    } <= foreign_keys
    command.downgrade(config, "0002_phase2_observability")
    assert set(inspect(get_engine()).get_table_names()) == PHASE2_TABLES | {"alembic_version"}
    command.upgrade(config, "head")


@pytest.mark.integration
def test_phase5_migration_upgrades_and_downgrades_benchmark_tables() -> None:
    config = alembic_config()
    command.downgrade(config, "0004_phase4_evidence_integrity")
    command.upgrade(config, "head")
    inspector = inspect(get_engine())
    assert set(inspector.get_table_names()) == PHASE5_TABLES | {"alembic_version"}
    assert {
        "fk_benchmark_runs_benchmark_project_benchmarks",
        "fk_benchmark_runs_session_project_sessions",
    } <= {item["name"] for item in inspector.get_foreign_keys("benchmark_runs")}
    assert "ix_benchmark_runs_session_created" in {
        item["name"] for item in inspector.get_indexes("benchmark_runs")
    }
    command.downgrade(config, "0004_phase4_evidence_integrity")
    assert set(inspect(get_engine()).get_table_names()) == PHASE4_TABLES | {"alembic_version"}
    command.upgrade(config, "head")
