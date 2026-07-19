"""Schema 1.0 contract tests for every registered Phase 2 event type."""

from copy import deepcopy
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.observability.contracts.events import event_create_adapter

PROJECT_ID = UUID("11111111-1111-4111-8111-111111111111")
SESSION_ID = UUID("22222222-2222-4222-8222-222222222222")
AGENT_ID = UUID("33333333-3333-4333-8333-333333333333")
TRACE_ID = UUID("44444444-4444-4444-8444-444444444444")
SPAN_ID = UUID("55555555-5555-4555-8555-555555555555")
ITEM_ID = "66666666-6666-4666-8666-666666666666"
HASH = "a" * 64

CASES = {
    "session.started": (
        "started",
        {"task_name": "task", "seed": 7, "configuration_fingerprint": "fixture-v1"},
    ),
    "session.completed": ("succeeded", {"outcome_summary": "complete", "duration_ms": 10}),
    "session.failed": (
        "failed",
        {"failure_category": "tests", "error_summary": "safe failure", "duration_ms": 10},
    ),
    "trace.started": ("started", {"name": "trace"}),
    "trace.completed": ("succeeded", {"duration_ms": 10}),
    "span.started": ("started", {"kind": "command", "name": "span"}),
    "span.completed": ("succeeded", {"result_summary": "complete", "duration_ms": 10}),
    "span.failed": ("failed", {"error_summary": "safe failure", "duration_ms": 10}),
    "message.sent": (
        "succeeded",
        {
            "message_id": ITEM_ID,
            "sender_role": "agent",
            "recipient_role": "user",
            "content_summary": "safe summary",
        },
    ),
    "agent.claim": (
        "succeeded",
        {"claim_type": "tests_passed", "claim_summary": "tests passed", "subject_refs": []},
    ),
    "tool.call.started": (
        "started",
        {"tool_name": "search", "call_id": ITEM_ID, "input_summary": "safe input"},
    ),
    "tool.call.completed": (
        "succeeded",
        {
            "tool_name": "search",
            "call_id": ITEM_ID,
            "result_summary": "safe result",
            "duration_ms": 10,
        },
    ),
    "tool.call.failed": (
        "failed",
        {
            "tool_name": "search",
            "call_id": ITEM_ID,
            "error_summary": "safe failure",
            "duration_ms": 10,
        },
    ),
    "command.started": (
        "started",
        {
            "command_id": ITEM_ID,
            "executable": "pytest",
            "arguments": ["-q"],
            "working_directory": ".",
        },
    ),
    "command.completed": (
        "succeeded",
        {
            "command_id": ITEM_ID,
            "exit_code": 0,
            "duration_ms": 10,
            "stdout_summary": "complete",
            "stderr_summary": "",
            "artifact_ids": [],
        },
    ),
    "file.read": (
        "succeeded",
        {"path": "src/app.py", "sha256": HASH, "artifact_id": None, "byte_count": 10},
    ),
    "file.write": (
        "succeeded",
        {
            "path": "src/app.py",
            "before_sha256": None,
            "after_sha256": HASH,
            "patch_artifact_id": None,
            "byte_count": 10,
        },
    ),
    "file.delete": ("succeeded", {"path": "src/old.py", "prior_sha256": HASH}),
    "test.run.started": (
        "started",
        {"framework": "pytest", "command": "pytest -q", "test_scope": "tests"},
    ),
    "test.run.completed": (
        "succeeded",
        {
            "framework": "pytest",
            "command": "pytest -q",
            "exit_code": 0,
            "passed_count": 1,
            "failed_count": 0,
            "skipped_count": 0,
            "duration_ms": 10,
        },
    ),
    "error.raised": (
        "failed",
        {
            "category": "tool_error",
            "safe_message": "safe failure",
            "retryable": False,
            "related_operation_id": None,
        },
    ),
    "artifact.created": (
        "succeeded",
        {
            "artifact_id": ITEM_ID,
            "kind": "test-report",
            "name": "report.json",
            "media_type": "application/json",
            "sha256": HASH,
            "size_bytes": 10,
            "uri_or_storage_key": "artifacts/report.json",
            "metadata": {"safe": True},
        },
    ),
}


