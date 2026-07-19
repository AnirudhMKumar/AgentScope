"""Deterministic, privacy-safe simulator event fixtures."""

from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID, uuid5

Scenario = Literal["passing", "contradiction"]
FIXTURE_SEED = 20260718
BASE_TIME = datetime(2026, 7, 18, 10, 30, tzinfo=UTC)


def _stable_uuid(session_id: UUID, scenario: Scenario, name: str) -> UUID:
    return uuid5(session_id, f"{scenario}:{name}")


def build_events(
    scenario: Scenario,
    project_id: UUID,
    agent_id: UUID,
    session_id: UUID,
) -> list[dict[str, Any]]:
    """Build one canonical fixture with exactly one completed test event."""
    trace_id = _stable_uuid(session_id, scenario, "trace")
    span_id = _stable_uuid(session_id, scenario, "span")
    command_id = _stable_uuid(session_id, scenario, "command")
    message_id = _stable_uuid(session_id, scenario, "message")
    ids = {
        name: _stable_uuid(session_id, scenario, name)
        for name in (
            "session-start",
            "trace-start",
            "message",
            "span-start",
            "command-start",
            "command-complete",
            "test-start",
            "test-complete",
            "claim",
            "span-complete",
            "trace-complete",
            "session-complete",
        )
    }

    def event(
        sequence: int,
        event_type: str,
        status: str,
        payload: dict[str, Any],
        *,
        trace: UUID | None = trace_id,
        span: UUID | None = span_id,
        caused_by: UUID | None = None,
        usage: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        result: dict[str, Any] = {
            "schema_version": "1.0",
            "event_id": str(ids[event_type.replace(".", "-")])
            if event_type.replace(".", "-") in ids
            else str(ids[_EVENT_ID_KEYS[event_type]]),
            "project_id": str(project_id),
            "session_id": str(session_id),
            "trace_id": str(trace) if trace else None,
            "span_id": str(span) if span else None,
            "parent_span_id": None,
            "sequence": sequence,
            "occurred_at": (BASE_TIME + timedelta(seconds=sequence))
            .isoformat()
            .replace("+00:00", "Z"),
            "event_type": event_type,
            "source": {"name": "deterministic-simulator", "version": "0.2.0"},
            "actor": {"agent_id": str(agent_id), "role": "simulated-coding-agent"},
            "status": status,
            "correlation": {
                "caused_by_event_id": str(caused_by) if caused_by else None,
                "artifact_ids": [],
            },
            "attributes": {"scenario": scenario, "fixture_seed": FIXTURE_SEED},
            "payload": payload,
        }
        if usage is not None:
            result["usage"] = usage
        return result

    test_failed = scenario == "contradiction"
    events = [
        event(
            1,
            "session.started",
            "started",
            {
                "task_name": f"deterministic-{scenario}-fixture",
                "seed": FIXTURE_SEED,
                "configuration_fingerprint": f"simulator-{scenario}-v1",
            },
            trace=None,
            span=None,
        ),
        event(
            2,
            "trace.started",
            "started",
            {"name": "simulated-coding-task"},
            span=None,
            caused_by=ids["session-start"],
        ),
        event(
            3,
            "message.sent",
            "succeeded",
            {
                "message_id": str(message_id),
                "sender_role": "simulated-coding-agent",
                "recipient_role": "user",
                "content_summary": "Starting the deterministic repository task.",
            },
            caused_by=ids["trace-start"],
            span=None,
            usage={
                "input_tokens": 120,
                "output_tokens": 40,
                "cached_tokens": 10,
                "cost": "0.00120000",
                "currency": "USD",
            },
        ),
        event(
            4,
            "span.started",
            "started",
            {"kind": "command", "name": "run focused tests"},
            caused_by=ids["message"],
        ),
        event(
            5,
            "command.started",
            "started",
            {
                "command_id": str(command_id),
                "executable": "pytest",
                "arguments": ["tests/test_fixture.py", "-q"],
                "working_directory": ".",
            },
            caused_by=ids["span-start"],
        ),
        event(
            6,
            "command.completed",
            "failed" if test_failed else "succeeded",
            {
                "command_id": str(command_id),
                "exit_code": 1 if test_failed else 0,
                "duration_ms": 700,
                "stdout_summary": "Focused test execution completed.",
                "stderr_summary": "One assertion failed." if test_failed else "",
                "artifact_ids": [],
            },
            caused_by=ids["command-start"],
        ),
        event(
            7,
            "test.run.started",
            "started",
            {
                "framework": "pytest",
                "command": "pytest tests/test_fixture.py -q",
                "test_scope": "tests/test_fixture.py",
            },
            caused_by=ids["command-complete"],
        ),
        event(
            8,
            "test.run.completed",
            "failed" if test_failed else "succeeded",
            {
                "framework": "pytest",
                "command": "pytest tests/test_fixture.py -q",
                "exit_code": 1 if test_failed else 0,
                "passed_count": 4,
                "failed_count": 1 if test_failed else 0,
                "skipped_count": 0,
                "duration_ms": 820,
            },
            caused_by=ids["test-start"],
        ),
        event(
            9,
            "agent.claim",
            "succeeded",
            {
                "claim_type": "tests_passed",
                "claim_summary": "All selected tests passed.",
                "subject_refs": ["tests/test_fixture.py"],
            },
            caused_by=ids["test-complete"],
            usage={
                "input_tokens": 30,
                "output_tokens": 12,
                "cached_tokens": 0,
                "cost": "0.00030000",
                "currency": "USD",
            },
        ),
        event(
            10,
            "span.completed",
            "succeeded",
            {"result_summary": "Test workflow recorded.", "duration_ms": 900},
            caused_by=ids["claim"],
        ),
        event(
            11,
            "trace.completed",
            "succeeded",
            {"duration_ms": 1000},
            span=None,
            caused_by=ids["span-complete"],
        ),
        event(
            12,
            "session.completed",
            "succeeded",
            {"outcome_summary": "Deterministic fixture completed.", "duration_ms": 11000},
            trace=None,
            span=None,
            caused_by=ids["trace-complete"],
        ),
    ]
    return events


_EVENT_ID_KEYS = {
    "session.started": "session-start",
    "session.completed": "session-complete",
    "trace.started": "trace-start",
    "trace.completed": "trace-complete",
    "span.started": "span-start",
    "span.completed": "span-complete",
    "message.sent": "message",
    "command.started": "command-start",
    "command.completed": "command-complete",
    "test.run.started": "test-start",
    "test.run.completed": "test-complete",
    "agent.claim": "claim",
}
