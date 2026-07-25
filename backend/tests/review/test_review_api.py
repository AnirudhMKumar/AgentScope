"""PostgreSQL-backed review API, deduplication, and decision tests."""

import asyncio
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from simulator.fixtures import FIXTURE_SEED, build_events

pytestmark = pytest.mark.integration


async def context(
    client: AsyncClient, suffix: str, scenario: str = "contradiction"
) -> tuple[UUID, UUID]:
    project = (
        await client.post(
            "/api/v1/projects",
            json={"name": "Review", "slug": f"review-{suffix}", "description": "test"},
        )
    ).json()
    project_id = UUID(project["id"])
    agent = (
        await client.post(
            f"/api/v1/projects/{project_id}/agents",
            json={
                "name": "Simulator",
                "kind": "simulated",
                "adapter_name": "test",
                "adapter_version": "1",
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
                "task_name": f"deterministic-{scenario}-fixture",
                "seed": FIXTURE_SEED,
            },
        )
    ).json()
    session_id = UUID(session["id"])
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
    for item in build_events(scenario, project_id, agent_id, session_id):
        assert (await client.post(path, json=item)).status_code == 201
    return project_id, session_id


@pytest.mark.anyio
async def test_contradiction_review_is_persisted_explainable_and_deduplicated(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await context(client, "contradiction")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    created = await client.post(path)
    assert created.status_code == 201
    run = created.json()
    assert run["status"] == "completed"
    assert run["result"] == "contradiction"
    assert run["finding_count"] == 1
    finding = run["findings"][0]
    assert finding["rule_id"] == "claim-tests-pass-consistency"
    assert finding["rule_version"] == "1.0.0"
    assert finding["severity"] == "high"
    assert finding["confidence"] == "1.000"
    assert finding["decision"] is None
    assert finding["evidence_snapshot"]["claim_event"]["event_id"] == finding["claim_event_id"]
    assert finding["evidence_snapshot"]["test_event"]["event_id"] == finding["test_event_id"]
    retry = await client.post(path)
    assert retry.status_code == 200
    assert retry.json()["id"] == run["id"]
    assert retry.json()["findings"][0]["fingerprint"] == finding["fingerprint"]
    assert len((await client.get(path)).json()) == 1
    assert (await client.get(f"{path}/{run['id']}")).json()["finding_count"] == 1
    findings = await client.get(f"{path}/{run['id']}/findings")
    assert findings.status_code == 200 and len(findings.json()) == 1
    assert (await client.get(f"{path}/{run['id']}/findings/{finding['id']}")).status_code == 200


@pytest.mark.anyio
async def test_passing_review_has_no_finding(client: AsyncClient, clean_database: None) -> None:
    project_id, session_id = await context(client, "passing", "passing")
    run = (await client.post(f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews")).json()
    assert run["result"] == "consistent"
    assert run["findings"] == []


@pytest.mark.anyio
async def test_review_requires_completed_existing_session(
    client: AsyncClient, clean_database: None
) -> None:
    missing = await client.post(f"/api/v1/projects/{uuid4()}/sessions/{uuid4()}/reviews")
    assert missing.status_code == 404
    project = (
        await client.post(
            "/api/v1/projects",
            json={"name": "Review", "slug": "review-incomplete", "description": ""},
        )
    ).json()
    project_id = project["id"]
    agent = (
        await client.post(
            f"/api/v1/projects/{project_id}/agents",
            json={
                "name": "A",
                "kind": "simulated",
                "adapter_name": "a",
                "adapter_version": "1",
                "configuration_snapshot": {},
            },
        )
    ).json()
    session = (
        await client.post(
            f"/api/v1/projects/{project_id}/sessions",
            json={"agent_id": agent["id"], "external_session_id": "x", "task_name": "x", "seed": 1},
        )
    ).json()
    response = await client.post(f"/api/v1/projects/{project_id}/sessions/{session['id']}/reviews")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "session_not_reviewable"


@pytest.mark.anyio
async def test_decision_is_atomic_and_immutable(client: AsyncClient, clean_database: None) -> None:
    project_id, session_id = await context(client, "decision")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    run = (await client.post(path)).json()
    finding = run["findings"][0]
    decision_path = f"{path}/{run['id']}/findings/{finding['id']}/decision"
    before = finding["evidence_snapshot"]
    responses = await asyncio.gather(
        client.post(
            decision_path,
            json={
                "decision": "accepted",
                "decided_by": "reviewer-a",
                "note": "Evidence confirmed.",
            },
        ),
        client.post(
            decision_path, json={"decision": "rejected", "decided_by": "reviewer-b", "note": None}
        ),
    )
    assert sorted(response.status_code for response in responses) == [200, 409]
    final = (await client.get(f"{path}/{run['id']}/findings/{finding['id']}")).json()
    assert final["decision"] in {"accepted", "rejected"}
    assert final["evidence_snapshot"] == before
    replacement = await client.post(
        decision_path, json={"decision": "accepted", "decided_by": "other", "note": None}
    )
    assert replacement.status_code == 409
    assert replacement.json()["error"]["code"] == "review_decision_conflict"
    invalid = await client.post(decision_path, json={"decision": "changed", "decided_by": "x"})
    assert invalid.status_code == 422
