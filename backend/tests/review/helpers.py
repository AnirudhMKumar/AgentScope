"""Shared public-API setup for trustworthy-review integration tests."""

from uuid import UUID

from httpx import AsyncClient

from simulator.fixtures import FIXTURE_SEED, build_events


async def _session(
    client: AsyncClient, project_id: UUID, agent_id: UUID, suffix: str, scenario: str
) -> UUID:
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
    return session_id


async def session_in_project(
    client: AsyncClient, project_id: UUID, suffix: str, scenario: str = "contradiction"
) -> UUID:
    agents = (await client.get(f"/api/v1/projects/{project_id}/agents")).json()
    assert len(agents) == 1
    return await _session(client, project_id, UUID(agents[0]["id"]), suffix, scenario)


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
    session_id = await _session(client, project_id, agent_id, suffix, scenario)
    return project_id, session_id
