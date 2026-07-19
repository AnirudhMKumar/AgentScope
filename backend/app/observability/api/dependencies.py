"""FastAPI dependency wiring for the observability module."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.observability.application.service import ObservabilityService
from app.observability.infrastructure.repository import SqlAlchemyObservabilityRepository


def get_observability_service(
    session: Annotated[Session, Depends(get_db_session, scope="function")],
) -> ObservabilityService:
    return ObservabilityService(SqlAlchemyObservabilityRepository(session))
