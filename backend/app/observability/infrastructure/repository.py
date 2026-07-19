"""Synchronous SQLAlchemy repository for observability data."""

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.observability.infrastructure.models import (
    AgentModel,
    ArtifactModel,
    EventModel,
    ProjectModel,
    SessionModel,
    SpanModel,
    TraceModel,
)


class SqlAlchemyObservabilityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _create(self, model_type: type[Any], values: dict[str, Any]) -> Any:
        entity = model_type(**values)
        self.session.add(entity)
        return entity

    def create_project(self, values: dict[str, Any]) -> ProjectModel:
        return self._create(ProjectModel, values)

    def create_agent(self, values: dict[str, Any]) -> AgentModel:
        return self._create(AgentModel, values)

    def create_session(self, values: dict[str, Any]) -> SessionModel:
        return self._create(SessionModel, values)

    def create_trace(self, values: dict[str, Any]) -> TraceModel:
        return self._create(TraceModel, values)

    def create_span(self, values: dict[str, Any]) -> SpanModel:
        return self._create(SpanModel, values)

    def create_event(self, values: dict[str, Any]) -> EventModel:
        return self._create(EventModel, values)

    def create_artifact(self, values: dict[str, Any]) -> ArtifactModel:
        return self._create(ArtifactModel, values)

    def add(self, entity: Any) -> Any:
        self.session.add(entity)
        return entity

    def flush(self) -> None:
        self.session.flush()

    def get_project(self, project_id: UUID) -> ProjectModel | None:
        return self.session.get(ProjectModel, project_id)

    def get_project_by_slug(self, slug: str) -> ProjectModel | None:
        return self.session.scalar(select(ProjectModel).where(ProjectModel.slug == slug))

    def list_projects(self, limit: int, offset: int) -> list[ProjectModel]:
        statement = select(ProjectModel).order_by(ProjectModel.created_at, ProjectModel.id)
        return list(self.session.scalars(statement.limit(limit).offset(offset)))

    def get_agent(self, project_id: UUID, agent_id: UUID) -> AgentModel | None:
        return self.session.scalar(
            select(AgentModel).where(
                AgentModel.id == agent_id,
                AgentModel.project_id == project_id,
            )
        )

    def list_agents(self, project_id: UUID, limit: int, offset: int) -> list[AgentModel]:
        statement = (
            select(AgentModel)
            .where(AgentModel.project_id == project_id)
            .order_by(AgentModel.created_at, AgentModel.id)
        )
        return list(self.session.scalars(statement.limit(limit).offset(offset)))

    def get_session(self, project_id: UUID, session_id: UUID) -> SessionModel | None:
        return self.session.scalar(
            select(SessionModel).where(
                SessionModel.id == session_id,
                SessionModel.project_id == project_id,
            )
        )

    def list_sessions(self, project_id: UUID, limit: int, offset: int) -> list[SessionModel]:
        statement = (
            select(SessionModel)
            .where(SessionModel.project_id == project_id)
            .order_by(SessionModel.created_at, SessionModel.id)
        )
        return list(self.session.scalars(statement.limit(limit).offset(offset)))

    def get_trace(self, session_id: UUID, trace_id: UUID) -> TraceModel | None:
        return self.session.scalar(
            select(TraceModel).where(
                TraceModel.id == trace_id,
                TraceModel.session_id == session_id,
            )
        )

    def get_span(self, session_id: UUID, span_id: UUID) -> SpanModel | None:
        return self.session.scalar(
            select(SpanModel).where(
                SpanModel.id == span_id,
                SpanModel.session_id == session_id,
            )
        )

    def get_event(self, event_id: UUID) -> EventModel | None:
        return self.session.get(EventModel, event_id)

    def get_event_by_sequence(self, session_id: UUID, sequence: int) -> EventModel | None:
        return self.session.scalar(
            select(EventModel).where(
                EventModel.session_id == session_id,
                EventModel.sequence == sequence,
            )
        )

    def list_events(self, session_id: UUID, limit: int, offset: int) -> list[EventModel]:
        statement = (
            select(EventModel)
            .where(EventModel.session_id == session_id)
            .order_by(EventModel.sequence, EventModel.occurred_at, EventModel.id)
        )
        return list(self.session.scalars(statement.limit(limit).offset(offset)))

    def get_artifact(self, session_id: UUID, artifact_id: UUID) -> ArtifactModel | None:
        return self.session.scalar(
            select(ArtifactModel).where(
                ArtifactModel.id == artifact_id,
                ArtifactModel.session_id == session_id,
            )
        )

    def list_artifacts(self, session_id: UUID, limit: int, offset: int) -> list[ArtifactModel]:
        statement = (
            select(ArtifactModel)
            .where(ArtifactModel.session_id == session_id)
            .order_by(ArtifactModel.created_at, ArtifactModel.id)
        )
        return list(self.session.scalars(statement.limit(limit).offset(offset)))

    def session_telemetry(self, session_id: UUID) -> dict[str, Any]:
        totals = self.session.execute(
            select(
                func.count(EventModel.id),
                func.coalesce(func.sum(EventModel.input_tokens), 0),
                func.coalesce(func.sum(EventModel.output_tokens), 0),
                func.coalesce(func.sum(EventModel.cached_tokens), 0),
            ).where(EventModel.session_id == session_id)
        ).one()
        cost_rows = self.session.execute(
            select(EventModel.currency, func.sum(EventModel.cost))
            .where(EventModel.session_id == session_id, EventModel.cost.is_not(None))
            .group_by(EventModel.currency)
        ).all()
        return {
            "event_count": totals[0],
            "input_tokens": totals[1],
            "output_tokens": totals[2],
            "cached_tokens": totals[3],
            "costs_by_currency": {currency: cost for currency, cost in cost_rows},
        }
