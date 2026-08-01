"""FastAPI dependency wiring for deterministic benchmark scores."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.benchmark.application.service import BenchmarkService
from app.benchmark.infrastructure.repository import SqlAlchemyBenchmarkRepository
from app.db.session import get_db_session


def get_benchmark_service(
    session: Annotated[Session, Depends(get_db_session, scope="function")],
) -> BenchmarkService:
    return BenchmarkService(SqlAlchemyBenchmarkRepository(session))
