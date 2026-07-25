"""Concurrency and ineligible-state protection for review persistence."""

import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.db.session import get_engine
from tests.review.test_review_api import context

pytestmark = pytest.mark.integration


@pytest.mark.anyio
async def test_concurrent_review_retries_resolve_one_run_and_finding(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await context(client, "concurrent-review")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    responses = await asyncio.gather(client.post(path), client.post(path))
    assert sorted(response.status_code for response in responses) == [200, 201]
    runs = (await client.get(path)).json()
    assert len(runs) == 1
    assert runs[0]["finding_count"] == 1


@pytest.mark.anyio
async def test_running_review_is_not_decidable_and_blank_actor_is_invalid(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await context(client, "ineligible-decision")
    path = f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    run = (await client.post(path)).json()
    finding_id = run["findings"][0]["id"]
    decision_path = f"{path}/{run['id']}/findings/{finding_id}/decision"
    blank = await client.post(
        decision_path, json={"decision": "accepted", "decided_by": "   ", "note": None}
    )
    assert blank.status_code == 422
    with get_engine().begin() as connection:
        connection.execute(
            text("UPDATE review_runs SET status='running', ended_at=NULL WHERE id=:id"),
            {"id": run["id"]},
        )
    response = await client.post(
        decision_path, json={"decision": "accepted", "decided_by": "reviewer", "note": None}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "review_run_not_decidable"
