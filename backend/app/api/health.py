"""Liveness and PostgreSQL readiness endpoints."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import DatabaseUnavailableError, ErrorResponse
from app.db.session import get_db_session, verify_database_connection

router = APIRouter()


class HealthResponse(BaseModel):
    """Service liveness response."""

    status: Literal["ok"] = "ok"
    service: Literal["agentscope-backend"] = "agentscope-backend"


class ReadinessResponse(BaseModel):
    """Service dependency readiness response."""

    status: Literal["ready"] = "ready"
    database: Literal["connected"] = "connected"


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Report process liveness without touching external dependencies."""
    return HealthResponse()


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ErrorResponse}},
)
def ready(session: Annotated[Session, Depends(get_db_session)]) -> ReadinessResponse:
    """Report readiness only after a successful PostgreSQL query."""
    try:
        verify_database_connection(session)
    except SQLAlchemyError as error:
        raise DatabaseUnavailableError from error
    return ReadinessResponse()
