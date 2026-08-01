"""Focused deterministic verifier and simulator pagination regressions."""

import json

import httpx
import pytest

from mvp_verify.clean import run_clean_verification
from mvp_verify.client import percentile_95
from simulator.client import SimulatorClient


def test_percentile_95_is_nearest_rank() -> None:
    assert percentile_95([float(value) for value in range(1, 101)]) == 95.0


def test_clean_verifier_rejects_unsafe_compose_project_name() -> None:
    with pytest.raises(ValueError, match="must start"):
        run_clean_verification("unrelated-project", run_browser=False)


def test_simulator_finds_project_after_first_page() -> None:
    calls: list[httpx.Request] = []
    projects = [
        {"id": f"00000000-0000-4000-8000-{index:012d}", "slug": f"other-{index}"}
        for index in range(100)
    ]
    expected = {
        "id": "11111111-1111-4111-8111-111111111111",
        "slug": "agentscope-simulator-phase6-pagination",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.params.get("offset") == "0":
            return httpx.Response(200, json=projects)
        return httpx.Response(200, json=[expected])

    client = SimulatorClient(
        "http://test",
        transport=httpx.MockTransport(handler),
        namespace="phase6-pagination",
    )
    try:
        assert client.ensure_project() == expected
    finally:
        client.close()
    assert len(calls) == 2
    assert calls[1].url.params["limit"] == "100"
    assert calls[1].url.params["offset"] == "100"


def test_phase6_machine_summary_is_json_safe() -> None:
    value = {
        "schema_version": "1.0",
        "environment": "isolated local Docker Compose",
        "integrity": {"idempotent_retries": True},
    }
    assert json.loads(json.dumps(value)) == value
