"""SQLAlchemy persistence models for trustworthy review."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.observability.infrastructure.models import Base


class ReviewRunModel(Base):
    __tablename__ = "review_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_id", "project_id"],
            ["sessions.id", "sessions.project_id"],
            name="fk_review_runs_session_project_sessions",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "id", "session_id", "project_id", name="uq_review_runs_id_session_project"
        ),
        UniqueConstraint("session_id", "rule_set_version", name="uq_review_runs_session_rule_set"),
        CheckConstraint(
            "status != 'completed' OR ended_at IS NOT NULL", name="completed_requires_ended_at"
        ),
        Index("ix_review_runs_project_created", "project_id", "created_at", "id"),
        Index("ix_review_runs_session_created", "session_id", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column()
    subject_kind: Mapped[str] = mapped_column(String(32))
    subject_ref: Mapped[str] = mapped_column(String(200))
    reviewer_kind: Mapped[str] = mapped_column(String(32))
    rule_set_version: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(32))
    result: Mapped[str | None] = mapped_column(String(32))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ReviewFindingModel(Base):
    __tablename__ = "review_findings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["review_run_id", "session_id", "project_id"],
            ["review_runs.id", "review_runs.session_id", "review_runs.project_id"],
            name="fk_review_findings_run_session_project_review_runs",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["claim_event_id", "session_id", "project_id"],
            ["events.id", "events.session_id", "events.project_id"],
            name="fk_review_findings_claim_session_project_events",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["test_event_id", "session_id", "project_id"],
            ["events.id", "events.session_id", "events.project_id"],
            name="fk_review_findings_test_session_project_events",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("fingerprint", name="uq_review_findings_fingerprint"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
        CheckConstraint(
            "(decision IS NULL AND decided_by IS NULL AND decided_at IS NULL AND decision_note IS NULL) OR (decision IN ('accepted', 'rejected') AND decided_by IS NOT NULL AND decided_at IS NOT NULL)",  # noqa: E501
            name="decision_metadata_complete",
        ),
        Index("ix_review_findings_run_created", "review_run_id", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    review_run_id: Mapped[UUID] = mapped_column()
    project_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column()
    finding_type: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    status: Mapped[str] = mapped_column(String(32))
    rule_id: Mapped[str] = mapped_column(String(100))
    rule_version: Mapped[str] = mapped_column(String(50))
    evidence_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
    fingerprint: Mapped[str] = mapped_column(String(64))
    claim_event_id: Mapped[UUID] = mapped_column()
    test_event_id: Mapped[UUID] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    decision: Mapped[str | None] = mapped_column(String(32))
    decided_by: Mapped[str | None] = mapped_column(String(200))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_note: Mapped[str | None] = mapped_column(Text)
