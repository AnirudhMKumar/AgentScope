"""Isolated Docker Compose orchestration for clean MVP verification."""

from __future__ import annotations

import os
import re
import secrets
import shutil
import socket
import subprocess
from pathlib import Path
from time import monotonic, sleep
from typing import Any

import httpx

from mvp_verify.client import MvpVerificationClient, human_summary, require, run_repeatability

DEFAULT_PROJECT_NAME = "agentscope-phase6-verify"
REPO_ROOT = Path(__file__).resolve().parents[2]


def _free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def _environment(backend_port: int, frontend_port: int, postgres_port: int) -> dict[str, str]:
    env = os.environ.copy()
    password = secrets.token_urlsafe(24)
    secret_key = secrets.token_urlsafe(32)
    env.update(
        {
            "POSTGRES_USER": "agentscope_verify",
            "POSTGRES_PASSWORD": password,
            "POSTGRES_DB": "agentscope_verify",
            "POSTGRES_HOST": "localhost",
            "POSTGRES_PORT": str(postgres_port),
            "DATABASE_URL": (
                f"postgresql+psycopg://agentscope_verify:{password}"
                f"@localhost:{postgres_port}/agentscope_verify"
            ),
            "SECRET_KEY": secret_key,
            "DATABASE_CONNECT_TIMEOUT": "2",
            "BACKEND_PORT": str(backend_port),
            "FRONTEND_PORT": str(frontend_port),
            "PLAYWRIGHT_API_BASE_URL": f"http://127.0.0.1:{backend_port}",
            "PLAYWRIGHT_BASE_URL": f"http://127.0.0.1:{frontend_port}",
        }
    )
    return env


def _run(
    command: list[str],
    *,
    cwd: Path = REPO_ROOT,
    env: dict[str, str],
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        check=True,
        encoding="utf-8",
        errors="replace",
        text=True,
        capture_output=capture,
    )


def _compose(
    project_name: str, env: dict[str, str], *arguments: str
) -> subprocess.CompletedProcess[str]:
    return _run(["docker", "compose", "-p", project_name, *arguments], env=env, capture=True)


def _wait_http(url: str, expected: int = 200, timeout: float = 60) -> httpx.Response:
    deadline = monotonic() + timeout
    last_error: Exception | None = None
    while monotonic() < deadline:
        try:
            response = httpx.get(url, timeout=15)
            if response.status_code == expected:
                return response
        except httpx.HTTPError as exc:
            last_error = exc
        sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url} status {expected}: {last_error}")


def _assert_api_health(backend_url: str) -> None:
    health = _wait_http(f"{backend_url}/health")
    ready = _wait_http(f"{backend_url}/ready")
    require(health.json()["status"] == "ok", "health contract mismatch")
    require(ready.json()["status"] == "ready", "readiness contract mismatch")


def _playwright(env: dict[str, str]) -> None:
    executable = shutil.which("pnpm.cmd" if os.name == "nt" else "pnpm")
    if executable is None:
        raise RuntimeError("pnpm is required for browser verification")
    _run(
        [executable, "exec", "playwright", "test", "--workers=4"],
        cwd=REPO_ROOT / "frontend",
        env=env,
    )


