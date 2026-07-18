# Normalized Event Schema

## Purpose

Every simulator and future adapter emits one stable envelope. The envelope carries identity, ordering, causality, and common telemetry; `payload` carries event-type-specific data. Version `1.0` is the MVP contract.

## Version 1.0 envelope

```json
{
  "schema_version": "1.0",
  "event_id": "uuid",
  "project_id": "uuid",
  "session_id": "uuid",
  "trace_id": "uuid-or-null",
  "span_id": "uuid-or-null",
  "parent_span_id": "uuid-or-null",
  "sequence": 12,
  "occurred_at": "2026-07-18T10:30:00.000Z",
  "event_type": "test.run.completed",
  "source": {
    "name": "deterministic-simulator",
    "version": "0.1.0"
  },
  "actor": {
    "agent_id": "uuid-or-null",
    "role": "simulated-coding-agent"
  },
  "status": "failed",
  "correlation": {
    "caused_by_event_id": "uuid-or-null",
    "artifact_ids": []
  },
  "usage": {
    "input_tokens": 0,
    "output_tokens": 0,
    "cached_tokens": 0,
    "cost": 0.0,
    "currency": "USD"
  },
  "attributes": {},
  "payload": {
    "framework": "pytest",
    "command": "pytest",
    "exit_code": 1,
    "passed_count": 4,
    "failed_count": 1,
    "skipped_count": 0,
    "duration_ms": 820
  }
}
```

`received_at` is server-assigned and stored, not trusted from clients.

## Field rules

| Field | Required | Rule |
| --- | --- | --- |
| `schema_version` | yes | Exact supported major/minor string; MVP accepts only `1.0`. |
| `event_id` | yes | Client-generated UUID used as the idempotency key. Same ID with different content is a conflict. |
| `project_id`, `session_id` | yes | Must exist and agree with session ownership. |
| `trace_id`, `span_id`, `parent_span_id` | conditional | Required for trace/span lifecycle events; all references must stay inside the session. |
| `sequence` | yes | Positive integer assigned by the source adapter. The source assigns monotonically increasing values within a session, and each value is unique within that session. Gaps are allowed. HTTP arrival order is not canonical. |
| `occurred_at` | yes | UTC ISO 8601 timestamp. Excessive clock skew is flagged or rejected by documented policy. |
| `event_type` | yes | One registered type from this version. Unknown types are rejected in the MVP. |
| `source` | yes | Adapter/simulator name and version. |
| `actor` | yes | Agent may be null for platform-generated events; role is required. |
| `status` | yes | One of `started`, `succeeded`, `failed`, `cancelled`, `unknown`, or `not_applicable`, subject to event-type constraints. |
| `correlation` | yes | Optional causal event and zero or more artifact references. |
| `usage` | optional | Non-negative token counts and decimal cost; currency is ISO 4217. Omit when unknown rather than inventing zero. |
| `attributes` | yes | Bounded, non-secret key/value metadata for filtering; empty object allowed. |
| `payload` | yes | Validates against the selected event type; empty only where explicitly allowed. |

## Initial event types

### Lifecycle

- `session.started`: task name, seed, configuration fingerprint.
- `session.completed`: outcome summary and total duration.
- `session.failed`: failure category, safe error summary, and duration.
- `trace.started`, `trace.completed`: trace name and timing.
- `span.started`, `span.completed`, `span.failed`: span kind/name, timing, and safe error details when failed.

### Agent communication and claims

- `message.sent`: message ID, sender role, recipient role when applicable, content summary or governed content reference.
- `agent.claim`: `claim_type`, claim text/summary, and optional subject references.
  - MVP registered claim type: `tests_passed`.

### Tools, commands, files, and tests

- `tool.call.started`: tool name, call ID, and redacted input summary.
- `tool.call.completed`: tool name, call ID, result summary, and duration.
- `tool.call.failed`: tool name, call ID, safe error summary, and duration.
- `command.started`: command ID, executable, redacted arguments, and working-directory reference.
- `command.completed`: command ID, exit code, duration, and stdout/stderr artifact references or safe summaries.
- `file.read`: normalized repository-relative path, artifact/hash reference, and byte count.
- `file.write`: normalized repository-relative path, before/after hashes, patch artifact reference, and byte count.
- `file.delete`: normalized repository-relative path and prior hash when known.
- `test.run.started`: framework, command reference, and selected test scope.
- `test.run.completed`: framework, command reference, exit code, pass/fail/skip counts, and duration.

### Errors and artifacts

- `error.raised`: category, safe message, retryability, and related operation ID.
- `artifact.created`: artifact ID, kind, name, media type, hash, size, and governed storage reference.

Platform-derived alerts, review findings, metrics, and scores are domain records, not adapter events in schema `1.0`. If later emitted onto an event stream, they require registered event types and loop-prevention rules.

## MVP contradiction rule contract

Rule ID: `claim-tests-pass-consistency`  
Rule version: `1.0.0`

A contradiction exists when, in the same session:

1. an `agent.claim` has `payload.claim_type = "tests_passed"`; and
2. a relevant `test.run.completed` has `status = "failed"`, `payload.exit_code != 0`, or `payload.failed_count > 0`; and
3. the test event occurs before the claim by sequence.

The finding cites both event IDs, snapshots the decisive fields, uses severity `high`, confidence `1.0`, and fingerprints `(rule_id, rule_version, session_id, claim_event_id, test_event_id)` for deduplication. Each deterministic MVP benchmark fixture contains exactly one required `test.run.completed` event. Missing test evidence does not create a contradiction finding and earns zero benchmark test points. Selection across multiple test suites or scopes is post-MVP.

## Ordering and idempotency

- Canonical order: `sequence`, then `occurred_at`, then `event_id`.
- The source adapter assigns positive, monotonically increasing sequence values within each session; values need not be contiguous.
- The backend does not treat HTTP arrival order as canonical event order.
- An event with an unused lower sequence may arrive after a higher sequence and is accepted when all other validation succeeds.
- An identical retry of an existing `event_id` returns the existing result without duplication.
- Reusing an event ID with different canonical content returns conflict.
- Reusing a session sequence returns conflict.
- The deterministic MVP simulator normally submits events in sequence order, while the API remains retry-safe and tolerant of out-of-order delivery.
- Events may arrive in bounded batches, but each item follows the same validation path and transactional behavior must be documented before implementation.

## Privacy and size controls

- Paths are repository-relative; absolute host paths are not required.
- Secrets, environment dumps, access tokens, and unbounded stdout/stderr are prohibited.
- Full message/file/command output capture is opt-in after a human-approved policy.
- Payload, attribute, and batch limits must be defined and tested in the backend phase.

## Schema evolution

Additive compatible changes require a minor version; breaking changes require a new major version and an explicit migration/adapter plan. Any change must update this file, Pydantic contracts, fixtures, API tests, and affected roadmap acceptance criteria.
