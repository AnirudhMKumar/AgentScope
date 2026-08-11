"""Isolated Docker Compose orchestration for clean MVP verification."""

from __future__ import annotations

import os
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path
from time import monotonic, sleep
from typing import Any
from urllib.parse import quote

import httpx

from mvp_verify.client import MvpVerificationClient, human_summary, require, run_repeatability

DEFAULT_PROJECT_PREFIX = "agentscope-phase6-verify"
PROJECT_NAME_PATTERN = re.compile(r"agentscope-phase6-[a-z0-9-]+")
MAX_DIAGNOSTIC_BYTES = 64 * 1024
REPO_ROOT = Path(__file__).resolve().parents[2]


class CleanupVerificationError(RuntimeError):
    """A dedicated verifier environment could not be confirmed removed."""


def generate_project_name() -> str:
    return f"{DEFAULT_PROJECT_PREFIX}-{secrets.token_hex(5)}"


def validate_project_name(project_name: str) -> str:
    if PROJECT_NAME_PATTERN.fullmatch(project_name) is None:
        raise ValueError("Verification project name must start with 'agentscope-phase6-'.")
    return project_name


def sanitize_diagnostics(raw: str, env: dict[str, str]) -> str:
    for value in (env["POSTGRES_PASSWORD"], env["SECRET_KEY"], env["DATABASE_URL"]):
        for variant in {value, quote(value, safe=""), quote(value, safe="/~")}:
            raw = raw.replace(variant, "[REDACTED]")
    for pattern, replacement in (
        (r"(?i)(postgres(?:ql)?(?:\+[^:]+)?://)[^\s'\"<>]+", r"\1[REDACTED]"),
        (r"(?i)(authorization:\s*bearer\s+|bearer\s+)[^\s]+", r"\1[REDACTED]"),
        (r"(?i)(cookie:\s*)[^\r\n]+", r"\1[REDACTED]"),
        (
            r"(?im)^\s*(?:POSTGRES_PASSWORD|SECRET_KEY|DATABASE_URL|API_KEY|ACCESS_TOKEN)\s*=.*$",
            "[REDACTED_ENV]",
        ),
        (r"(?i)(?:x-api-key|api[_-]?key|access[_-]?token)\s*[:=]\s*[^\s\r\n]+", "[REDACTED]"),
    ):
        raw = re.sub(pattern, replacement, raw)
    return raw[:MAX_DIAGNOSTIC_BYTES]


def _collect_diagnostics(
    project_name: str, env: dict[str, str], diagnostics_dir: Path | None
) -> Path:
    logs = _compose(project_name, env, "logs", "--no-color", "--tail", "250")
    root = diagnostics_dir or Path(tempfile.mkdtemp(prefix="agentscope-phase6-diagnostics-"))
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{project_name}-compose.log"
    path.write_text(sanitize_diagnostics(logs.stdout + logs.stderr, env), encoding="utf-8")
    return path


def _cleanup(project_name: str, env: dict[str, str]) -> None:
    _compose(project_name, env, "down", "--volumes", "--remove-orphans")
    label = f"label=com.docker.compose.project={project_name}"
    resources = (
        _compose(project_name, env, "ps", "-aq").stdout.strip(),
        _run(
            ["docker", "network", "ls", "--filter", label, "-q"], env=env, capture=True
        ).stdout.strip(),
        _run(
            ["docker", "volume", "ls", "--filter", label, "-q"], env=env, capture=True
        ).stdout.strip(),
    )
    if any(resources):
        raise CleanupVerificationError("Dedicated verifier resources remain after cleanup.")


def _free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def _is_port_collision(error: subprocess.CalledProcessError) -> bool:
    output = f"{error.stdout or ''}\n{error.stderr or ''}".lower()
    return any(
        marker in output for marker in ("port is already allocated", "address already in use")
    )


