"""HTTP-only deterministic simulator runner."""

import re
from time import perf_counter
from typing import Any
from uuid import UUID, uuid4

import httpx

from simulator.fixtures import FIXTURE_SEED, Scenario, build_events

PROJECT_SLUG = "agentscope-simulator"
AGENT_NAME = "deterministic-simulated-agent"


def _project_slug(namespace: str | None) -> str:
    if namespace is None:
        return PROJECT_SLUG
    if len(namespace) > 70 or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", namespace) is None:
        raise ValueError("Simulator namespace must be a normalized slug segment.")
    return f"{PROJECT_SLUG}-{namespace}"


class SimulatorClient:
    def __init__(
        self,
        base_url: str,
        transport: httpx.BaseTransport | None = None,
        namespace: str | None = None,
    ) -> None:
        self.project_slug = _project_slug(namespace)
        self.client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=30,
            transport=transport,
        )

    def close(self) -> None:
        self.client.close()

    def _json(self, response: httpx.Response) -> Any:
        response.raise_for_status()
        return response.json()

    def ensure_project(self) -> dict[str, Any]:
        offset = 0
        while True:
            projects = self._json(
                self.client.get("/api/v1/projects", params={"limit": 100, "offset": offset})
            )
            for project in projects:
                if project["slug"] == self.project_slug:
                    return project
            if len(projects) < 100:
                break
            offset += len(projects)
        return self._json(
            self.client.post(
                "/api/v1/projects",
                json={
                    "name": "AgentScope Deterministic Simulator",
                    "slug": self.project_slug,
                    "description": "Safe deterministic Phase 2 simulator fixtures.",
                },
            )
        )

    def ensure_agent(self, project_id: UUID) -> dict[str, Any]:
        path = f"/api/v1/projects/{project_id}/agents"
        agents = self._json(self.client.get(path))
        for agent in agents:
            if agent["name"] == AGENT_NAME:
                return agent
        return self._json(
            self.client.post(
                path,
                json={
                    "name": AGENT_NAME,
                    "kind": "simulated",
                    "adapter_name": "deterministic-simulator",
                    "adapter_version": "0.2.0",
                    "configuration_snapshot": {
                        "fixture_seed": FIXTURE_SEED,
                        "safe_summaries_only": True,
                    },
                },
            )
        )

    def run(self, scenario: Scenario) -> dict[str, Any]:
        project = self.ensure_project()
        project_id = UUID(project["id"])
        agent = self.ensure_agent(project_id)
        agent_id = UUID(agent["id"])
        session = self._json(
            self.client.post(
                f"/api/v1/projects/{project_id}/sessions",
                json={
                    "agent_id": str(agent_id),
                    "external_session_id": f"sim-{scenario}-{uuid4()}",
                    "task_name": f"deterministic-{scenario}-fixture",
                    "seed": FIXTURE_SEED,
                },
            )
        )
        session_id = UUID(session["id"])
        events = build_events(scenario, project_id, agent_id, session_id)
        event_path = f"/api/v1/projects/{project_id}/sessions/{session_id}/events"
        event_request_durations_ms: list[float] = []
        ingest_started = perf_counter()
        for event in events:
            request_started = perf_counter()
            self._json(self.client.post(event_path, json=event))
            event_request_durations_ms.append((perf_counter() - request_started) * 1000)
        ingest_duration_ms = (perf_counter() - ingest_started) * 1000
        completed = self._json(
            self.client.get(f"/api/v1/projects/{project_id}/sessions/{session_id}")
        )
        timeline = self._json(self.client.get(event_path, params={"limit": 100}))
        return {
            "scenario": scenario,
            "project_id": str(project_id),
            "agent_id": str(agent_id),
            "session_id": str(session_id),
            "status": completed["status"],
            "event_count": len(timeline),
            "ingest_duration_ms": round(ingest_duration_ms, 3),
            "event_request_durations_ms": [
                round(duration, 3) for duration in event_request_durations_ms
            ],
        }
