"""Phase 2 observability application behavior and validation."""

import hashlib
import json
from typing import Any
from uuid import UUID

from app.core.errors import AppError
from app.observability.application.ports import ObservabilityRepositoryPort
from app.observability.contracts.events import EventCreate, EventRead
from app.observability.contracts.resources import (
    AgentCreate,
    AgentRead,
    ArtifactRead,
    ProjectCreate,
    ProjectRead,
    SessionCreate,
    SessionRead,
    SessionSummary,
)
from app.observability.domain.constants import (
    MAX_CONFIGURATION_SNAPSHOT_BYTES,
    MAX_EVENT_ATTRIBUTES_BYTES,
    MAX_EVENT_PAYLOAD_BYTES,
)
from app.observability.domain.enums import SessionStatus


def _error(status: int, code: str, message: str, details: Any | None = None) -> AppError:
    return AppError(code=code, message=message, status_code=status, details=details)


def _json_size(value: Any) -> int:
    return len(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    )


def _fingerprint(event: EventCreate) -> str:
    canonical = json.dumps(
        event.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class ObservabilityService:
    def __init__(self, repository: ObservabilityRepositoryPort) -> None:
        self.repository = repository

    def _project(self, project_id: UUID) -> Any:
        project = self.repository.get_project(project_id)
        if project is None:
            raise _error(404, "project_not_found", "Project was not found.")
        return project

    def _agent(self, project_id: UUID, agent_id: UUID) -> Any:
        agent = self.repository.get_agent(project_id, agent_id)
        if agent is None:
            raise _error(404, "agent_not_found", "Agent was not found in this project.")
        return agent

    def _session(self, project_id: UUID, session_id: UUID) -> Any:
        session = self.repository.get_session(project_id, session_id)
        if session is None:
            raise _error(404, "session_not_found", "Session was not found in this project.")
        return session

    def create_project(self, request: ProjectCreate) -> ProjectRead:
        if self.repository.get_project_by_slug(request.slug) is not None:
            raise _error(409, "project_slug_conflict", "Project slug is already in use.")
        project = self.repository.create_project(request.model_dump())
        self.repository.flush()
        return ProjectRead.model_validate(project)

    def list_projects(self, limit: int, offset: int) -> list[ProjectRead]:
        return [
            ProjectRead.model_validate(project)
            for project in self.repository.list_projects(limit, offset)
        ]

    def get_project(self, project_id: UUID) -> ProjectRead:
        return ProjectRead.model_validate(self._project(project_id))

    def create_agent(self, project_id: UUID, request: AgentCreate) -> AgentRead:
        self._project(project_id)
        snapshot = request.model_dump(mode="json")["configuration_snapshot"]
        if _json_size(snapshot) > MAX_CONFIGURATION_SNAPSHOT_BYTES:
            raise _error(
                413,
                "configuration_snapshot_too_large",
                "Agent configuration snapshot exceeds 64 KiB.",
            )
        agent = self.repository.create_agent(
            {"project_id": project_id, **request.model_dump(mode="python")}
        )
        self.repository.flush()
        return AgentRead.model_validate(agent)

    def list_agents(self, project_id: UUID, limit: int, offset: int) -> list[AgentRead]:
        self._project(project_id)
        return [
            AgentRead.model_validate(agent)
            for agent in self.repository.list_agents(project_id, limit, offset)
        ]

    def get_agent(self, project_id: UUID, agent_id: UUID) -> AgentRead:
        return AgentRead.model_validate(self._agent(project_id, agent_id))

    def create_session(self, project_id: UUID, request: SessionCreate) -> SessionRead:
        self._project(project_id)
        self._agent(project_id, request.agent_id)
        session = self.repository.create_session(
            {
                "project_id": project_id,
                **request.model_dump(mode="python"),
                "status": SessionStatus.CREATED.value,
            }
        )
        self.repository.flush()
        return self._session_read(session)

    def list_sessions(self, project_id: UUID, limit: int, offset: int) -> list[SessionRead]:
        self._project(project_id)
        return [
            self._session_read(session)
            for session in self.repository.list_sessions(project_id, limit, offset)
        ]

    def get_session(self, project_id: UUID, session_id: UUID) -> SessionRead:
        return self._session_read(self._session(project_id, session_id))

    def _session_read(self, session: Any) -> SessionRead:
        agent = self._agent(session.project_id, session.agent_id)
        totals = self.repository.session_telemetry(session.id)
        duration_ms = None
        if session.started_at is not None and session.ended_at is not None:
            duration_ms = max(
                0, int((session.ended_at - session.started_at).total_seconds() * 1000)
            )
        summary = SessionSummary(
            status=session.status,
            agent_id=agent.id,
            agent_name=agent.name,
            started_at=session.started_at,
            ended_at=session.ended_at,
            duration_ms=duration_ms,
            **totals,
        )
        return SessionRead(
            id=session.id,
            project_id=session.project_id,
            agent_id=session.agent_id,
            external_session_id=session.external_session_id,
            status=session.status,
            task_name=session.task_name,
            seed=session.seed,
            started_at=session.started_at,
            ended_at=session.ended_at,
            created_at=session.created_at,
            summary=summary,
        )

    def ingest_event(
        self, project_id: UUID, session_id: UUID, event: EventCreate
    ) -> tuple[EventRead, bool]:
        if event.project_id != project_id:
            raise _error(409, "project_identity_conflict", "URL and event project IDs differ.")
        if event.session_id != session_id:
            raise _error(409, "session_identity_conflict", "URL and event session IDs differ.")
        self._validate_sizes(event)
        fingerprint = _fingerprint(event)
        existing = self.repository.get_event(event.event_id)
        if existing is not None:
            if existing.content_fingerprint != fingerprint:
                raise _error(
                    409,
                    "event_identity_conflict",
                    "Event ID was already used with different canonical content.",
                )
            return self._event_read(existing), False

        session = self._session(project_id, session_id)
        sequence_event = self.repository.get_event_by_sequence(session_id, event.sequence)
        if sequence_event is not None:
            raise _error(409, "event_sequence_conflict", "Session sequence is already in use.")

        self._validate_event_ownership(session, event)
        values = event.model_dump(mode="python")
        values["id"] = values.pop("event_id")
        usage = event.usage
        values.update(
            {
                "actor_agent_id": event.actor.agent_id,
                "caused_by_event_id": event.correlation.caused_by_event_id,
                "input_tokens": usage.input_tokens if usage else None,
                "output_tokens": usage.output_tokens if usage else None,
                "cached_tokens": usage.cached_tokens if usage else None,
                "cost": usage.cost if usage else None,
                "currency": usage.currency if usage else None,
                "source": event.source.model_dump(mode="json"),
                "actor": event.actor.model_dump(mode="json"),
                "correlation": event.correlation.model_dump(mode="json"),
                "usage": usage.model_dump(mode="json") if usage else None,
                "payload": event.payload.model_dump(mode="json"),
                "content_fingerprint": fingerprint,
            }
        )
        for key in ("event_type", "status"):
            values[key] = str(values[key])
        event_record = self.repository.create_event(values)
        self.repository.flush()
        self._apply_projection(session, event, event_record.id)
        self.repository.flush()
        return self._event_read(event_record), True

    def _validate_sizes(self, event: EventCreate) -> None:
        if _json_size(event.attributes) > MAX_EVENT_ATTRIBUTES_BYTES:
            raise _error(413, "event_attributes_too_large", "Event attributes exceed 16 KiB.")
        if _json_size(event.payload.model_dump(mode="json")) > MAX_EVENT_PAYLOAD_BYTES:
            raise _error(413, "event_payload_too_large", "Event payload exceeds 128 KiB.")

    def _validate_event_ownership(self, session: Any, event: EventCreate) -> None:
        if event.actor.agent_id is not None:
            self._agent(event.project_id, event.actor.agent_id)
            if event.actor.agent_id != session.agent_id:
                raise _error(
                    409,
                    "actor_ownership_conflict",
                    "Actor agent does not match the single-agent session.",
                )

        trace = None
        if event.trace_id is not None:
            trace = self.repository.get_trace(event.session_id, event.trace_id)
            if event.event_type != "trace.started" and trace is None:
                raise _error(409, "trace_ownership_conflict", "Trace is not in this session.")

        if event.span_id is not None and event.event_type != "span.started":
            span = self.repository.get_span(event.session_id, event.span_id)
            if span is None or span.trace_id != event.trace_id:
                raise _error(409, "span_ownership_conflict", "Span is not in the referenced trace.")

        if event.parent_span_id is not None:
            parent = self.repository.get_span(event.session_id, event.parent_span_id)
            if parent is None or parent.trace_id != event.trace_id:
                raise _error(
                    409,
                    "parent_span_ownership_conflict",
                    "Parent span is not in the referenced trace and session.",
                )

        caused_by = event.correlation.caused_by_event_id
        if caused_by is not None:
            causal_event = self.repository.get_event(caused_by)
            if (
                causal_event is None
                or causal_event.project_id != event.project_id
                or causal_event.session_id != event.session_id
            ):
                raise _error(
                    409,
                    "causal_event_ownership_conflict",
                    "Causal event is not in this project and session.",
                )

        for artifact_id in self._referenced_artifact_ids(event):
            if self.repository.get_artifact(event.session_id, artifact_id) is None:
                raise _error(
                    409,
                    "artifact_ownership_conflict",
                    "Artifact reference is not in this session.",
                )

    @staticmethod
    def _referenced_artifact_ids(event: EventCreate) -> set[UUID]:
        references = set(event.correlation.artifact_ids)
        if event.event_type == "artifact.created":
            return references
        payload = event.payload.model_dump(mode="python")
        for key in ("artifact_id", "patch_artifact_id"):
            value = payload.get(key)
            if isinstance(value, UUID):
                references.add(value)
        for value in payload.get("artifact_ids", []):
            if isinstance(value, UUID):
                references.add(value)
        return references

    def _apply_projection(self, session: Any, event: EventCreate, event_id: UUID) -> None:
        event_type = event.event_type
        if event_type == "session.started":
            if session.status != SessionStatus.CREATED.value:
                raise _error(409, "session_lifecycle_conflict", "Session has already started.")
            if event.payload.task_name != session.task_name or event.payload.seed != session.seed:
                raise _error(
                    409,
                    "session_projection_conflict",
                    "Session start evidence does not match the session task and seed.",
                )
            session.status = SessionStatus.RUNNING.value
            session.started_at = event.occurred_at
        elif event_type in {"session.completed", "session.failed"}:
            if session.status != SessionStatus.RUNNING.value:
                raise _error(409, "session_lifecycle_conflict", "Session is not running.")
            session.status = (
                SessionStatus.SUCCEEDED.value
                if event_type == "session.completed"
                else SessionStatus.FAILED.value
            )
            session.ended_at = event.occurred_at
        elif event_type == "trace.started":
            if self.repository.get_trace(event.session_id, event.trace_id) is not None:
                raise _error(409, "trace_identity_conflict", "Trace already exists.")
            self.repository.create_trace(
                {
                    "id": event.trace_id,
                    "project_id": event.project_id,
                    "session_id": event.session_id,
                    "name": event.payload.name,
                    "status": "running",
                    "started_at": event.occurred_at,
                }
            )
        elif event_type == "trace.completed":
            trace = self.repository.get_trace(event.session_id, event.trace_id)
            if trace is None or trace.status != "running":
                raise _error(409, "trace_lifecycle_conflict", "Trace is not running.")
            trace.status = "succeeded"
            trace.ended_at = event.occurred_at
        elif event_type == "span.started":
            if self.repository.get_trace(event.session_id, event.trace_id) is None:
                raise _error(409, "trace_ownership_conflict", "Trace is not in this session.")
            if self.repository.get_span(event.session_id, event.span_id) is not None:
                raise _error(409, "span_identity_conflict", "Span already exists.")
            self.repository.create_span(
                {
                    "id": event.span_id,
                    "trace_id": event.trace_id,
                    "session_id": event.session_id,
                    "parent_span_id": event.parent_span_id,
                    "kind": event.payload.kind,
                    "name": event.payload.name,
                    "status": "running",
                    "started_at": event.occurred_at,
                }
            )
        elif event_type in {"span.completed", "span.failed"}:
            span = self.repository.get_span(event.session_id, event.span_id)
            if span is None or span.status != "running":
                raise _error(409, "span_lifecycle_conflict", "Span is not running.")
            span.status = "succeeded" if event_type == "span.completed" else "failed"
            span.ended_at = event.occurred_at
            span.duration_ms = event.payload.duration_ms
        elif event_type == "artifact.created":
            payload = event.payload
            if self.repository.get_artifact(event.session_id, payload.artifact_id) is not None:
                raise _error(409, "artifact_identity_conflict", "Artifact already exists.")
            self.repository.create_artifact(
                {
                    "id": payload.artifact_id,
                    "project_id": event.project_id,
                    "session_id": event.session_id,
                    "event_id": event_id,
                    "kind": payload.kind,
                    "name": payload.name,
                    "media_type": payload.media_type,
                    "uri_or_storage_key": payload.uri_or_storage_key,
                    "sha256": payload.sha256,
                    "size_bytes": payload.size_bytes,
                    "artifact_metadata": payload.metadata,
                }
            )

    def list_events(
        self, project_id: UUID, session_id: UUID, limit: int, offset: int
    ) -> list[EventRead]:
        self._session(project_id, session_id)
        return [
            self._event_read(event)
            for event in self.repository.list_events(session_id, limit, offset)
        ]

    @staticmethod
    def _event_read(event: Any) -> EventRead:
        return EventRead(
            schema_version=event.schema_version,
            event_id=event.id,
            project_id=event.project_id,
            session_id=event.session_id,
            trace_id=event.trace_id,
            span_id=event.span_id,
            parent_span_id=event.parent_span_id,
            sequence=event.sequence,
            occurred_at=event.occurred_at,
            received_at=event.received_at,
            event_type=event.event_type,
            source=event.source,
            actor=event.actor,
            status=event.status,
            correlation=event.correlation,
            usage=event.usage,
            attributes=event.attributes,
            payload=event.payload,
        )

    def list_artifacts(
        self, project_id: UUID, session_id: UUID, limit: int, offset: int
    ) -> list[ArtifactRead]:
        self._session(project_id, session_id)
        return [
            self._artifact_read(item)
            for item in self.repository.list_artifacts(session_id, limit, offset)
        ]

    def get_artifact(self, project_id: UUID, session_id: UUID, artifact_id: UUID) -> ArtifactRead:
        self._session(project_id, session_id)
        artifact = self.repository.get_artifact(session_id, artifact_id)
        if artifact is None:
            raise _error(404, "artifact_not_found", "Artifact was not found in this session.")
        return self._artifact_read(artifact)

    @staticmethod
    def _artifact_read(artifact: Any) -> ArtifactRead:
        return ArtifactRead(
            id=artifact.id,
            project_id=artifact.project_id,
            session_id=artifact.session_id,
            event_id=artifact.event_id,
            kind=artifact.kind,
            name=artifact.name,
            media_type=artifact.media_type,
            uri_or_storage_key=artifact.uri_or_storage_key,
            sha256=artifact.sha256,
            size_bytes=artifact.size_bytes,
            metadata=artifact.artifact_metadata,
            created_at=artifact.created_at,
        )
