"""enforce Phase 4 review evidence ownership

Revision ID: 0004_phase4_evidence_integrity
Revises: 0003_phase4_review
Create Date: 2026-07-26 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_phase4_evidence_integrity"
down_revision: str | Sequence[str] | None = "0003_phase4_review"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("review_findings", sa.Column("project_id", sa.Uuid(), nullable=True))
    op.add_column("review_findings", sa.Column("session_id", sa.Uuid(), nullable=True))
    op.execute(
        """
        UPDATE review_findings AS finding
        SET project_id = run.project_id,
            session_id = run.session_id
        FROM review_runs AS run
        WHERE finding.review_run_id = run.id
        """
    )
    op.alter_column("review_findings", "project_id", nullable=False)
    op.alter_column("review_findings", "session_id", nullable=False)

    op.create_unique_constraint(
        "uq_review_runs_id_session_project",
        "review_runs",
        ["id", "session_id", "project_id"],
    )
    op.drop_constraint(
        op.f("fk_review_findings_review_run_id_review_runs"),
        "review_findings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_review_findings_run_session_project_review_runs",
        "review_findings",
        "review_runs",
        ["review_run_id", "session_id", "project_id"],
        ["id", "session_id", "project_id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_review_findings_claim_session_project_events",
        "review_findings",
        "events",
        ["claim_event_id", "session_id", "project_id"],
        ["id", "session_id", "project_id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_review_findings_test_session_project_events",
        "review_findings",
        "events",
        ["test_event_id", "session_id", "project_id"],
        ["id", "session_id", "project_id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_review_findings_test_session_project_events",
        "review_findings",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_review_findings_claim_session_project_events",
        "review_findings",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_review_findings_run_session_project_review_runs",
        "review_findings",
        type_="foreignkey",
    )
    op.create_foreign_key(
        op.f("fk_review_findings_review_run_id_review_runs"),
        "review_findings",
        "review_runs",
        ["review_run_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.drop_constraint("uq_review_runs_id_session_project", "review_runs", type_="unique")
    op.drop_column("review_findings", "session_id")
    op.drop_column("review_findings", "project_id")
