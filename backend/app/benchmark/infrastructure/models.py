"""SQLAlchemy persistence models for deterministic benchmark scores."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.observability.infrastructure.models import Base


class BenchmarkModel(Base):
    __tablename__ = "benchmarks"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "name", "version", name="uq_benchmarks_project_name_version"
        ),
        UniqueConstraint("id", "project_id", name="uq_benchmarks_id_project"),
        Index("ix_benchmarks_project_lookup", "project_id", "name", "version"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(160))
    version: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(Text)
    task_definition: Mapped[dict[str, Any]] = mapped_column(JSONB)
    required_event_types: Mapped[list[str]] = mapped_column(JSONB)
    metric_definitions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    formula_version: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BenchmarkRunModel(Base):
    __tablename__ = "benchmark_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["benchmark_id", "project_id"],
            ["benchmarks.id", "benchmarks.project_id"],
            name="fk_benchmark_runs_benchmark_project_benchmarks",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["session_id", "project_id"],
            ["sessions.id", "sessions.project_id"],
            name="fk_benchmark_runs_session_project_sessions",
            ondelete="CASCADE",
        ),
        UniqueConstraint("benchmark_id", "session_id", name="uq_benchmark_runs_benchmark_session"),
        UniqueConstraint(
            "id", "project_id", "session_id", name="uq_benchmark_runs_id_project_session"
        ),
        CheckConstraint(
            "status = 'completed' AND completed_at IS NOT NULL AND failure_details IS NULL",
            name="completed_state",
        ),
        Index("ix_benchmark_runs_session_created", "session_id", "created_at", "id"),
        Index("ix_benchmark_runs_project_created", "project_id", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column()
    benchmark_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column()
    status: Mapped[str] = mapped_column(String(32))
    configuration_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
    simulator_seed: Mapped[int] = mapped_column(BigInteger)
    environment_fingerprint: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failure_details: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MetricModel(Base):
    __tablename__ = "metrics"
    __table_args__ = (
        ForeignKeyConstraint(
            ["benchmark_run_id", "project_id", "session_id"],
            ["benchmark_runs.id", "benchmark_runs.project_id", "benchmark_runs.session_id"],
            name="fk_metrics_run_project_session_benchmark_runs",
            ondelete="CASCADE",
        ),
        UniqueConstraint("benchmark_run_id", "metric_key", name="uq_metrics_run_key"),
        CheckConstraint("run_value IN (0, 1)", name="binary_run_value"),
        CheckConstraint("awarded_points >= 0", name="non_negative_awarded_points"),
        UniqueConstraint("benchmark_run_id", "position", name="uq_metrics_run_position"),
        CheckConstraint("maximum_points > 0", name="positive_maximum_points"),
        CheckConstraint("awarded_points <= maximum_points", name="points_within_maximum"),
        CheckConstraint(
            "(metric_key = 'completion' AND maximum_points = 50 AND position = 0) OR "
            "(metric_key = 'required_test_result' AND maximum_points = 30 AND position = 1) OR "
            "(metric_key = 'claim_consistency' AND maximum_points = 20 AND position = 2)",
            name="approved_components",
        ),
        Index("ix_metrics_run_order", "benchmark_run_id", "position"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    benchmark_run_id: Mapped[UUID] = mapped_column()
    project_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column()
    metric_key: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    value_type: Mapped[str] = mapped_column(String(32))
    unit: Mapped[str] = mapped_column(String(32))
    direction: Mapped[str] = mapped_column(String(32))
    calculation_version: Mapped[str] = mapped_column(String(50))
    run_value: Mapped[int] = mapped_column(Integer)
    awarded_points: Mapped[int] = mapped_column(Integer)
    maximum_points: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer)
    evidence_references: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ScoreModel(Base):
    __tablename__ = "scores"
    __table_args__ = (
        ForeignKeyConstraint(
            ["benchmark_run_id", "project_id", "session_id"],
            ["benchmark_runs.id", "benchmark_runs.project_id", "benchmark_runs.session_id"],
            name="fk_scores_run_project_session_benchmark_runs",
            ondelete="CASCADE",
        ),
        UniqueConstraint("benchmark_run_id", "formula_version", name="uq_scores_run_formula"),
        CheckConstraint("minimum_value = 0", name="minimum_zero"),
        CheckConstraint("maximum_value = 100", name="maximum_one_hundred"),
        CheckConstraint(
            "total_value >= minimum_value AND total_value <= maximum_value",
            name="total_within_range",
        ),
        CheckConstraint(
            "formula_version = 'mvp-session-score-v1'",
            name="approved_formula",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    benchmark_run_id: Mapped[UUID] = mapped_column()
    project_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column()
    score_name: Mapped[str] = mapped_column(String(100))
    total_value: Mapped[int] = mapped_column(Integer)
    minimum_value: Mapped[int] = mapped_column(Integer)
    maximum_value: Mapped[int] = mapped_column(Integer)
    formula_version: Mapped[str] = mapped_column(String(100))
    component_breakdown: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    evidence_references: Mapped[dict[str, Any]] = mapped_column(JSONB)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
