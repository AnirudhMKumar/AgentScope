"""Pure implementation of claim-tests-pass-consistency version 1.0.0."""

import json
from dataclasses import dataclass
from hashlib import sha256
from typing import Any
from uuid import UUID

from app.review.domain.constants import RULE_CONFIDENCE, RULE_ID, RULE_VERSION
from app.review.domain.enums import ReviewFindingStatus, ReviewResult, ReviewSeverity


@dataclass(frozen=True)
class FindingCandidate:
    fingerprint: str
    claim_event_id: UUID
    test_event_id: UUID
    evidence_snapshot: dict[str, Any]


@dataclass(frozen=True)
class RuleEvaluation:
    result: ReviewResult
    findings: tuple[FindingCandidate, ...]


def _payload(event: Any) -> dict[str, Any] | None:
    return event.payload if isinstance(getattr(event, "payload", None), dict) else None


def _valid_test(event: Any) -> bool:
    payload = _payload(event)
    if payload is None:
        return False
    exit_code = payload.get("exit_code")
    failed_count = payload.get("failed_count")
    return (
        isinstance(exit_code, int)
        and not isinstance(exit_code, bool)
        and isinstance(failed_count, int)
        and not isinstance(failed_count, bool)
        and failed_count >= 0
    )


def _failed(test: Any) -> bool:
    payload = _payload(test)
    assert payload is not None
    return test.status == "failed" or payload["exit_code"] != 0 or payload["failed_count"] > 0


def _event_snapshot(event: Any, fields: tuple[str, ...]) -> dict[str, Any]:
    return {
        "event_id": str(event.id),
        "trace_id": str(event.trace_id) if event.trace_id else None,
        "span_id": str(event.span_id) if event.span_id else None,
        "sequence": event.sequence,
        "occurred_at": event.occurred_at.isoformat(),
        "source": {"name": event.source["name"], "version": event.source["version"]},
        "status": event.status,
        "payload": {field: event.payload.get(field) for field in fields},
    }


def _fingerprint(session_id: UUID, claim_id: UUID, test_id: UUID) -> str:
    value = [RULE_ID, RULE_VERSION, str(session_id), str(claim_id), str(test_id)]
    return sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def evaluate_claim_tests_pass_consistency(session: Any, events: list[Any]) -> RuleEvaluation:
    unique_events = list({event.id: event for event in events}.values())
    claims = [
        event
        for event in unique_events
        if event.event_type == "agent.claim"
        and (_payload(event) or {}).get("claim_type") == "tests_passed"
    ]
    if not claims:
        return RuleEvaluation(ReviewResult.NOT_APPLICABLE, ())
    tests = [
        event
        for event in unique_events
        if event.event_type == "test.run.completed" and _valid_test(event)
    ]
    had_qualifying_test = False
    candidates: list[FindingCandidate] = []
    for claim in claims:
        prior_tests = [test for test in tests if test.sequence < claim.sequence]
        had_qualifying_test = had_qualifying_test or bool(prior_tests)
        for test in prior_tests:
            if not _failed(test):
                continue
            snapshot = {
                "session": {
                    "session_id": str(session.id),
                    "status": session.status,
                    "ended_at": session.ended_at.isoformat() if session.ended_at else None,
                },
                "claim_event": _event_snapshot(
                    claim, ("claim_type", "claim_summary", "subject_refs")
                ),
                "test_event": _event_snapshot(
                    test,
                    (
                        "framework",
                        "command",
                        "exit_code",
                        "passed_count",
                        "failed_count",
                        "skipped_count",
                        "duration_ms",
                    ),
                ),
            }
            candidates.append(
                FindingCandidate(
                    _fingerprint(session.id, claim.id, test.id), claim.id, test.id, snapshot
                )
            )
    if candidates:
        return RuleEvaluation(ReviewResult.CONTRADICTION, tuple(candidates))
    return RuleEvaluation(
        ReviewResult.CONSISTENT if had_qualifying_test else ReviewResult.INSUFFICIENT_EVIDENCE, ()
    )


FINDING_VALUES = {
    "finding_type": "claim_test_contradiction",
    "title": "Test-passing claim contradicts recorded evidence",
    "message": "The agent claimed tests passed after a recorded test run showed failure.",
    "severity": ReviewSeverity.HIGH.value,
    "confidence": RULE_CONFIDENCE,
    "status": ReviewFindingStatus.OPEN.value,
    "rule_id": RULE_ID,
    "rule_version": RULE_VERSION,
}
