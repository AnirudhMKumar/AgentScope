"""Project, agent, session, artifact, and pagination API contracts."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.observability.domain.constants import (
    MAX_COLLECTION_ITEMS,
    MAX_DESCRIPTION_LENGTH,
    MAX_NAME_LENGTH,
    MAX_SHORT_STRING_LENGTH,
)
from app.observability.domain.enums import AgentKind, SessionStatus


class StrictContract(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class ProjectCreate(StrictContract):
    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    slug: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    description: str = Field(default="", max_length=MAX_DESCRIPTION_LENGTH)

    @field_validator("name", "description")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("slug")
    @classmethod
    def normalized_slug(cls, value: str) -> str:
        if value != value.strip().lower():
            raise ValueError("slug must already be normalized lowercase text")
        return value


class ProjectRead(StrictContract):
    id: UUID
    name: str
    slug: str
    description: str
    created_at: datetime
    updated_at: datetime


class AgentCreate(StrictContract):
    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    kind: AgentKind
    adapter_name: str = Field(min_length=1, max_length=100)
    adapter_version: str = Field(min_length=1, max_length=50)
    configuration_snapshot: dict[str, Any]


class AgentRead(StrictContract):
    id: UUID
    project_id: UUID
    name: str
    kind: AgentKind
    adapter_name: str
    adapter_version: str
    configuration_snapshot: dict[str, Any]
    created_at: datetime


class SessionCreate(StrictContract):
    agent_id: UUID
    external_session_id: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    task_name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    seed: int


class SessionSummary(StrictContract):
    status: SessionStatus
    agent_id: UUID
    agent_name: str
    started_at: datetime | None
    ended_at: datetime | None
    duration_ms: int | None
    event_count: int
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    costs_by_currency: dict[str, Decimal]


class SessionRead(StrictContract):
    id: UUID
    project_id: UUID
    agent_id: UUID
    external_session_id: str
    status: SessionStatus
    task_name: str
    seed: int
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime
    summary: SessionSummary


class ArtifactRead(StrictContract):
    id: UUID
    project_id: UUID
    session_id: UUID
    event_id: UUID
    kind: str
    name: str
    media_type: str
    uri_or_storage_key: str
    sha256: str
    size_bytes: int
    metadata: dict[str, Any]
    created_at: datetime


class Page(StrictContract):
    items: list[Any] = Field(max_length=MAX_COLLECTION_ITEMS)
    limit: int = Field(gt=0)
    offset: int = Field(ge=0)


class RunSummary(StrictContract):
    scenario: str = Field(max_length=MAX_SHORT_STRING_LENGTH)
    project_id: UUID
    agent_id: UUID
    session_id: UUID
    status: SessionStatus
    event_count: int = Field(ge=0)
