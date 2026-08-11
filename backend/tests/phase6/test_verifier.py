"""Focused deterministic verifier and simulator pagination regressions."""

import json
import subprocess
from pathlib import Path

import httpx
import pytest

from mvp_verify import clean
from mvp_verify.clean import (
    generate_project_name,
    run_clean_verification,
    sanitize_diagnostics,
    validate_project_name,
)
from mvp_verify.client import percentile_95
from mvp_verify.evidence import build_evaluation_evidence, validate_evaluation_evidence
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


def test_generated_project_names_are_unique_and_safe() -> None:
    first, second = generate_project_name(), generate_project_name()
    assert first != second
    assert validate_project_name(first) == first
    assert validate_project_name("agentscope-phase6-explicit") == "agentscope-phase6-explicit"


def test_diagnostics_redact_generated_and_encoded_secrets() -> None:
    env = {
        "POSTGRES_PASSWORD": "pass+word",
        "SECRET_KEY": "secret-canary",
        "DATABASE_URL": "postgresql+psycopg://u:pass+word@host/db",
    }
    safe = sanitize_diagnostics(
        "POSTGRES_PASSWORD=pass+word Bearer token-canary postgresql+psycopg://u:pass%2Bword@host/db",
        env,
    )
    for value in (
        "pass+word",
        "pass%2Bword",
        "secret-canary",
        "token-canary",
        "postgresql+psycopg://",
    ):
        assert value not in safe


def _verification_env() -> dict[str, str]:
    return {
        "POSTGRES_PASSWORD": "password-canary",
        "SECRET_KEY": "secret-canary",
        "DATABASE_URL": "postgresql+psycopg://u:password-canary@host/db",
    }


def test_port_collision_retries_within_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    compose_calls: list[tuple[str, ...]] = []
    ports = iter((11001, 11002, 11003, 12001, 12002, 12003))
    monkeypatch.setattr(clean, "_free_port", lambda: next(ports))

    def environment(backend_port: int, frontend_port: int, postgres_port: int) -> dict[str, str]:
        env = _verification_env()
        env.update(
            {
                "BACKEND_PORT": str(backend_port),
                "FRONTEND_PORT": str(frontend_port),
                "POSTGRES_PORT": str(postgres_port),
            }
        )
        return env

    monkeypatch.setattr(clean, "_environment", environment)

    def compose(*args: object) -> object:
        compose_calls.append(tuple(str(item) for item in args[2:]))
        if (
            compose_calls[-1][:1] == ("up",)
            and len([call for call in compose_calls if call[:1] == ("up",)]) == 1
        ):
            raise subprocess.CalledProcessError(
                1,
                ["docker"],
                output="",
                stderr="Bind for 0.0.0.0 failed: port is already allocated",
            )
        return subprocess.CompletedProcess([], 0, "", "")

    monkeypatch.setattr(clean, "_compose", compose)
    env, backend_url, frontend_url = clean._start_compose("agentscope-phase6-port-retry")
    assert env["BACKEND_PORT"] == "12001"
    assert backend_url.endswith(":12001")
    assert frontend_url.endswith(":12002")
    assert sum(call[:1] == ("up",) for call in compose_calls) == 2
    assert any(call[:1] == ("down",) for call in compose_calls)


def _patch_failure_path(
    monkeypatch: pytest.MonkeyPatch, cleanup_error: BaseException | None = None
) -> None:
    monkeypatch.setattr(
        clean,
        "_start_compose",
        lambda _: (_verification_env(), "http://backend", "http://frontend"),
    )
    monkeypatch.setattr(
        clean, "_assert_api_health", lambda _: (_ for _ in ()).throw(RuntimeError("primary"))
    )
    if cleanup_error is not None:
        monkeypatch.setattr(clean, "_cleanup", lambda *_: (_ for _ in ()).throw(cleanup_error))


