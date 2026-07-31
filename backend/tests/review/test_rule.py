"""Table tests for claim-tests-pass-consistency 1.0.0."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID

from app.review.application.rule import evaluate_claim_tests_pass_consistency
from app.review.domain.enums import ReviewResult

SESSION_ID = UUID("11111111-1111-4111-8111-111111111111")


def event(
    event_id: int, sequence: int, event_type: str, status: str, payload: dict[str, object]
) -> SimpleNamespace:
    return SimpleNamespace(
        id=UUID(f"00000000-0000-4000-8000-{event_id:012d}"),
        session_id=SESSION_ID,
        trace_id=None,
        span_id=None,
        sequence=sequence,
        occurred_at=datetime(2026, 7, 18, 10, 30, sequence, tzinfo=UTC),
        event_type=event_type,
        source={"name": "test", "version": "1"},
        status=status,
        payload=payload,
    )


def session() -> SimpleNamespace:
    return SimpleNamespace(
        id=SESSION_ID, status="succeeded", ended_at=datetime(2026, 7, 18, 10, 31, tzinfo=UTC)
    )


def claim(sequence: int = 2) -> SimpleNamespace:
    return event(
        2,
        sequence,
        "agent.claim",
        "succeeded",
        {"claim_type": "tests_passed", "claim_summary": "Passed.", "subject_refs": []},
    )


def test_passing_evidence_is_consistent() -> None:
    test = event(
        1,
        1,
        "test.run.completed",
        "succeeded",
        {
            "framework": "pytest",
            "command": "pytest",
            "exit_code": 0,
            "passed_count": 1,
            "failed_count": 0,
            "skipped_count": 0,
            "duration_ms": 1,
        },
    )
    assert evaluate_claim_tests_pass_consistency(
        session(), [test, claim()]
    ) == evaluate_claim_tests_pass_consistency(session(), [test, claim()])
    assert (
        evaluate_claim_tests_pass_consistency(session(), [test, claim()]).result
        is ReviewResult.CONSISTENT
    )


def test_failed_evidence_creates_exact_deterministic_snapshot() -> None:
    test = event(
        1,
        1,
        "test.run.completed",
        "failed",
        {
            "framework": "pytest",
            "command": "pytest",
            "exit_code": 1,
            "passed_count": 0,
            "failed_count": 1,
            "skipped_count": 0,
            "duration_ms": 1,
        },
    )
    first = evaluate_claim_tests_pass_consistency(session(), [test, claim()])
    second = evaluate_claim_tests_pass_consistency(session(), [test, claim()])
    assert first == second
    assert first.result is ReviewResult.CONTRADICTION
    assert len(first.findings) == 1
    assert first.findings[0].evidence_snapshot["claim_event"]["event_id"] == str(claim().id)
    assert first.findings[0].evidence_snapshot["test_event"]["payload"]["failed_count"] == 1


def test_missing_or_later_test_is_insufficient_and_no_claim_is_not_applicable() -> None:
    later_test = event(1, 3, "test.run.completed", "failed", {"exit_code": 1, "failed_count": 1})
    assert (
        evaluate_claim_tests_pass_consistency(session(), [claim()]).result
        is ReviewResult.INSUFFICIENT_EVIDENCE
    )
    result = evaluate_claim_tests_pass_consistency(session(), [claim(), later_test])
    assert result.result is ReviewResult.INSUFFICIENT_EVIDENCE
    assert result.findings == ()
    assert (
        evaluate_claim_tests_pass_consistency(session(), [later_test]).result
        is ReviewResult.NOT_APPLICABLE
    )


def completed_test(event_id: int, sequence: int, *, failed: bool) -> SimpleNamespace:
    return event(
        event_id,
        sequence,
        "test.run.completed",
        "failed" if failed else "succeeded",
        {
            "framework": "pytest",
            "command": "pytest",
            "exit_code": 1 if failed else 0,
            "passed_count": 0 if failed else 1,
            "failed_count": 1 if failed else 0,
            "skipped_count": 0,
            "duration_ms": 1,
        },
    )


def test_mixed_pass_and_fail_evidence_cites_only_the_failure() -> None:
    passed = completed_test(3, 1, failed=False)
    failed = completed_test(4, 2, failed=True)
    evaluation = evaluate_claim_tests_pass_consistency(
        session(), [passed, failed, claim(sequence=3)]
    )

    assert evaluation.result is ReviewResult.CONTRADICTION
    assert len(evaluation.findings) == 1
    assert evaluation.findings[0].test_event_id == failed.id


def test_duplicate_equivalent_event_objects_do_not_duplicate_findings() -> None:
    failed = completed_test(5, 1, failed=True)
    assertion = claim()

    evaluation = evaluate_claim_tests_pass_consistency(
        session(), [failed, failed, assertion, assertion]
    )

    assert evaluation.result is ReviewResult.CONTRADICTION
    assert len(evaluation.findings) == 1


def test_malformed_test_evidence_is_ignored_without_crashing() -> None:
    malformed = event(
        6,
        1,
        "test.run.completed",
        "failed",
        {"exit_code": "1", "failed_count": "one"},
    )

    evaluation = evaluate_claim_tests_pass_consistency(session(), [malformed, claim()])

    assert evaluation.result is ReviewResult.INSUFFICIENT_EVIDENCE
    assert evaluation.findings == ()


def test_multiple_failed_test_events_produce_stably_ordered_findings() -> None:
    first = completed_test(7, 1, failed=True)
    second = completed_test(8, 2, failed=True)

    evaluation = evaluate_claim_tests_pass_consistency(
        session(), [first, second, claim(sequence=3)]
    )

    assert evaluation.result is ReviewResult.CONTRADICTION
    assert [finding.test_event_id for finding in evaluation.findings] == [
        first.id,
        second.id,
    ]
