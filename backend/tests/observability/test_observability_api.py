"""PostgreSQL-backed Phase 2 API, ingestion, projection, and summary tests."""

from copy import deepcopy
from typing import Any, get_args, get_type_hints
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.db.session import get_db_session
from app.observability.api.dependencies import get_observability_service
from simulator.fixtures import FIXTURE_SEED, build_events

pytestmark = pytest.mark.integration


def test_observability_transaction_commits_before_response() -> None:
    annotation = get_type_hints(get_observability_service, include_extras=True)["session"]
    dependency = get_args(annotation)[1]
    assert dependency.dependency is get_db_session
    assert dependency.scope == "function"


async def create_context(client: AsyncClient, suffix: str = "test") -> tuple[UUID, UUID, UUID]:
    project_response = await client.post(
        "/api/v1/projects",
        json={"name": "Test Project", "slug": f"project-{suffix}", "description": "test"},
    )
    assert project_response.status_code == 201, project_response.text
    project_id = UUID(project_response.json()["id"])
    agent_response = await client.post(
        f"/api/v1/projects/{project_id}/agents",
        json={
            "name": "Simulator",
            "kind": "simulated",
            "adapter_name": "test-adapter",
            "adapter_version": "1.0.0",
            "configuration_snapshot": {"safe": True},
        },
    )
    assert agent_response.status_code == 201, agent_response.text
    agent_id = UUID(agent_response.json()["id"])
    session_response = await client.post(
        f"/api/v1/projects/{project_id}/sessions",
        json={
            "agent_id": str(agent_id),
            "external_session_id": f"external-{suffix}",
            "task_name": "deterministic-passing-fixture",
            "seed": FIXTURE_SEED,
        },
    )
    assert session_response.status_code == 201, session_response.text
    return project_id, agent_id, UUID(session_response.json()["id"])


def message_event(
    project_id: UUID,
    agent_id: UUID,
    session_id: UUID,
    sequence: int,
    event_id: UUID | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "event_id": str(event_id or uuid4()),
        "project_id": str(project_id),
        "session_id": str(session_id),
        "trace_id": None,
        "span_id": None,
        "parent_span_id": None,
        "sequence": sequence,
        "occurred_at": f"2026-07-18T10:30:{sequence % 60:02d}Z",
        "event_type": "message.sent",
        "source": {"name": "test-adapter", "version": "1.0.0"},
        "actor": {"agent_id": str(agent_id), "role": "coding-agent"},
        "status": "succeeded",
        "correlation": {"caused_by_event_id": None, "artifact_ids": []},
        "attributes": {},
        "payload": {
            "message_id": str(uuid4()),
            "sender_role": "agent",
            "recipient_role": "user",
            "content_summary": f"safe message {sequence}",
        },
    }


