"""Transactional application service for the approved trustworthy review workflow."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.core.errors import AppError
from app.review.application.ports import ReviewRepositoryPort
from app.review.application.rule import FINDING_VALUES, evaluate_claim_tests_pass_consistency
from app.review.contracts import (
    ReviewDecisionCreate,
    ReviewFindingRead,
    ReviewRunRead,
    ReviewRunSummary,
)
from app.review.domain.constants import RULE_SET_VERSION
from app.review.domain.enums import ReviewerKind, ReviewRunStatus, ReviewSubjectKind


def _error(status: int, code: str, message: str) -> AppError:
    return AppError(status_code=status, code=code, message=message)


class ReviewService:
    def __init__(self, repository: ReviewRepositoryPort) -> None:
        self.repository = repository

    def start_review(self, project_id: UUID, session_id: UUID) -> tuple[ReviewRunRead, bool]:
        session = self.repository.lock_session(project_id, session_id)
        if session is None:
            raise _error(404, "session_not_found", "Session was not found in this project.")
        if session.status not in {"succeeded", "failed", "cancelled"} or session.ended_at is None:
            raise _error(409, "session_not_reviewable", "Only a completed session can be reviewed.")
        existing = self.repository.get_review_run_for_rule(session_id, RULE_SET_VERSION)
        if existing is not None:
            return self._run_read(existing), False

        now = datetime.now(UTC)
        run = self.repository.create_review_run(
            {
                "project_id": project_id,
                "session_id": session_id,
                "subject_kind": ReviewSubjectKind.SESSION.value,
                "subject_ref": str(session_id),
                "reviewer_kind": ReviewerKind.DETERMINISTIC_RULE.value,
                "rule_set_version": RULE_SET_VERSION,
                "status": ReviewRunStatus.RUNNING.value,
                "started_at": now,
            }
        )
        self.repository.flush()
        evaluation = evaluate_claim_tests_pass_consistency(
            session, self.repository.list_rule_events(session_id)
        )
        for candidate in evaluation.findings:
            if self.repository.get_finding_by_fingerprint(candidate.fingerprint) is None:
                self.repository.create_finding(
                    {
                        "review_run_id": run.id,
                        "project_id": project_id,
                        "session_id": session_id,
                        **FINDING_VALUES,
                        "evidence_snapshot": candidate.evidence_snapshot,
                        "fingerprint": candidate.fingerprint,
                        "claim_event_id": candidate.claim_event_id,
                        "test_event_id": candidate.test_event_id,
                    }
                )
        run.result = evaluation.result.value
        run.status = ReviewRunStatus.COMPLETED.value
        run.ended_at = datetime.now(UTC)
        self.repository.flush()
        return self._run_read(run), True

    def list_review_runs(
        self, project_id: UUID, session_id: UUID, limit: int, offset: int
    ) -> list[ReviewRunSummary]:
        self._require_session(project_id, session_id)
        return [
            self._run_summary(run)
            for run in self.repository.list_review_runs(project_id, session_id, limit, offset)
        ]

    def get_review_run(self, project_id: UUID, session_id: UUID, run_id: UUID) -> ReviewRunRead:
        return self._run_read(self._require_run(project_id, session_id, run_id))

    def list_findings(
        self, project_id: UUID, session_id: UUID, run_id: UUID, limit: int, offset: int
    ) -> list[ReviewFindingRead]:
        self._require_run(project_id, session_id, run_id)
        return [
            ReviewFindingRead.model_validate(item)
            for item in self.repository.list_findings(run_id, limit, offset)
        ]

    def get_finding(
        self, project_id: UUID, session_id: UUID, run_id: UUID, finding_id: UUID
    ) -> ReviewFindingRead:
        self._require_run(project_id, session_id, run_id)
        finding = self.repository.get_finding(run_id, finding_id)
        if finding is None:
            raise _error(404, "review_finding_not_found", "Review finding was not found.")
        return ReviewFindingRead.model_validate(finding)

    def decide_finding(
        self,
        project_id: UUID,
        session_id: UUID,
        run_id: UUID,
        finding_id: UUID,
        request: ReviewDecisionCreate,
    ) -> ReviewFindingRead:
        run = self._require_run(project_id, session_id, run_id)
        if run.status != ReviewRunStatus.COMPLETED.value:
            raise _error(
                409,
                "review_run_not_decidable",
                "Only a completed review run is eligible for a decision.",
            )
        finding = self.repository.get_finding(run_id, finding_id, lock=True)
        if finding is None:
            raise _error(404, "review_finding_not_found", "Review finding was not found.")
        if finding.decision is not None:
            raise _error(
                409, "review_decision_conflict", "This finding already has a final decision."
            )
        finding.decision = request.decision.value
        finding.decided_by = request.decided_by
        finding.decided_at = datetime.now(UTC)
        finding.decision_note = request.note
        self.repository.flush()
        return ReviewFindingRead.model_validate(finding)

    def _require_session(self, project_id: UUID, session_id: UUID) -> Any:
        session = self.repository.lock_session(project_id, session_id)
        if session is None:
            raise _error(404, "session_not_found", "Session was not found in this project.")
        return session

    def _require_run(self, project_id: UUID, session_id: UUID, run_id: UUID) -> Any:
        run = self.repository.get_review_run(project_id, session_id, run_id)
        if run is None:
            raise _error(404, "review_run_not_found", "Review run was not found.")
        return run

    def _run_summary(self, run: Any) -> ReviewRunSummary:
        return ReviewRunSummary.model_validate(
            {
                **self._run_values(run),
                "finding_count": self.repository.finding_count(run.id),
            }
        )

    def _run_read(self, run: Any) -> ReviewRunRead:
        findings = [
            ReviewFindingRead.model_validate(item) for item in self.repository.list_findings(run.id)
        ]
        return ReviewRunRead.model_validate(
            {
                **self._run_values(run),
                "finding_count": len(findings),
                "findings": findings,
            }
        )

    @staticmethod
    def _run_values(run: Any) -> dict[str, Any]:
        return {
            key: getattr(run, key)
            for key in (
                "id",
                "project_id",
                "session_id",
                "subject_kind",
                "subject_ref",
                "reviewer_kind",
                "rule_set_version",
                "status",
                "result",
                "started_at",
                "ended_at",
                "created_at",
            )
        }
