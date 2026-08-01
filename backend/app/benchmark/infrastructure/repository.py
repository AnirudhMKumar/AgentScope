"""PostgreSQL adapter for benchmark persistence and evidence reads."""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.benchmark.infrastructure.models import (
    BenchmarkModel,
    BenchmarkRunModel,
    MetricModel,
    ScoreModel,
)
from app.observability.infrastructure.models import (
    AgentModel,
    EventModel,
    ProjectModel,
    SessionModel,
)
from app.review.infrastructure.models import ReviewFindingModel, ReviewRunModel


class SqlAlchemyBenchmarkRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def lock_project(self, project_id: UUID) -> ProjectModel | None:
        return self.session.scalar(
            select(ProjectModel).where(ProjectModel.id == project_id).with_for_update()
        )

    def lock_session(self, project_id: UUID, session_id: UUID) -> SessionModel | None:
        return self.session.scalar(
            select(SessionModel)
            .where(SessionModel.id == session_id, SessionModel.project_id == project_id)
            .with_for_update()
        )

    def get_agent(self, project_id: UUID, agent_id: UUID) -> AgentModel | None:
        return self.session.scalar(
            select(AgentModel).where(AgentModel.id == agent_id, AgentModel.project_id == project_id)
        )

    def create_benchmark(self, values: dict[str, Any]) -> BenchmarkModel:
        entity = BenchmarkModel(**values)
        self.session.add(entity)
        return entity

    def get_benchmark(self, project_id: UUID, name: str, version: str) -> BenchmarkModel | None:
        return self.session.scalar(
            select(BenchmarkModel).where(
                BenchmarkModel.project_id == project_id,
                BenchmarkModel.name == name,
                BenchmarkModel.version == version,
            )
        )

    def get_benchmark_by_id(self, project_id: UUID, benchmark_id: UUID) -> BenchmarkModel | None:
        return self.session.scalar(
            select(BenchmarkModel).where(
                BenchmarkModel.id == benchmark_id,
                BenchmarkModel.project_id == project_id,
            )
        )

    def get_run_for_benchmark_session(
        self, benchmark_id: UUID, session_id: UUID
    ) -> BenchmarkRunModel | None:
        return self.session.scalar(
            select(BenchmarkRunModel).where(
                BenchmarkRunModel.benchmark_id == benchmark_id,
                BenchmarkRunModel.session_id == session_id,
            )
        )

    def create_run(self, values: dict[str, Any]) -> BenchmarkRunModel:
        entity = BenchmarkRunModel(**values)
        self.session.add(entity)
        return entity

    def get_run(self, project_id: UUID, session_id: UUID, run_id: UUID) -> BenchmarkRunModel | None:
        return self.session.scalar(
            select(BenchmarkRunModel).where(
                BenchmarkRunModel.id == run_id,
                BenchmarkRunModel.project_id == project_id,
                BenchmarkRunModel.session_id == session_id,
            )
        )

    def list_runs(
        self, project_id: UUID, session_id: UUID, limit: int, offset: int
    ) -> list[BenchmarkRunModel]:
        statement = (
            select(BenchmarkRunModel)
            .where(
                BenchmarkRunModel.project_id == project_id,
                BenchmarkRunModel.session_id == session_id,
            )
            .order_by(BenchmarkRunModel.created_at, BenchmarkRunModel.id)
        )
        return list(self.session.scalars(statement.limit(limit).offset(offset)))

    def list_test_events(self, project_id: UUID, session_id: UUID) -> list[EventModel]:
        statement = (
            select(EventModel)
            .where(
                EventModel.project_id == project_id,
                EventModel.session_id == session_id,
                EventModel.event_type == "test.run.completed",
            )
            .order_by(EventModel.sequence, EventModel.occurred_at, EventModel.id)
        )
        return list(self.session.scalars(statement))

    def get_review_run(
        self, project_id: UUID, session_id: UUID, rule_set_version: str
    ) -> ReviewRunModel | None:
        return self.session.scalar(
            select(ReviewRunModel).where(
                ReviewRunModel.project_id == project_id,
                ReviewRunModel.session_id == session_id,
                ReviewRunModel.rule_set_version == rule_set_version,
            )
        )

    def get_contradiction_finding(
        self, review_run_id: UUID, rule_id: str, rule_version: str
    ) -> ReviewFindingModel | None:
        return self.session.scalar(
            select(ReviewFindingModel).where(
                ReviewFindingModel.review_run_id == review_run_id,
                ReviewFindingModel.rule_id == rule_id,
                ReviewFindingModel.rule_version == rule_version,
            )
        )

    def create_metric(self, values: dict[str, Any]) -> MetricModel:
        entity = MetricModel(**values)
        self.session.add(entity)
        return entity

    def list_metrics(self, run_id: UUID) -> list[MetricModel]:
        return list(
            self.session.scalars(
                select(MetricModel)
                .where(MetricModel.benchmark_run_id == run_id)
                .order_by(MetricModel.position)
            )
        )

    def create_score(self, values: dict[str, Any]) -> ScoreModel:
        entity = ScoreModel(**values)
        self.session.add(entity)
        return entity

    def get_score(self, run_id: UUID) -> ScoreModel | None:
        return self.session.scalar(select(ScoreModel).where(ScoreModel.benchmark_run_id == run_id))

    def flush(self) -> None:
        self.session.flush()
