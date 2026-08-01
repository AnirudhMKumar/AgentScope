"""Public Phase 4 trustworthy review REST API."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.logging import log_event
from app.observability.domain.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.review.api.dependencies import get_review_service
from app.review.application.service import ReviewService
from app.review.contracts import (
    ReviewDecisionCreate,
    ReviewFindingRead,
    ReviewRunRead,
    ReviewRunSummary,
)

router = APIRouter(prefix="/api/v1")
Service = Annotated[ReviewService, Depends(get_review_service)]
PageLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]
PageOffset = Annotated[int, Query(ge=0)]
BASE = "/projects/{project_id}/sessions/{session_id}/reviews"


@router.post(BASE, response_model=ReviewRunRead, status_code=status.HTTP_201_CREATED)
def start_review(
    project_id: UUID, session_id: UUID, response: Response, service: Service
) -> ReviewRunRead:
    run, created = service.start_review(project_id, session_id)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    log_event(
        "review_completed",
        project_id=str(project_id),
        session_id=str(session_id),
        run_id=str(run.id),
        outcome=str(run.result),
    )
    return run


@router.get(BASE, response_model=list[ReviewRunSummary])
def list_review_runs(
    project_id: UUID,
    session_id: UUID,
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[ReviewRunSummary]:
    return service.list_review_runs(project_id, session_id, limit, offset)


@router.get(f"{BASE}/{{run_id}}", response_model=ReviewRunRead)
def get_review_run(
    project_id: UUID, session_id: UUID, run_id: UUID, service: Service
) -> ReviewRunRead:
    return service.get_review_run(project_id, session_id, run_id)


@router.get(f"{BASE}/{{run_id}}/findings", response_model=list[ReviewFindingRead])
def list_findings(
    project_id: UUID,
    session_id: UUID,
    run_id: UUID,
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[ReviewFindingRead]:
    return service.list_findings(project_id, session_id, run_id, limit, offset)


@router.get(f"{BASE}/{{run_id}}/findings/{{finding_id}}", response_model=ReviewFindingRead)
def get_finding(
    project_id: UUID, session_id: UUID, run_id: UUID, finding_id: UUID, service: Service
) -> ReviewFindingRead:
    return service.get_finding(project_id, session_id, run_id, finding_id)


@router.post(
    f"{BASE}/{{run_id}}/findings/{{finding_id}}/decision", response_model=ReviewFindingRead
)
def decide_finding(
    project_id: UUID,
    session_id: UUID,
    run_id: UUID,
    finding_id: UUID,
    request: ReviewDecisionCreate,
    service: Service,
) -> ReviewFindingRead:
    return service.decide_finding(project_id, session_id, run_id, finding_id, request)