def _start_compose(project_name: str) -> tuple[dict[str, str], str, str]:
    """Start one isolated environment, retrying only transient host-port races."""
    last_error: subprocess.CalledProcessError | None = None
    for _ in range(3):
        backend_port, frontend_port, postgres_port = _free_port(), _free_port(), _free_port()
        env = _environment(backend_port, frontend_port, postgres_port)
        try:
            _compose(project_name, env, "up", "-d", "--build", "--wait")
        except subprocess.CalledProcessError as exc:
            if not _is_port_collision(exc):
                raise
            last_error = exc
            try:
                _compose(project_name, env, "down", "--volumes", "--remove-orphans")
            except BaseException as cleanup_error:
                exc.add_note(f"Cleanup failed after port collision: {cleanup_error}")
                raise
            continue
        return (
            env,
            f"http://127.0.0.1:{backend_port}",
            f"http://127.0.0.1:{frontend_port}",
        )
    raise RuntimeError(
        "Could not allocate isolated verifier host ports after 3 attempts."
    ) from last_error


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
    project_name: str | None = None, run_browser: bool = True, diagnostics_dir: Path | None = None
) -> dict[str, Any]:
    """Build, verify, and clean up one uniquely owned Compose environment."""
    project_name = validate_project_name(project_name or generate_project_name())
    env: dict[str, str] | None = None
    result: dict[str, Any] | None = None
    primary_error: BaseException | None = None
    try:
        env, backend_url, frontend_url = _start_compose(project_name)
        _assert_api_health(backend_url)
        _wait_http(frontend_url)
        migration = _compose(project_name, env, "exec", "-T", "backend", "alembic", "current")
        require("0005_phase5_benchmark_score" in migration.stdout, "Alembic head mismatch")
        verifier = MvpVerificationClient(
            backend_url, f"phase6-clean-{project_name.rsplit('-', 1)[-1]}"
        )
        try:
            passing = verifier.run_scenario("passing")
            contradiction = verifier.run_scenario("contradiction", "accepted")
            _compose(project_name, env, "stop", "postgres")
            require(
                _wait_http(f"{backend_url}/health").status_code == 200,
                "health unavailable during database outage",
            )
            require(
                _wait_http(f"{backend_url}/ready", expected=503).json()["error"]["code"]
                == "database_unavailable",
                "readiness outage mismatch",
            )
            _compose(project_name, env, "start", "postgres")
            _wait_http(f"{backend_url}/ready")
            verifier.verify_persisted(passing)
            verifier.verify_persisted(contradiction)
            _compose(project_name, env, "stop", "backend")
            try:
                unavailable = httpx.get(f"{backend_url}/health", timeout=3).status_code != 200
            except httpx.HTTPError:
                unavailable = True
            require(unavailable, "backend did not stop")
            page = httpx.get(
                f"{frontend_url}/projects/{contradiction['project_id']}/sessions/{contradiction['session_id']}",
                timeout=10,
            )
            require(
                "text/html" in page.headers.get("content-type", "")
                and not any(
                    x in page.text.lower()
                    for x in (
                        env["POSTGRES_PASSWORD"].lower(),
                        env["SECRET_KEY"].lower(),
                        "postgresql+psycopg://",
                        "traceback",
                    )
                ),
                "unsafe frontend failure",
            )
            _compose(project_name, env, "start", "backend")
            _wait_http(f"{backend_url}/ready")
            verifier.verify_persisted(contradiction)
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
        finally:
            verifier.close()
        if run_browser:
            _playwright(env)
        repeatability = run_repeatability(
            backend_url, f"phase6-repeatability-{project_name.rsplit('-', 1)[-1]}", 5, 5
        )
        result = {
            "schema_version": "1.1",
            "compose_project": project_name,
            "clean_database": True,
            "migration_head": "0005_phase5_benchmark_score",
            "services_healthy": True,
            "browser": "passed: Phase 6 desktop and mobile suite" if run_browser else "skipped",
            "recovery": {"postgres": "passed", "backend": "passed", "frontend": "passed"},
            "passing": passing,
            "contradiction": contradiction,
            "repeatability": repeatability,
            "human_summary": human_summary(repeatability),
            "result": "passed",
        }
    except BaseException as exc:
        primary_error = exc
        if env is not None:
            try:
                primary_error.add_note(
                    f"Sanitized diagnostics: {
                        _collect_diagnostics(project_name, env, diagnostics_dir)
                    }"
                )
            except BaseException as diagnostic_error:
                primary_error.add_note(f"Diagnostic collection failed: {diagnostic_error}")
    cleanup_error: BaseException | None = None
    if env is not None:
        try:
            _cleanup(project_name, env)
        except BaseException as exc:
            cleanup_error = exc
    if primary_error is not None:
        if cleanup_error is not None:
            primary_error.add_note(f"Cleanup failed after primary error: {cleanup_error}")
        raise primary_error
    if cleanup_error is not None:
        raise CleanupVerificationError(
            f"Verification succeeded but cleanup failed: {cleanup_error}"
        ) from cleanup_error
    if result is None:
        raise RuntimeError("Verifier did not produce a result.")
    return result
