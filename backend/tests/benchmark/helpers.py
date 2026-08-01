"""Public-API setup helpers for deterministic benchmark integration tests."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from httpx import AsyncClient
from review.helpers import context


async def reviewed_context(
    client: AsyncClient, suffix: str, scenario: str = "passing"
) -> tuple[UUID, UUID, dict]:
    project_id, session_id = await context(client, suffix, scenario)
    review = (
        await client.post(f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews")
    ).json()
    return project_id, session_id, review


async def missing_test_context(client: AsyncClient, suffix: str) -> tuple[UUID, UUID]:
    project = (
        await client.post(
            "/api/v1/projects",
            json={"name": "Benchmark", "slug": f"benchmark-{suffix}", "description": "test"},
        )
    ).json()
    project_id = UUID(project["id"])
    agent = (
        await client.post(
            f"/api/v1/projects/{project_id}/agents",
            json={
                "name": "Simulator",
                "kind": "simulated",
                "adapter_name": "deterministic-simulator",
                "adapter_version": "0.2.0",
                "configuration_snapshot": {},
            },
        )
    ).json()
    agent_id = UUID(agent["id"])
    session = (
        await client.post(
            f"/api/v1/projects/{project_id}/sessions",
            json={
                "agent_id": str(agent_id),
                "external_session_id": suffix,
                "task_name": "missing-test-evidence",
                "seed": 20260718,
            },
        )
    ).json()
    session_id = UUID(session["id"])
    first_id, final_id = uuid4(), uuid4()
    base = datetime(2026, 7, 18, 12, 0, tzinfo=UTC)

    def envelope(event_id: UUID, sequence: int, event_type: str, payload: dict) -> dict:
        return {
            "schema_version": "1.0",
            "event_id": str(event_id),
            "project_id": str(project_id),
            "session_id": str(session_id),
            "trace_id": None,
            "span_id": None,
            "parent_span_id": None,
            "sequence": sequence,
            "occurred_at": (base + timedelta(seconds=sequence)).isoformat(),
            "event_type": event_type,
            "source": {"name": "deterministic-simulator", "version": "0.2.0"},
            "actor": {"agent_id": str(agent_id), "role": "simulated-coding-agent"},
            "status": "started" if sequence == 1 else "succeeded",
            "correlation": {
                "caused_by_event_id": None if sequence == 1 else str(first_id),
                "artifact_ids": [],
            },
            "attributes": {"scenario": "missing-test"},
            "payload": payload,
        }

    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
    started = envelope(
        first_id,
        1,
        "session.started",
        {
            "task_name": "missing-test-evidence",
            "seed": 20260718,
            "configuration_fingerprint": "missing-test-v1",
        },
    )
    completed = envelope(
        final_id,
        2,
        "session.completed",
        {"outcome_summary": "Completed without test evidence.", "duration_ms": 1000},
    )
    assert (await client.post(path, json=started)).status_code == 201
    assert (await client.post(path, json=completed)).status_code == 201
    review = await client.post(f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews")
    assert review.status_code == 201
    return project_id, session_id
