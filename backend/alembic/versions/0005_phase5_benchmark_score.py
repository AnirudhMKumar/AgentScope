"""phase 5 deterministic benchmark score persistence

Revision ID: 0005_phase5_benchmark_score
Revises: 0004_phase4_evidence_integrity
Create Date: 2026-07-31 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005_phase5_benchmark_score"
down_revision: str | Sequence[str] | None = "0004_phase4_evidence_integrity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "benchmarks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("version", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("task_definition", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("required_event_types", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metric_definitions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("formula_version", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_benchmarks_project_id_projects",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_benchmarks")),
        sa.UniqueConstraint("id", "project_id", name="uq_benchmarks_id_project"),
        sa.UniqueConstraint(
            "project_id", "name", "version", name="uq_benchmarks_project_name_version"
        ),
    )
    op.create_index(
        "ix_benchmarks_project_lookup",
        "benchmarks",
        ["project_id", "name", "version"],
        unique=False,
    )
    op.create_table(
        "benchmark_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("benchmark_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "configuration_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("simulator_seed", sa.BigInteger(), nullable=False),
        sa.Column("environment_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failure_details", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status = 'completed' AND completed_at IS NOT NULL AND failure_details IS NULL",
            name=op.f("ck_benchmark_runs_completed_state"),
        ),
        sa.ForeignKeyConstraint(
            ["benchmark_id", "project_id"],
            ["benchmarks.id", "benchmarks.project_id"],
            name="fk_benchmark_runs_benchmark_project_benchmarks",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["session_id", "project_id"],
            ["sessions.id", "sessions.project_id"],
            name="fk_benchmark_runs_session_project_sessions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_benchmark_runs")),
        sa.UniqueConstraint(
            "benchmark_id", "session_id", name="uq_benchmark_runs_benchmark_session"
        ),
        sa.UniqueConstraint(
            "id", "project_id", "session_id", name="uq_benchmark_runs_id_project_session"
        ),
    )
    op.create_index(
        "ix_benchmark_runs_project_created",
        "benchmark_runs",
        ["project_id", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_benchmark_runs_session_created",
        "benchmark_runs",
        ["session_id", "created_at", "id"],
        unique=False,
    )
    op.create_table(
        "metrics",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("benchmark_run_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("metric_key", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("value_type", sa.String(length=32), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("direction", sa.String(length=32), nullable=False),
        sa.Column("calculation_version", sa.String(length=50), nullable=False),
        sa.Column("run_value", sa.Integer(), nullable=False),
        sa.Column("awarded_points", sa.Integer(), nullable=False),
        sa.Column("maximum_points", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("run_value IN (0, 1)", name=op.f("ck_metrics_binary_run_value")),
        sa.CheckConstraint(
            "awarded_points >= 0", name=op.f("ck_metrics_non_negative_awarded_points")
        ),
        sa.CheckConstraint("maximum_points > 0", name=op.f("ck_metrics_positive_maximum_points")),
        sa.CheckConstraint(
            "awarded_points <= maximum_points", name=op.f("ck_metrics_points_within_maximum")
        ),
        sa.CheckConstraint(
            "(metric_key = 'completion' AND maximum_points = 50 AND position = 0) OR "
            "(metric_key = 'required_test_result' AND maximum_points = 30 AND position = 1) OR "
            "(metric_key = 'claim_consistency' AND maximum_points = 20 AND position = 2)",
            name=op.f("ck_metrics_approved_components"),
        ),
        sa.ForeignKeyConstraint(
            ["benchmark_run_id", "project_id", "session_id"],
            ["benchmark_runs.id", "benchmark_runs.project_id", "benchmark_runs.session_id"],
            name="fk_metrics_run_project_session_benchmark_runs",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_metrics")),
        sa.UniqueConstraint("benchmark_run_id", "metric_key", name="uq_metrics_run_key"),
        sa.UniqueConstraint("benchmark_run_id", "position", name="uq_metrics_run_position"),
    )
    op.create_index(
        "ix_metrics_run_order", "metrics", ["benchmark_run_id", "position"], unique=False
    )
    op.create_table(
        "scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("benchmark_run_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("score_name", sa.String(length=100), nullable=False),
        sa.Column("total_value", sa.Integer(), nullable=False),
        sa.Column("minimum_value", sa.Integer(), nullable=False),
        sa.Column("maximum_value", sa.Integer(), nullable=False),
        sa.Column("formula_version", sa.String(length=100), nullable=False),
        sa.Column("component_breakdown", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("minimum_value = 0", name=op.f("ck_scores_minimum_zero")),
        sa.CheckConstraint("maximum_value = 100", name=op.f("ck_scores_maximum_one_hundred")),
        sa.CheckConstraint(
            "total_value >= minimum_value AND total_value <= maximum_value",
            name=op.f("ck_scores_total_within_range"),
        ),
        sa.CheckConstraint(
            "formula_version = 'mvp-session-score-v1'",
            name=op.f("ck_scores_approved_formula"),
        ),
        sa.ForeignKeyConstraint(
            ["benchmark_run_id", "project_id", "session_id"],
            ["benchmark_runs.id", "benchmark_runs.project_id", "benchmark_runs.session_id"],
            name="fk_scores_run_project_session_benchmark_runs",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scores")),
        sa.UniqueConstraint("benchmark_run_id", "formula_version", name="uq_scores_run_formula"),
    )
    op.execute(
        """
        CREATE FUNCTION prevent_used_benchmark_mutation() RETURNS trigger AS $$
        BEGIN
            IF EXISTS (SELECT 1 FROM benchmark_runs WHERE benchmark_id = OLD.id) THEN
                RAISE EXCEPTION 'A benchmark definition used by a run is immutable'
                    USING ERRCODE = '23505';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_benchmarks_immutable_after_use
        BEFORE UPDATE ON benchmarks
        FOR EACH ROW EXECUTE FUNCTION prevent_used_benchmark_mutation()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER trg_benchmarks_immutable_after_use ON benchmarks")
    op.execute("DROP FUNCTION prevent_used_benchmark_mutation()")
    op.drop_table("scores")
    op.drop_index("ix_metrics_run_order", table_name="metrics")
    op.drop_table("metrics")
    op.drop_index("ix_benchmark_runs_session_created", table_name="benchmark_runs")
    op.drop_index("ix_benchmark_runs_project_created", table_name="benchmark_runs")
    op.drop_table("benchmark_runs")
    op.drop_index("ix_benchmarks_project_lookup", table_name="benchmarks")
    op.drop_table("benchmarks")
