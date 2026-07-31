"""FastAPI dependency wiring for trustworthy review."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.review.application.service import ReviewService
from app.review.infrastructure.repository import SqlAlchemyReviewRepository


def get_review_service(
    session: Annotated[Session, Depends(get_db_session, scope="function")],
) -> ReviewService:
    return ReviewService(SqlAlchemyReviewRepository(session))