def test_primary_error_is_preserved_when_cleanup_succeeds(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _patch_failure_path(monkeypatch)
    monkeypatch.setattr(clean, "_collect_diagnostics", lambda *_: tmp_path / "diagnostics.log")
    with pytest.raises(RuntimeError, match="primary"):
        run_clean_verification("agentscope-phase6-primary", False, tmp_path)


def test_primary_error_survives_cleanup_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _patch_failure_path(monkeypatch, RuntimeError("cleanup"))
    monkeypatch.setattr(clean, "_collect_diagnostics", lambda *_: tmp_path / "diagnostics.log")
    with pytest.raises(RuntimeError, match="primary") as raised:
        run_clean_verification("agentscope-phase6-precedence", False, tmp_path)
    assert any("Cleanup failed" in note for note in raised.value.__notes__)


def test_cleanup_failure_after_success_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    class Verifier:
        def __init__(self, *_: object) -> None:
            pass

        def run_scenario(self, scenario: str, *_: object) -> dict[str, str]:
            return {
                "scenario": scenario,
                "project_id": "project",
                "session_id": "session",
                "review_run_id": "review",
                "benchmark_run_id": "benchmark",
            }

        def verify_persisted(self, _: object) -> None:
            return None

        def close(self) -> None:
            return None

    monkeypatch.setattr(
        clean,
        "_start_compose",
        lambda _: (_verification_env(), "http://backend", "http://frontend"),
    )
    monkeypatch.setattr(clean, "_assert_api_health", lambda _: None)

    def wait_http(_url: str, expected: int = 200, **_: object) -> httpx.Response:
        if expected == 503:
            return httpx.Response(503, json={"error": {"code": "database_unavailable"}})
        return httpx.Response(200)

    monkeypatch.setattr(clean, "_wait_http", wait_http)
    monkeypatch.setattr(
        clean,
        "_compose",
        lambda *_: subprocess.CompletedProcess([], 0, "0005_phase5_benchmark_score", ""),
    )
    monkeypatch.setattr(clean, "MvpVerificationClient", Verifier)

    def http_get(url: str, **_: object) -> httpx.Response:
        if url == "http://backend/health":
            raise httpx.ConnectError("controlled backend stop")
        return httpx.Response(200, text="ok", headers={"content-type": "text/html"})

    monkeypatch.setattr(clean.httpx, "get", http_get)
    monkeypatch.setattr(
        clean,
        "run_repeatability",
        lambda *_: {"passing_runs": [], "contradiction_runs": [], "event_count": 0},
    )
    monkeypatch.setattr(clean, "human_summary", lambda _: "controlled")
    monkeypatch.setattr(
        clean, "_cleanup", lambda *_: (_ for _ in ()).throw(RuntimeError("cleanup"))
    )
    with pytest.raises(clean.CleanupVerificationError, match="cleanup"):
        run_clean_verification("agentscope-phase6-cleanup-success", False)


def test_diagnostic_failure_is_secondary_to_primary(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_failure_path(monkeypatch)
    monkeypatch.setattr(
        clean, "_collect_diagnostics", lambda *_: (_ for _ in ()).throw(RuntimeError("diagnostic"))
    )
    with pytest.raises(RuntimeError, match="primary") as raised:
        run_clean_verification("agentscope-phase6-diagnostic", False)
    assert any(
        "Diagnostic collection failed: diagnostic" in note for note in raised.value.__notes__
    )


def test_evaluation_evidence_recomputes_aggregates(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("mvp_verify.evidence._commit", lambda: "a" * 40)

    def run(scenario: str, score: int, points: dict[str, int]) -> dict[str, object]:
        return {
            "scenario": scenario,
            "event_request_durations_ms": [1.0] * 12,
            "score": score,
            "components": points,
        }

    repeat = {
        "passing_runs": [
            run(
                "passing",
                100,
                {"completion": 50, "required_test_result": 30, "claim_consistency": 20},
            )
            for _ in range(5)
        ],
        "contradiction_runs": [
            run(
                "contradiction",
                50,
                {"completion": 50, "required_test_result": 0, "claim_consistency": 0},
            )
            for _ in range(5)
        ],
        "event_count": 120,
    }
    evidence = build_evaluation_evidence({"repeatability": repeat})
    validate_evaluation_evidence(evidence)
