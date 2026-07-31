"""PostgreSQL adapter for review persistence and observability evidence reads."""

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.observability.infrastructure.models import EventModel, SessionModel
from app.review.infrastructure.models import ReviewFindingModel, ReviewRunModel


class SqlAlchemyReviewRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def lock_session(self, project_id: UUID, session_id: UUID) -> SessionModel | None:
        return self.session.scalar(
            select(SessionModel)
            .where(SessionModel.id == session_id, SessionModel.project_id == project_id)
            .with_for_update()
        )

    def create_review_run(self, values: dict[str, Any]) -> ReviewRunModel:
        entity = ReviewRunModel(**values)
        self.session.add(entity)
        return entity

    def get_review_run_for_rule(
        self, session_id: UUID, rule_set_version: str
    ) -> ReviewRunModel | None:
        return self.session.scalar(
            select(ReviewRunModel).where(
                ReviewRunModel.session_id == session_id,
                ReviewRunModel.rule_set_version == rule_set_version,
            )
        )

    def get_review_run(
        self, project_id: UUID, session_id: UUID, run_id: UUID
    ) -> ReviewRunModel | None:
        return self.session.scalar(
            select(ReviewRunModel).where(
                ReviewRunModel.id == run_id,
                ReviewRunModel.project_id == project_id,
                ReviewRunModel.session_id == session_id,
            )
        )

    def list_review_runs(
        self, project_id: UUID, session_id: UUID, limit: int, offset: int
    ) -> list[ReviewRunModel]:
        statement = (
            select(ReviewRunModel)
            .where(ReviewRunModel.project_id == project_id, ReviewRunModel.session_id == session_id)
            .order_by(ReviewRunModel.created_at, ReviewRunModel.id)
        )
        return list(self.session.scalars(statement.limit(limit).offset(offset)))

    def list_rule_events(self, session_id: UUID) -> list[EventModel]:
        statement = (
            select(EventModel)
            .where(
                EventModel.session_id == session_id,
                EventModel.event_type.in_(("agent.claim", "test.run.completed")),
            )
            .order_by(EventModel.sequence, EventModel.occurred_at, EventModel.id)
        )
        return list(self.session.scalars(statement))

    def create_finding(self, values: dict[str, Any]) -> ReviewFindingModel:
        entity = ReviewFindingModel(**values)
        self.session.add(entity)
        return entity

    def get_finding_by_fingerprint(self, fingerprint: str) -> ReviewFindingModel | None:
        return self.session.scalar(
            select(ReviewFindingModel).where(ReviewFindingModel.fingerprint == fingerprint)
        )

    def get_finding(
        self, run_id: UUID, finding_id: UUID, *, lock: bool = False
    ) -> ReviewFindingModel | None:
        statement = select(ReviewFindingModel).where(
            ReviewFindingModel.id == finding_id, ReviewFindingModel.review_run_id == run_id
        )
        return self.session.scalar(statement.with_for_update() if lock else statement)

    def list_findings(
        self, run_id: UUID, limit: int | None = None, offset: int = 0
    ) -> list[ReviewFindingModel]:
        statement = (
            select(ReviewFindingModel)
            .where(ReviewFindingModel.review_run_id == run_id)
            .order_by(ReviewFindingModel.created_at, ReviewFindingModel.id)
        )
        if limit is not None:
            statement = statement.limit(limit).offset(offset)
        return list(self.session.scalars(statement))

    def finding_count(self, run_id: UUID) -> int:
        return (
            self.session.scalar(
                select(func.count(ReviewFindingModel.id)).where(
                    ReviewFindingModel.review_run_id == run_id
                )
            )
            or 0
        )

    def flush(self) -> None:
        self.session.flush()
