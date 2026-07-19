"""SQLAlchemy persistence models for the Phase 2 observability evidence layer."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.db.metadata import metadata


class Base(DeclarativeBase):
    """Declarative base sharing the platform migration metadata."""

    metadata = metadata


class ProjectModel(Base):
    __tablename__ = "projects"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AgentModel(Base):
    __tablename__ = "agents"
    __table_args__ = (UniqueConstraint("id", "project_id", name="uq_agents_id_project_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(32))
    adapter_name: Mapped[str] = mapped_column(String(100))
    adapter_version: Mapped[str] = mapped_column(String(50))
    configuration_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SessionModel(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["agent_id", "project_id"],
            ["agents.id", "agents.project_id"],
            name="fk_sessions_agent_project_agents",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "project_id", name="uq_sessions_id_project_id"),
        CheckConstraint(
            "(status NOT IN ('succeeded', 'failed', 'cancelled')) OR ended_at IS NOT NULL",
            name="terminal_requires_ended_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    agent_id: Mapped[UUID] = mapped_column()
    external_session_id: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(32), default="created")
    task_name: Mapped[str] = mapped_column(String(200))
    seed: Mapped[int] = mapped_column(BigInteger)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TraceModel(Base):
    __tablename__ = "traces"
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_id", "project_id"],
            ["sessions.id", "sessions.project_id"],
            name="fk_traces_session_project_sessions",
            ondelete="CASCADE",
        ),
        UniqueConstraint("id", "session_id", name="uq_traces_id_session_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    project_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column(index=True)
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(32))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SpanModel(Base):
    __tablename__ = "spans"
    __table_args__ = (
        ForeignKeyConstraint(
            ["trace_id", "session_id"],
            ["traces.id", "traces.session_id"],
            name="fk_spans_trace_session_traces",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["parent_span_id", "trace_id", "session_id"],
            ["spans.id", "spans.trace_id", "spans.session_id"],
            name="fk_spans_parent_trace_session_spans",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "trace_id", "session_id", name="uq_spans_id_trace_session"),
        CheckConstraint("duration_ms IS NULL OR duration_ms >= 0", name="non_negative_duration"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    trace_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column(index=True)
    parent_span_id: Mapped[UUID | None] = mapped_column()
    kind: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(32))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(BigInteger)


class EventModel(Base):
    __tablename__ = "events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_id", "project_id"],
            ["sessions.id", "sessions.project_id"],
            name="fk_events_session_project_sessions",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["actor_agent_id", "project_id"],
            ["agents.id", "agents.project_id"],
            name="fk_events_actor_project_agents",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["caused_by_event_id", "session_id", "project_id"],
            ["events.id", "events.session_id", "events.project_id"],
            name="fk_events_cause_session_project_events",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("session_id", "sequence", name="uq_events_session_sequence"),
        UniqueConstraint("id", "session_id", "project_id", name="uq_events_id_session_project"),
        CheckConstraint("sequence > 0", name="positive_sequence"),
        Index("ix_events_session_timeline", "session_id", "sequence", "occurred_at", "id"),
        Index("ix_events_project_type", "project_id", "event_type"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    schema_version: Mapped[str] = mapped_column(String(10))
    project_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column()
    trace_id: Mapped[UUID | None] = mapped_column(index=True)
    span_id: Mapped[UUID | None] = mapped_column(index=True)
    parent_span_id: Mapped[UUID | None] = mapped_column()
    actor_agent_id: Mapped[UUID | None] = mapped_column(index=True)
    sequence: Mapped[int] = mapped_column(BigInteger)
    event_type: Mapped[str] = mapped_column(String(80))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    source: Mapped[dict[str, Any]] = mapped_column(JSONB)
    actor: Mapped[dict[str, Any]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(32))
    correlation: Mapped[dict[str, Any]] = mapped_column(JSONB)
    usage: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    input_tokens: Mapped[int | None] = mapped_column(BigInteger)
    output_tokens: Mapped[int | None] = mapped_column(BigInteger)
    cached_tokens: Mapped[int | None] = mapped_column(BigInteger)
    cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    currency: Mapped[str | None] = mapped_column(String(3))
    attributes: Mapped[dict[str, Any]] = mapped_column(JSONB)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    caused_by_event_id: Mapped[UUID | None] = mapped_column(index=True)
    content_fingerprint: Mapped[str] = mapped_column(String(64))


class ArtifactModel(Base):
    __tablename__ = "artifacts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_id", "project_id"],
            ["sessions.id", "sessions.project_id"],
            name="fk_artifacts_session_project_sessions",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["event_id", "session_id", "project_id"],
            ["events.id", "events.session_id", "events.project_id"],
            name="fk_artifacts_event_session_project_events",
            ondelete="CASCADE",
        ),
        CheckConstraint("size_bytes >= 0", name="non_negative_size"),
        Index("ix_artifacts_session_created", "session_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    project_id: Mapped[UUID] = mapped_column()
    session_id: Mapped[UUID] = mapped_column()
    event_id: Mapped[UUID] = mapped_column()
    kind: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(255))
    media_type: Mapped[str] = mapped_column(String(100))
    uri_or_storage_key: Mapped[str] = mapped_column(String(1000))
    sha256: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    artifact_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
