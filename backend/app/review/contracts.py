"""Strict API contracts for trustworthy review."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.review.domain.constants import MAX_DECISION_ACTOR_LENGTH, MAX_DECISION_NOTE_LENGTH
from app.review.domain.enums import (
    ReviewDecision,
    ReviewerKind,
    ReviewFindingStatus,
    ReviewResult,
    ReviewRunStatus,
    ReviewSeverity,
    ReviewSubjectKind,
)


class StrictReviewContract(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class ReviewDecisionCreate(StrictReviewContract):
    decision: ReviewDecision
    decided_by: str = Field(min_length=1, max_length=MAX_DECISION_ACTOR_LENGTH)
    note: str | None = Field(default=None, max_length=MAX_DECISION_NOTE_LENGTH)

    @field_validator("decided_by")
    @classmethod
    def validate_actor(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("decided_by must contain non-whitespace text")
        return value

    @field_validator("note")
    @classmethod
    def normalize_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class ReviewFindingRead(StrictReviewContract):
    id: UUID
    review_run_id: UUID
    finding_type: str
    title: str
    message: str
    severity: ReviewSeverity
    confidence: Decimal
    status: ReviewFindingStatus
    rule_id: str
    rule_version: str
    evidence_snapshot: dict[str, Any]
    fingerprint: str
    claim_event_id: UUID
    test_event_id: UUID
    created_at: datetime
    decision: ReviewDecision | None
    decided_by: str | None
    decided_at: datetime | None
    decision_note: str | None


class ReviewRunSummary(StrictReviewContract):
    id: UUID
    project_id: UUID
    session_id: UUID
    subject_kind: ReviewSubjectKind
    subject_ref: str
    reviewer_kind: ReviewerKind
    rule_set_version: str
    status: ReviewRunStatus
    result: ReviewResult | None
    started_at: datetime
    ended_at: datetime | None
    created_at: datetime
    finding_count: int = Field(ge=0)


class ReviewRunRead(ReviewRunSummary):
    findings: list[ReviewFindingRead]