def run_clean_verification(
    project_name: str = DEFAULT_PROJECT_NAME, run_browser: bool = True
) -> dict[str, Any]:
    """Build, verify, recover, and remove a dedicated Compose environment."""
    if re.fullmatch(r"agentscope-phase6-[a-z0-9-]+", project_name) is None:
        raise ValueError("Verification project name must start with 'agentscope-phase6-'.")

    backend_port, frontend_port, postgres_port = _free_port(), _free_port(), _free_port()
    env = _environment(backend_port, frontend_port, postgres_port)
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}"
    summary: dict[str, Any] = {
        "schema_version": "1.0",
        "compose_project": project_name,
        "clean_database": False,
        "migration_head": None,
        "services_healthy": False,
        "browser": "skipped",
        "recovery": {},
    }

    _compose(project_name, env, "down", "--volumes", "--remove-orphans")
    try:
        _compose(project_name, env, "up", "-d", "--build", "--wait")
        _assert_api_health(backend_url)
        _wait_http(frontend_url)
        migration = _compose(project_name, env, "exec", "-T", "backend", "alembic", "current")
        require("0005_phase5_benchmark_score" in migration.stdout, "Alembic head mismatch")
        summary.update(
            {
                "clean_database": True,
                "migration_head": "0005_phase5_benchmark_score",
                "services_healthy": True,
            }
        )

        verifier = MvpVerificationClient(backend_url, "phase6-clean")
        try:
            passing = verifier.run_scenario("passing")
            contradiction = verifier.run_scenario("contradiction", "accepted")

            _compose(project_name, env, "stop", "postgres")
            health = _wait_http(f"{backend_url}/health")
            unavailable = _wait_http(f"{backend_url}/ready", expected=503)
            require(health.status_code == 200, "health was unavailable during database outage")
            require(
                unavailable.json()["error"]["code"] == "database_unavailable",
                "readiness outage contract mismatch",
            )
            _compose(project_name, env, "start", "postgres")
            _wait_http(f"{backend_url}/ready")
            verifier.verify_persisted(passing)
            verifier.verify_persisted(contradiction)
            summary["recovery"]["postgres"] = "passed"

            _compose(project_name, env, "stop", "backend")
            try:
                backend_probe = httpx.get(f"{backend_url}/health", timeout=3)
                backend_unavailable = backend_probe.status_code != 200
            except httpx.HTTPError:
                backend_unavailable = True
            require(backend_unavailable, "backend did not stop for recovery verification")
            temporary = httpx.get(
                f"{frontend_url}/projects/{contradiction['project_id']}/sessions/{contradiction['session_id']}",
                timeout=10,
            )
            content_type = temporary.headers.get("content-type", "")
            safe_failure = "text/html" in content_type and not any(
                value in temporary.text.lower()
                for value in (
                    env["POSTGRES_PASSWORD"].lower(),
                    env["SECRET_KEY"].lower(),
                    "postgresql+psycopg://",
                    "traceback",
                )
            )
            require(
                safe_failure,
                "frontend backend-unavailable response was not safe HTML",
            )
            _compose(project_name, env, "start", "backend")
            _wait_http(f"{backend_url}/ready")
            verifier.verify_persisted(contradiction)
            summary["recovery"]["backend"] = "passed"

            _compose(project_name, env, "stop", "frontend")
            _wait_http(f"{backend_url}/ready")
            _compose(project_name, env, "start", "frontend")
            session_url = (
                f"{frontend_url}/projects/{contradiction['project_id']}"
                f"/sessions/{contradiction['session_id']}"
            )
            _wait_http(session_url)
            _wait_http(f"{session_url}/reviews/{contradiction['review_run_id']}")
            _wait_http(f"{session_url}/benchmarks/{contradiction['benchmark_run_id']}")
            summary["recovery"]["frontend"] = "passed"
        finally:
            verifier.close()

        if run_browser:
            _playwright(env)
            summary["browser"] = "passed: Phase 6 desktop and mobile suite"

        repeatability = run_repeatability(
            backend_url, "phase6-repeatability", passing_runs=5, contradiction_runs=5
        )
        summary["passing"] = passing
        summary["contradiction"] = contradiction
        summary["repeatability"] = repeatability
        summary["human_summary"] = human_summary(repeatability)
        summary["result"] = "passed"
        return summary
    except Exception:
        try:
            logs = _compose(project_name, env, "logs", "--no-color", "--tail", "250")
            (REPO_ROOT / "phase6-compose.log").write_text(logs.stdout, encoding="utf-8")
        except Exception:
            pass
        raise
    finally:
        _compose(project_name, env, "down", "--volumes", "--remove-orphans")
