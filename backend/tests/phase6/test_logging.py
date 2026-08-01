"""Privacy and correlation regressions for structured operational logs."""

import io
import json
import logging

import pytest
from httpx import AsyncClient
from review.helpers import context

from app.core.logging import JsonFormatter

pytestmark = pytest.mark.integration


def capture_logs() -> tuple[io.StringIO, logging.Handler]:
    output = io.StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(JsonFormatter())
    logging.getLogger("agentscope").addHandler(handler)
    return output, handler


@pytest.mark.anyio
async def test_request_ids_and_safe_domain_routes_are_logged(
    client: AsyncClient, clean_database: None
) -> None:
    output, handler = capture_logs()
    try:
        project_id, session_id = await context(client, "phase6-logging", "contradiction")
        root = f"/api/v1/projects/{project_id}/sessions/{session_id}"
        review = await client.post(f"{root}/reviews")
        benchmark = await client.post(f"{root}/benchmark-runs")
        rejected = await client.get("/api/v1/projects", params={"limit": 101})
        ready = await client.get("/ready")
    finally:
        logging.getLogger("agentscope").removeHandler(handler)

    assert review.status_code == 201
    assert benchmark.status_code == 201
    assert rejected.status_code == 422
    assert ready.status_code == 200
    assert all(
        response.headers["x-request-id"] for response in (review, benchmark, rejected, ready)
    )
    records = [json.loads(line) for line in output.getvalue().splitlines()]
    routes = {
        (item["method"], item["route"], item["status_code"])
        for item in records
        if item["event"] == "http_request"
    }
    assert ("POST", "/api/v1/projects/{project_id}/sessions/{session_id}/reviews", 201) in routes
    assert (
        "POST",
        "/api/v1/projects/{project_id}/sessions/{session_id}/benchmark-runs",
        201,
    ) in routes
    events = {item["event"] for item in records}
    assert {
        "event_ingested",
        "review_completed",
        "benchmark_completed",
        "api_error",
        "http_request",
    } <= events
    assert ("GET", "/api/v1/projects", 422) in routes
    assert ("GET", "/ready", 200) in routes
    serialized = output.getvalue().lower()
    for forbidden in ("password", "database_url", "secret_key", "request_body", "payload"):
        assert forbidden not in serialized


def test_json_formatter_ignores_unapproved_sensitive_fields() -> None:
    record = logging.LogRecord("agentscope", logging.INFO, __file__, 1, "ignored", (), None)
    record.event = "privacy_test"
    record.route = "/ready"
    record.password = "must-not-appear"
    record.payload = {"command_output": "must-not-appear"}
    parsed = json.loads(JsonFormatter().format(record))
    assert parsed["event"] == "privacy_test"
    assert parsed["route"] == "/ready"
    assert "password" not in parsed and "payload" not in parsed
