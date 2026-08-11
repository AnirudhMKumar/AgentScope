"""Public Phase 2 observability REST API."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.logging import log_event
from app.observability.api.dependencies import get_observability_service
from app.observability.application.service import ObservabilityService
from app.observability.contracts.events import EventCreate, EventRead
from app.observability.contracts.resources import (
    AgentCreate,
    AgentRead,
    ArtifactRead,
    ProjectCreate,
    ProjectRead,
    SessionCreate,
    SessionRead,
)
from app.observability.domain.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE

router = APIRouter(prefix="/api/v1")
Service = Annotated[ObservabilityService, Depends(get_observability_service)]
PageLimit = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]
PageOffset = Annotated[int, Query(ge=0)]


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(request: ProjectCreate, service: Service) -> ProjectRead:
    return service.create_project(request)


@router.get("/projects", response_model=list[ProjectRead])
def list_projects(
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[ProjectRead]:
    return service.list_projects(limit, offset)


@router.get("/projects/{project_id}", response_model=ProjectRead)
def get_project(project_id: UUID, service: Service) -> ProjectRead:
    return service.get_project(project_id)


@router.post(
    "/projects/{project_id}/agents",
    response_model=AgentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_agent(project_id: UUID, request: AgentCreate, service: Service) -> AgentRead:
    return service.create_agent(project_id, request)


@router.get("/projects/{project_id}/agents", response_model=list[AgentRead])
def list_agents(
    project_id: UUID,
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[AgentRead]:
    return service.list_agents(project_id, limit, offset)


@router.get("/projects/{project_id}/agents/{agent_id}", response_model=AgentRead)
def get_agent(project_id: UUID, agent_id: UUID, service: Service) -> AgentRead:
    return service.get_agent(project_id, agent_id)


@router.post(
    "/projects/{project_id}/sessions",
    response_model=SessionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_session(project_id: UUID, request: SessionCreate, service: Service) -> SessionRead:
    return service.create_session(project_id, request)


@router.get("/projects/{project_id}/sessions", response_model=list[SessionRead])
def list_sessions(
    project_id: UUID,
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[SessionRead]:
    return service.list_sessions(project_id, limit, offset)


@router.get("/projects/{project_id}/sessions/{session_id}", response_model=SessionRead)
def get_session(project_id: UUID, session_id: UUID, service: Service) -> SessionRead:
    return service.get_session(project_id, session_id)


@router.post(
    "/projects/{project_id}/sessions/{session_id}/events",
    response_model=EventRead,
    status_code=status.HTTP_201_CREATED,
)
def ingest_event(
    project_id: UUID,
    session_id: UUID,
    request: EventCreate,
    response: Response,
    service: Service,
) -> EventRead:
    event, created = service.ingest_event(project_id, session_id, request)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    log_event(
        "event_ingested",
        project_id=str(project_id),
        session_id=str(session_id),
        outcome="created" if created else "idempotent_replay",
    )
    return event


@router.get(
    "/projects/{project_id}/sessions/{session_id}/events",
    response_model=list[EventRead],
)
def list_events(
    project_id: UUID,
    session_id: UUID,
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[EventRead]:
    return service.list_events(project_id, session_id, limit, offset)


@router.get(
    "/projects/{project_id}/sessions/{session_id}/artifacts",
    response_model=list[ArtifactRead],
)
def list_artifacts(
    project_id: UUID,
    session_id: UUID,
    service: Service,
    limit: PageLimit = DEFAULT_PAGE_SIZE,
    offset: PageOffset = 0,
) -> list[ArtifactRead]:
    return service.list_artifacts(project_id, session_id, limit, offset)


@router.get(
    "/projects/{project_id}/sessions/{session_id}/artifacts/{artifact_id}",
    response_model=ArtifactRead,
)
def get_artifact(
    project_id: UUID,
    session_id: UUID,
    artifact_id: UUID,
    service: Service,
) -> ArtifactRead:
    return service.get_artifact(project_id, session_id, artifact_id)