@pytest.mark.anyio
async def test_project_agent_session_crud_and_slug_conflict(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "crud")

    assert (await client.get("/api/v1/projects")).json()[0]["id"] == str(project_id)
    assert (await client.get(f"/api/v1/projects/{project_id}/agents/{agent_id}")).status_code == 200
    session = await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")
    assert session.status_code == 200
    assert session.json()["summary"] == {
        "status": "created",
        "agent_id": str(agent_id),
        "agent_name": "Simulator",
        "started_at": None,
        "ended_at": None,
        "duration_ms": None,
        "event_count": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cached_tokens": 0,
        "costs_by_currency": {},
    }

    conflict = await client.post(
        "/api/v1/projects",
        json={"name": "Duplicate", "slug": "project-crud", "description": "test"},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "project_slug_conflict"


@pytest.mark.anyio
async def test_fixture_ingestion_projects_lifecycle_and_summary_totals(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "fixture")
    events = build_events("passing", project_id, agent_id, session_id)
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
    for event in events:
        response = await client.post(path, json=event)
        assert response.status_code == 201, response.text
        assert "received_at" in response.json()

    timeline = await client.get(path, params={"limit": 100})
    assert timeline.status_code == 200
    assert [item["sequence"] for item in timeline.json()] == list(range(1, 13))
    session = (await client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")).json()
    assert session["status"] == "succeeded"
    assert session["summary"]["event_count"] == 12
    assert session["summary"]["input_tokens"] == 150
    assert session["summary"]["output_tokens"] == 52
    assert session["summary"]["cached_tokens"] == 10
    assert session["summary"]["costs_by_currency"] == {"USD": "0.00150000"}
    assert session["summary"]["duration_ms"] == 11000
    assert "finding" not in session["summary"]
    assert "score" not in session["summary"]


@pytest.mark.anyio
async def test_idempotency_sequence_conflict_gaps_and_out_of_order_delivery(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "ordering")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
    event_20 = message_event(project_id, agent_id, session_id, 20)
    event_10 = message_event(project_id, agent_id, session_id, 10)

    assert (await client.post(path, json=event_20)).status_code == 201
    assert (await client.post(path, json=event_10)).status_code == 201
    retry = await client.post(path, json=event_20)
    assert retry.status_code == 200

    changed = deepcopy(event_20)
    changed["payload"]["content_summary"] = "changed immutable content"
    response = await client.post(path, json=changed)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "event_identity_conflict"

    reused_sequence = message_event(project_id, agent_id, session_id, 20)
    response = await client.post(path, json=reused_sequence)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "event_sequence_conflict"

    timeline = (await client.get(path)).json()
    assert [item["sequence"] for item in timeline] == [10, 20]
    assert len(timeline) == 2


@pytest.mark.anyio
async def test_url_and_actor_ownership_conflicts(client: AsyncClient, clean_database: None) -> None:
    project_id, agent_id, session_id = await create_context(client, "ownership")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
    event = message_event(project_id, agent_id, session_id, 1)

    wrong_project = deepcopy(event)
    wrong_project["project_id"] = str(uuid4())
    assert (await client.post(path, json=wrong_project)).status_code == 409
    wrong_session = deepcopy(event)
    wrong_session["session_id"] = str(uuid4())
    assert (await client.post(path, json=wrong_session)).status_code == 409
    wrong_actor = deepcopy(event)
    wrong_actor["actor"]["agent_id"] = str(uuid4())
    response = await client.post(path, json=wrong_actor)
    assert response.status_code in {404, 409}


@pytest.mark.anyio
async def test_invalid_trace_span_causal_and_artifact_references(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "references")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
    event = message_event(project_id, agent_id, session_id, 1)

    for field in ("trace_id", "span_id", "parent_span_id"):
        invalid = deepcopy(event)
        invalid[field] = str(uuid4())
        if field != "trace_id":
            invalid["trace_id"] = str(uuid4())
        assert (await client.post(path, json=invalid)).status_code == 409

    invalid_cause = deepcopy(event)
    invalid_cause["correlation"]["caused_by_event_id"] = str(uuid4())
    assert (await client.post(path, json=invalid_cause)).status_code == 409
    invalid_artifact = deepcopy(event)
    invalid_artifact["correlation"]["artifact_ids"] = [str(uuid4())]
    assert (await client.post(path, json=invalid_artifact)).status_code == 409


@pytest.mark.anyio
async def test_projection_failure_rolls_back_event_insert(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "rollback")
    event = build_events("passing", project_id, agent_id, session_id)[-1]
    event["correlation"]["caused_by_event_id"] = None
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"

    response = await client.post(path, json=event)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "session_lifecycle_conflict"
    assert (await client.get(path)).json() == []


@pytest.mark.anyio
async def test_artifact_created_is_atomic_and_readable(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "artifact")
    artifact_id = uuid4()
    event = message_event(project_id, agent_id, session_id, 1)
    event.update(
        {
            "event_type": "artifact.created",
            "status": "succeeded",
            "payload": {
                "artifact_id": str(artifact_id),
                "kind": "test-report",
                "name": "report.json",
                "media_type": "application/json",
                "sha256": "a" * 64,
                "size_bytes": 42,
                "uri_or_storage_key": "artifacts/report.json",
                "metadata": {"safe": True},
            },
        }
    )
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
    assert (await client.post(path, json=event)).status_code == 201

    artifacts_path = f"/api/v1/projects/{project_id}/sessions/{session_id}/artifacts"
    items = (await client.get(artifacts_path)).json()
    assert len(items) == 1
    assert items[0]["id"] == str(artifact_id)
    assert (await client.get(f"{artifacts_path}/{artifact_id}")).status_code == 200


@pytest.mark.anyio
async def test_payload_attributes_configuration_and_request_size_limits(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "limits")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"

    oversized_attributes = message_event(project_id, agent_id, session_id, 1)
    oversized_attributes["attributes"] = {"large": "x" * (17 * 1024)}
    response = await client.post(path, json=oversized_attributes)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "event_attributes_too_large"

    oversized_payload = message_event(project_id, agent_id, session_id, 2)
    oversized_payload.update(
        {
            "event_type": "artifact.created",
            "status": "succeeded",
            "payload": {
                "artifact_id": str(uuid4()),
                "kind": "metadata",
                "name": "bounded.json",
                "media_type": "application/json",
                "sha256": "b" * 64,
                "size_bytes": 1,
                "uri_or_storage_key": "artifacts/bounded.json",
                "metadata": {"large": "x" * (129 * 1024)},
            },
        }
    )
    response = await client.post(path, json=oversized_payload)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "event_payload_too_large"

    config_response = await client.post(
        f"/api/v1/projects/{project_id}/agents",
        json={
            "name": "Oversized",
            "kind": "simulated",
            "adapter_name": "test",
            "adapter_version": "1",
            "configuration_snapshot": {"large": "x" * (65 * 1024)},
        },
    )
    assert config_response.status_code == 413

    request_response = await client.post(
        "/api/v1/projects",
        json={"name": "Large", "slug": "large", "description": "x" * (193 * 1024)},
    )
    assert request_response.status_code == 413
    assert request_response.json()["error"]["code"] == "request_too_large"