def valid_event(event_type: str) -> dict[str, object]:
    status, payload = CASES[event_type]
    trace_id = str(TRACE_ID) if event_type.startswith(("trace.", "span.")) else None
    span_id = str(SPAN_ID) if event_type.startswith("span.") else None
    return {
        "schema_version": "1.0",
        "event_id": ITEM_ID,
        "project_id": str(PROJECT_ID),
        "session_id": str(SESSION_ID),
        "trace_id": trace_id,
        "span_id": span_id,
        "parent_span_id": None,
        "sequence": 1,
        "occurred_at": "2026-07-18T10:30:00Z",
        "event_type": event_type,
        "source": {"name": "test-adapter", "version": "1.0.0"},
        "actor": {"agent_id": str(AGENT_ID), "role": "coding-agent"},
        "status": status,
        "correlation": {"caused_by_event_id": None, "artifact_ids": []},
        "usage": {
            "input_tokens": 1,
            "output_tokens": 2,
            "cached_tokens": 0,
            "cost": "0.01000000",
            "currency": "USD",
        },
        "attributes": {},
        "payload": deepcopy(payload),
    }


@pytest.mark.parametrize("event_type", CASES)
def test_each_registered_event_type_accepts_one_valid_payload(event_type: str) -> None:
    event = event_create_adapter.validate_python(valid_event(event_type))
    assert event.event_type == event_type


@pytest.mark.parametrize("event_type", CASES)
def test_each_registered_event_type_rejects_an_unexpected_payload_field(event_type: str) -> None:
    event = valid_event(event_type)
    event["payload"]["unexpected"] = True  # type: ignore[index]
    with pytest.raises(ValidationError):
        event_create_adapter.validate_python(event)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_version", "2.0"),
        ("sequence", 0),
        ("occurred_at", "2026-07-18T16:00:00+05:30"),
    ],
)
def test_envelope_rejects_unsupported_version_sequence_and_non_utc_time(
    field: str, value: object
) -> None:
    event = valid_event("message.sent")
    event[field] = value
    with pytest.raises(ValidationError):
        event_create_adapter.validate_python(event)


def test_unknown_event_type_is_rejected() -> None:
    event = valid_event("message.sent")
    event["event_type"] = "unknown.event"
    with pytest.raises(ValidationError):
        event_create_adapter.validate_python(event)


@pytest.mark.parametrize(
    ("usage_field", "value"),
    [("input_tokens", -1), ("cost", "-0.1"), ("currency", "usd")],
)
def test_usage_rejects_negative_values_and_invalid_currency(
    usage_field: str, value: object
) -> None:
    event = valid_event("message.sent")
    event["usage"][usage_field] = value  # type: ignore[index]
    with pytest.raises(ValidationError):
        event_create_adapter.validate_python(event)


@pytest.mark.parametrize("path", ["C:\\secrets\\file.txt", "/etc/passwd", "../outside.txt"])
def test_file_events_reject_absolute_or_escaping_paths(path: str) -> None:
    event = valid_event("file.read")
    event["payload"]["path"] = path  # type: ignore[index]
    with pytest.raises(ValidationError):
        event_create_adapter.validate_python(event)


def test_client_cannot_supply_received_at() -> None:
    event = valid_event("message.sent")
    event["received_at"] = "2026-07-18T10:30:01Z"
    with pytest.raises(ValidationError):
        event_create_adapter.validate_python(event)


def test_invalid_uuid_reference_is_rejected() -> None:
    event = valid_event("message.sent")
    event["trace_id"] = "not-a-uuid"
    with pytest.raises(ValidationError):
        event_create_adapter.validate_python(event)
