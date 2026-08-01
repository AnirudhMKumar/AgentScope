"""Public Phase 5 deterministic benchmark REST API."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.benchmark.api.dependencies import get_benchmark_service
from app.benchmark.application.service import BenchmarkService
from app.benchmark.contracts import BenchmarkRunRead, BenchmarkRunSummary
from app.core.logging import log_event
from app.observability.domain.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE

router = APIRouter(prefix="/api/v1")
Service = Annotated[BenchmarkService, Depends(get_benchmark_service)]
PageLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]
PageOffset = Annotated[int, Query(ge=0)]
BASE = "/projects/{project_id}/sessions/{session_id}/benchmark-runs"


@router.post(BASE, response_model=BenchmarkRunRead, status_code=status.HTTP_201_CREATED)
def start_benchmark(
    project_id: UUID, session_id: UUID, response: Response, service: Service
) -> BenchmarkRunRead:
    run, created = service.start_benchmark(project_id, session_id)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    log_event(
        "benchmark_completed",
        project_id=str(project_id),
        session_id=str(session_id),
        run_id=str(run.id),
        outcome=f"score_{run.total_value}",
    )
    return run


@router.get(BASE, response_model=list[BenchmarkRunSummary])
def list_benchmark_runs(
    project_id: UUID,
    session_id: UUID,
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[BenchmarkRunSummary]:
    return service.list_runs(project_id, session_id, limit, offset)


@router.get(f"{BASE}/{{run_id}}", response_model=BenchmarkRunRead)
def get_benchmark_run(
    project_id: UUID, session_id: UUID, run_id: UUID, service: Service
) -> BenchmarkRunRead:
    return service.get_run(project_id, session_id, run_id)
