"""Deterministic simulator fixture and architecture-boundary tests."""

from pathlib import Path
from uuid import UUID

import pytest

from simulator.client import _project_slug
from simulator.fixtures import FIXTURE_SEED, build_events

PROJECT_ID = UUID("11111111-1111-4111-8111-111111111111")
AGENT_ID = UUID("22222222-2222-4222-8222-222222222222")
SESSION_ID = UUID("33333333-3333-4333-8333-333333333333")


@pytest.mark.parametrize("scenario", ["passing", "contradiction"])
def test_fixture_is_deterministic_and_canonically_ordered(scenario: str) -> None:
    first = build_events(scenario, PROJECT_ID, AGENT_ID, SESSION_ID)
    second = build_events(scenario, PROJECT_ID, AGENT_ID, SESSION_ID)

    assert first == second
    assert [event["sequence"] for event in first] == list(range(1, 13))
    assert [event["occurred_at"] for event in first] == sorted(
        event["occurred_at"] for event in first
    )
    assert sum(event["event_type"] == "test.run.completed" for event in first) == 1
    assert first[0]["payload"]["seed"] == FIXTURE_SEED
    assert first[-1]["event_type"] == "session.completed"


def test_passing_and_contradiction_fixtures_differ_only_in_expected_test_evidence() -> None:
    passing = build_events("passing", PROJECT_ID, AGENT_ID, SESSION_ID)
    contradiction = build_events("contradiction", PROJECT_ID, AGENT_ID, SESSION_ID)
    passing_test = next(item for item in passing if item["event_type"] == "test.run.completed")
    failed_test = next(item for item in contradiction if item["event_type"] == "test.run.completed")

    assert passing_test["status"] == "succeeded"
    assert passing_test["payload"]["failed_count"] == 0
    assert failed_test["status"] == "failed"
    assert failed_test["payload"]["failed_count"] == 1
    assert (
        next(item for item in contradiction if item["event_type"] == "agent.claim")["payload"][
            "claim_type"
        ]
        == "tests_passed"
    )


def test_simulator_client_has_no_private_persistence_imports() -> None:
    source = (Path(__file__).resolve().parents[2] / "simulator" / "client.py").read_text()

    assert "import httpx" in source
    assert "app.observability" not in source
    assert "sqlalchemy" not in source
    assert "get_db_session" not in source


def test_simulator_project_namespace_is_isolated_and_slug_safe() -> None:
    assert _project_slug(None) == "agentscope-simulator"
    assert _project_slug("playwright-desktop-1") == ("agentscope-simulator-playwright-desktop-1")
    with pytest.raises(ValueError):
        _project_slug("Not Normalized")
