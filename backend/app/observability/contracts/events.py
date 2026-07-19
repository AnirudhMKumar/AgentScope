"""Strict normalized event schema 1.0 contracts."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator, model_validator

from app.observability.domain.constants import (
    MAX_COLLECTION_ITEMS,
    MAX_NAME_LENGTH,
    MAX_PATH_LENGTH,
    MAX_ROLE_LENGTH,
    MAX_SHORT_STRING_LENGTH,
    MAX_SUMMARY_LENGTH,
)


class StrictEventModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(StrictEventModel):
    name: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=50)


class Actor(StrictEventModel):
    agent_id: UUID | None
    role: str = Field(min_length=1, max_length=MAX_ROLE_LENGTH)


class Correlation(StrictEventModel):
    caused_by_event_id: UUID | None = None
    artifact_ids: list[UUID] = Field(default_factory=list, max_length=MAX_COLLECTION_ITEMS)


class Usage(StrictEventModel):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cached_tokens: int = Field(ge=0)
    cost: Decimal = Field(ge=0, max_digits=20, decimal_places=8)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class EventEnvelope(StrictEventModel):
    schema_version: Literal["1.0"]
    event_id: UUID
    project_id: UUID
    session_id: UUID
    trace_id: UUID | None = None
    span_id: UUID | None = None
    parent_span_id: UUID | None = None
    sequence: int = Field(gt=0)
    occurred_at: datetime
    source: Source
    actor: Actor
    correlation: Correlation
    usage: Usage | None = None
    attributes: dict[str, Any]

    @field_validator("occurred_at")
    @classmethod
    def require_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() != timedelta(0):
            raise ValueError("occurred_at must be timezone-aware UTC")
        return value.astimezone(UTC)


class SessionStartedPayload(StrictEventModel):
    task_name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    seed: int
    configuration_fingerprint: str = Field(min_length=1, max_length=128)


class SessionCompletedPayload(StrictEventModel):
    outcome_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    duration_ms: int = Field(ge=0)


class SessionFailedPayload(StrictEventModel):
    failure_category: str = Field(min_length=1, max_length=MAX_SHORT_STRING_LENGTH)
    error_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    duration_ms: int = Field(ge=0)


class TraceStartedPayload(StrictEventModel):
    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)


class TraceCompletedPayload(StrictEventModel):
    duration_ms: int = Field(ge=0)


class SpanStartedPayload(StrictEventModel):
    kind: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)


class SpanCompletedPayload(StrictEventModel):
    result_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    duration_ms: int = Field(ge=0)


class SpanFailedPayload(StrictEventModel):
    error_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    duration_ms: int = Field(ge=0)


class MessageSentPayload(StrictEventModel):
    message_id: UUID
    sender_role: str = Field(min_length=1, max_length=MAX_ROLE_LENGTH)
    recipient_role: str | None = Field(default=None, max_length=MAX_ROLE_LENGTH)
    content_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)


class AgentClaimPayload(StrictEventModel):
    claim_type: Literal["tests_passed"]
    claim_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    subject_refs: list[str] = Field(default_factory=list, max_length=MAX_COLLECTION_ITEMS)


class ToolCallStartedPayload(StrictEventModel):
    tool_name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    call_id: UUID
    input_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)


class ToolCallCompletedPayload(StrictEventModel):
    tool_name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    call_id: UUID
    result_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    duration_ms: int = Field(ge=0)


class ToolCallFailedPayload(StrictEventModel):
    tool_name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    call_id: UUID
    error_summary: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    duration_ms: int = Field(ge=0)


def repository_relative_path(value: str) -> str:
    if not value or len(value) > MAX_PATH_LENGTH:
        raise ValueError("path must be non-empty and within the documented length limit")
    if "\\" in value or PureWindowsPath(value).is_absolute() or PurePosixPath(value).is_absolute():
        raise ValueError("path must be repository-relative and use forward slashes")
    if ".." in PurePosixPath(value).parts:
        raise ValueError("path must not escape the repository")
    return value


class CommandStartedPayload(StrictEventModel):
    command_id: UUID
    executable: str = Field(min_length=1, max_length=MAX_SHORT_STRING_LENGTH)
    arguments: list[str] = Field(default_factory=list, max_length=MAX_COLLECTION_ITEMS)
    working_directory: str = Field(max_length=MAX_PATH_LENGTH)

    @field_validator("working_directory")
    @classmethod
    def validate_working_directory(cls, value: str) -> str:
        return repository_relative_path(value)


class CommandCompletedPayload(StrictEventModel):
    command_id: UUID
    exit_code: int
    duration_ms: int = Field(ge=0)
    stdout_summary: str = Field(default="", max_length=MAX_SUMMARY_LENGTH)
    stderr_summary: str = Field(default="", max_length=MAX_SUMMARY_LENGTH)
    artifact_ids: list[UUID] = Field(default_factory=list, max_length=MAX_COLLECTION_ITEMS)


class FileReadPayload(StrictEventModel):
    path: str = Field(max_length=MAX_PATH_LENGTH)
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    artifact_id: UUID | None = None
    byte_count: int = Field(ge=0)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        return repository_relative_path(value)


class FileWritePayload(StrictEventModel):
    path: str = Field(max_length=MAX_PATH_LENGTH)
    before_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    after_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    patch_artifact_id: UUID | None = None
    byte_count: int = Field(ge=0)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        return repository_relative_path(value)


class FileDeletePayload(StrictEventModel):
    path: str = Field(max_length=MAX_PATH_LENGTH)
    prior_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        return repository_relative_path(value)


class TestRunStartedPayload(StrictEventModel):
    framework: str = Field(min_length=1, max_length=100)
    command: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    test_scope: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)


class TestRunCompletedPayload(StrictEventModel):
    framework: str = Field(min_length=1, max_length=100)
    command: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    exit_code: int
    passed_count: int = Field(ge=0)
    failed_count: int = Field(ge=0)
    skipped_count: int = Field(ge=0)
    duration_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def status_counts_agree(self) -> "TestRunCompletedPayload":
        if self.exit_code == 0 and self.failed_count > 0:
            raise ValueError("a zero exit code cannot report failed tests")
        return self


class ErrorRaisedPayload(StrictEventModel):
    category: str = Field(min_length=1, max_length=MAX_SHORT_STRING_LENGTH)
    safe_message: str = Field(min_length=1, max_length=MAX_SUMMARY_LENGTH)
    retryable: bool
    related_operation_id: UUID | None = None


class ArtifactCreatedPayload(StrictEventModel):
    artifact_id: UUID
    kind: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=MAX_SHORT_STRING_LENGTH)
    media_type: str = Field(min_length=1, max_length=100)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(ge=0)
    uri_or_storage_key: str = Field(min_length=1, max_length=MAX_PATH_LENGTH)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SessionStartedEvent(EventEnvelope):
    event_type: Literal["session.started"]
    status: Literal["started"]
    payload: SessionStartedPayload


class SessionCompletedEvent(EventEnvelope):
    event_type: Literal["session.completed"]
    status: Literal["succeeded"]
    payload: SessionCompletedPayload


class SessionFailedEvent(EventEnvelope):
    event_type: Literal["session.failed"]
    status: Literal["failed"]
    payload: SessionFailedPayload


class TraceEventBase(EventEnvelope):
    @model_validator(mode="after")
    def require_trace(self) -> "TraceEventBase":
        if self.trace_id is None:
            raise ValueError("trace_id is required for trace lifecycle events")
        if self.span_id is not None or self.parent_span_id is not None:
            raise ValueError("trace lifecycle events cannot identify a span")
        return self


class TraceStartedEvent(TraceEventBase):
    event_type: Literal["trace.started"]
    status: Literal["started"]
    payload: TraceStartedPayload


class TraceCompletedEvent(TraceEventBase):
    event_type: Literal["trace.completed"]
    status: Literal["succeeded"]
    payload: TraceCompletedPayload


class SpanEventBase(EventEnvelope):
    @model_validator(mode="after")
    def require_span(self) -> "SpanEventBase":
        if self.trace_id is None or self.span_id is None:
            raise ValueError("trace_id and span_id are required for span lifecycle events")
        return self


class SpanStartedEvent(SpanEventBase):
    event_type: Literal["span.started"]
    status: Literal["started"]
    payload: SpanStartedPayload


class SpanCompletedEvent(SpanEventBase):
    event_type: Literal["span.completed"]
    status: Literal["succeeded"]
    payload: SpanCompletedPayload


class SpanFailedEvent(SpanEventBase):
    event_type: Literal["span.failed"]
    status: Literal["failed"]
    payload: SpanFailedPayload


class MessageSentEvent(EventEnvelope):
    event_type: Literal["message.sent"]
    status: Literal["succeeded"]
    payload: MessageSentPayload


class AgentClaimEvent(EventEnvelope):
    event_type: Literal["agent.claim"]
    status: Literal["succeeded"]
    payload: AgentClaimPayload


class ToolCallStartedEvent(EventEnvelope):
    event_type: Literal["tool.call.started"]
    status: Literal["started"]
    payload: ToolCallStartedPayload


class ToolCallCompletedEvent(EventEnvelope):
    event_type: Literal["tool.call.completed"]
    status: Literal["succeeded"]
    payload: ToolCallCompletedPayload


class ToolCallFailedEvent(EventEnvelope):
    event_type: Literal["tool.call.failed"]
    status: Literal["failed"]
    payload: ToolCallFailedPayload


class CommandStartedEvent(EventEnvelope):
    event_type: Literal["command.started"]
    status: Literal["started"]
    payload: CommandStartedPayload


class CommandCompletedEvent(EventEnvelope):
    event_type: Literal["command.completed"]
    status: Literal["succeeded", "failed"]
    payload: CommandCompletedPayload


class FileReadEvent(EventEnvelope):
    event_type: Literal["file.read"]
    status: Literal["succeeded", "failed"]
    payload: FileReadPayload


class FileWriteEvent(EventEnvelope):
    event_type: Literal["file.write"]
    status: Literal["succeeded", "failed"]
    payload: FileWritePayload


class FileDeleteEvent(EventEnvelope):
    event_type: Literal["file.delete"]
    status: Literal["succeeded", "failed"]
    payload: FileDeletePayload


class TestRunStartedEvent(EventEnvelope):
    event_type: Literal["test.run.started"]
    status: Literal["started"]
    payload: TestRunStartedPayload


class TestRunCompletedEvent(EventEnvelope):
    event_type: Literal["test.run.completed"]
    status: Literal["succeeded", "failed"]
    payload: TestRunCompletedPayload


class ErrorRaisedEvent(EventEnvelope):
    event_type: Literal["error.raised"]
    status: Literal["failed"]
    payload: ErrorRaisedPayload


class ArtifactCreatedEvent(EventEnvelope):
    event_type: Literal["artifact.created"]
    status: Literal["succeeded"]
    payload: ArtifactCreatedPayload


EventCreate = Annotated[
    SessionStartedEvent
    | SessionCompletedEvent
    | SessionFailedEvent
    | TraceStartedEvent
    | TraceCompletedEvent
    | SpanStartedEvent
    | SpanCompletedEvent
    | SpanFailedEvent
    | MessageSentEvent
    | AgentClaimEvent
    | ToolCallStartedEvent
    | ToolCallCompletedEvent
    | ToolCallFailedEvent
    | CommandStartedEvent
    | CommandCompletedEvent
    | FileReadEvent
    | FileWriteEvent
    | FileDeleteEvent
    | TestRunStartedEvent
    | TestRunCompletedEvent
    | ErrorRaisedEvent
    | ArtifactCreatedEvent,
    Field(discriminator="event_type"),
]

event_create_adapter: TypeAdapter[EventCreate] = TypeAdapter(EventCreate)


class EventRead(StrictEventModel):
    schema_version: str
    event_id: UUID
    project_id: UUID
    session_id: UUID
    trace_id: UUID | None
    span_id: UUID | None
    parent_span_id: UUID | None
    sequence: int
    occurred_at: datetime
    received_at: datetime
    event_type: str
    source: Source
    actor: Actor
    status: str
    correlation: Correlation
    usage: Usage | None
    attributes: dict[str, Any]
    payload: dict[str, Any]
