"""Liveness endpoint, error envelope, and route-boundary tests."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


def collect_route_paths(routes: list[object]) -> set[str]:
    paths: set[str] = set()
    for route in routes:
        path = getattr(route, "path", None)
        if isinstance(path, str):
            paths.add(path)
        nested_routes = getattr(route, "routes", None)
        if isinstance(nested_routes, list):
            paths.update(collect_route_paths(nested_routes))
        original_routes = getattr(getattr(route, "original_router", None), "routes", None)
        if isinstance(original_routes, list):
            paths.update(collect_route_paths(original_routes))
    return paths


@pytest.mark.anyio
async def test_health_returns_service_liveness(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "agentscope-backend"}


def test_application_exposes_only_approved_phase_five_routes() -> None:
    base = "/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    benchmark_base = "/api/v1/projects/{project_id}/sessions/{session_id}/benchmark-runs"
    assert collect_route_paths(create_app().routes) == {
        "/health",
        "/ready",
        "/api/v1/projects",
        "/api/v1/projects/{project_id}",
        "/api/v1/projects/{project_id}/agents",
        "/api/v1/projects/{project_id}/agents/{agent_id}",
        "/api/v1/projects/{project_id}/sessions",
        "/api/v1/projects/{project_id}/sessions/{session_id}",
        "/api/v1/projects/{project_id}/sessions/{session_id}/events",
        "/api/v1/projects/{project_id}/sessions/{session_id}/artifacts",
        "/api/v1/projects/{project_id}/sessions/{session_id}/artifacts/{artifact_id}",
        base,
        benchmark_base,
        f"{benchmark_base}/{{run_id}}",
        f"{base}/{{run_id}}",
        f"{base}/{{run_id}}/findings",
        f"{base}/{{run_id}}/findings/{{finding_id}}",
        f"{base}/{{run_id}}/findings/{{finding_id}}/decision",
    }


@pytest.mark.anyio
async def test_unknown_route_uses_standard_error_format(client: AsyncClient) -> None:
    response = await client.get("/not-a-route")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "http_error", "message": "Not Found", "details": None}
    }


@pytest.mark.anyio
async def test_unexpected_error_uses_standard_error_format() -> None:
    app = create_app()

    @app.get("/test-only-error")
    def raise_unexpected_error() -> None:
        raise RuntimeError("sensitive internal detail")

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/test-only-error")
    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "internal_server_error",
            "message": "Internal server error.",
            "details": None,
        }
    }
