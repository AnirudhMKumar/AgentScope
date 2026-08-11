"""Request-limit rejection must remain atomic and recoverable."""

from uuid import uuid4

import pytest
from fastapi import FastAPI, Request, Response
from httpx import ASGITransport, AsyncClient
from observability.test_observability_api import create_context, message_event

from app.core.request_limits import RequestSizeLimitMiddleware
from app.observability.domain.constants import MAX_REQUEST_BYTES

pytestmark = pytest.mark.integration


@pytest.mark.anyio
async def test_whole_request_boundary_accepts_limit_and_rejects_one_byte_over() -> None:
    boundary_app = FastAPI()
    boundary_app.add_middleware(RequestSizeLimitMiddleware)

    @boundary_app.post("/body")
    async def receive_body(request: Request) -> Response:
        await request.body()
        return Response(status_code=204)

    transport = ASGITransport(app=boundary_app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as boundary_client:
        accepted = await boundary_client.post(
            "/body",
            content=b"x" * MAX_REQUEST_BYTES,
            headers={"content-type": "application/octet-stream"},
        )
        rejected = await boundary_client.post(
            "/body",
            content=b"x" * (MAX_REQUEST_BYTES + 1),
            headers={"content-type": "application/octet-stream"},
        )

    assert accepted.status_code == 204
    assert rejected.status_code == 413
    assert rejected.json()["error"]["code"] == "request_too_large"


@pytest.mark.anyio
async def test_rejected_limits_leave_no_partial_data_and_valid_retry_succeeds(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "phase6-limits")
    event_path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"

    oversized = message_event(project_id, agent_id, session_id, 1)
    oversized["attributes"] = {"large": "x" * (17 * 1024)}
    response = await client.post(event_path, json=oversized)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "event_attributes_too_large"
    assert (await client.get(event_path)).json() == []

    whole_request = await client.post(
        "/api/v1/projects",
        json={"name": "Large", "slug": "phase6-large", "description": "x" * (193 * 1024)},
    )
    assert whole_request.status_code == 413
    assert whole_request.json() == {
        "error": {
            "code": "request_too_large",
            "message": "Request body exceeds 192 KiB.",
            "details": None,
        }
    }

    valid = message_event(project_id, agent_id, session_id, 1)
    assert (await client.post(event_path, json=valid)).status_code == 201
    stored = (await client.get(event_path)).json()
    assert len(stored) == 1 and stored[0]["event_id"] == valid["event_id"]
    assert (await client.get("/health")).status_code == 200
    assert (await client.get("/ready")).status_code == 200


@pytest.mark.anyio
async def test_structural_limits_and_paths_return_stable_validation(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, agent_id, session_id = await create_context(client, "phase6-validation")
    event_path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"

    assert (await client.get("/api/v1/projects", params={"limit": 101})).status_code == 422

    oversized_config = await client.post(
        f"/api/v1/projects/{project_id}/agents",
        json={
            "name": "Oversized",
            "kind": "simulated",
            "adapter_name": "test",
            "adapter_version": "1",
            "configuration_snapshot": {"large": "x" * (65 * 1024)},
        },
    )
    assert oversized_config.status_code == 413

    invalid_path = message_event(project_id, agent_id, session_id, 1)
    invalid_path.update(
        {
            "event_id": str(uuid4()),
            "event_type": "file.read",
            "payload": {
                "path": "/etc/passwd",
                "sha256": "a" * 64,
                "artifact_id": None,
                "byte_count": 1,
            },
        }
    )
    response = await client.post(event_path, json=invalid_path)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert (await client.get(event_path)).json() == []
