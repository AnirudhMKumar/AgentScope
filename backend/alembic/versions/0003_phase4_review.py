"""phase 4 trustworthy review persistence

Revision ID: 0003_phase4_review
Revises: 0002_phase2_observability
Create Date: 2026-07-25 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_phase4_review"
down_revision: str | Sequence[str] | None = "0002_phase2_observability"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "review_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("subject_kind", sa.String(length=32), nullable=False),
        sa.Column("subject_ref", sa.String(length=200), nullable=False),
        sa.Column("reviewer_kind", sa.String(length=32), nullable=False),
        sa.Column("rule_set_version", sa.String(length=160), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("result", sa.String(length=32), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status != 'completed' OR ended_at IS NOT NULL",
            name=op.f("ck_review_runs_completed_requires_ended_at"),
        ),
        sa.ForeignKeyConstraint(
            ["session_id", "project_id"],
            ["sessions.id", "sessions.project_id"],
            name="fk_review_runs_session_project_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_review_runs")),
        sa.UniqueConstraint(
            "session_id", "rule_set_version", name="uq_review_runs_session_rule_set"
        ),
    )
    op.create_index(
        "ix_review_runs_project_created",
        "review_runs",
        ["project_id", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_review_runs_session_created",
        "review_runs",
        ["session_id", "created_at", "id"],
        unique=False,
    )
    op.create_table(
        "review_findings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("review_run_id", sa.Uuid(), nullable=False),
        sa.Column("finding_type", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("rule_id", sa.String(length=100), nullable=False),
        sa.Column("rule_version", sa.String(length=50), nullable=False),
        sa.Column("evidence_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("claim_event_id", sa.Uuid(), nullable=False),
        sa.Column("test_event_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("decision", sa.String(length=32), nullable=True),
        sa.Column("decided_by", sa.String(length=200), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1", name=op.f("ck_review_findings_confidence_range")
        ),
        sa.CheckConstraint(
            "(decision IS NULL AND decided_by IS NULL AND decided_at IS NULL AND decision_note IS NULL) OR (decision IN ('accepted', 'rejected') AND decided_by IS NOT NULL AND decided_at IS NOT NULL)",  # noqa: E501
            name=op.f("ck_review_findings_decision_metadata_complete"),
        ),
        sa.ForeignKeyConstraint(
            ["review_run_id"],
            ["review_runs.id"],
            name=op.f("fk_review_findings_review_run_id_review_runs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_review_findings")),
        sa.UniqueConstraint("fingerprint", name="uq_review_findings_fingerprint"),
    )
    op.create_index(
        "ix_review_findings_run_created",
        "review_findings",
        ["review_run_id", "created_at", "id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_review_findings_run_created", table_name="review_findings")
    op.drop_table("review_findings")
    op.drop_index("ix_review_runs_session_created", table_name="review_runs")
    op.drop_index("ix_review_runs_project_created", table_name="review_runs")
    op.drop_table("review_runs")
