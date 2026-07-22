import type { Event, Project, Session } from "@/lib/api/contracts";

export const PROJECT_ID = "11111111-1111-4111-8111-111111111111";
export const AGENT_ID = "22222222-2222-4222-8222-222222222222";
export const SESSION_ID = "33333333-3333-4333-8333-333333333333";

export const project: Project = {
  id: PROJECT_ID, name: "Repository Inspector", slug: "repository-inspector", description: "Stored evidence.",
  created_at: "2026-07-18T10:00:00Z", updated_at: "2026-07-18T10:00:00Z",
};

export const session: Session = {
  id: SESSION_ID, project_id: PROJECT_ID, agent_id: AGENT_ID, external_session_id: "sim-passing-full-id",
  status: "succeeded", task_name: "deterministic-passing-fixture", seed: 41721,
  started_at: "2026-07-18T10:30:01Z", ended_at: "2026-07-18T10:30:12Z", created_at: "2026-07-18T10:30:00Z",
  summary: { status: "succeeded", agent_id: AGENT_ID, agent_name: "deterministic-simulated-agent", started_at: "2026-07-18T10:30:01Z", ended_at: "2026-07-18T10:30:12Z", duration_ms: 11000, event_count: 2, input_tokens: 150, output_tokens: 52, cached_tokens: 10, costs_by_currency: { USD: "0.00150000", XYZ: "2.00000000" } },
};

export function event(sequence: number, occurredAt: string, type = "test.run.completed"): Event {
  return { schema_version: "1.0", event_id: `44444444-4444-4444-8444-${String(sequence).padStart(12, "4")}`, project_id: PROJECT_ID, session_id: SESSION_ID,
    trace_id: null, span_id: null, parent_span_id: null, sequence, occurred_at: occurredAt, received_at: "2026-07-18T10:31:00Z",
    event_type: type, source: { name: "deterministic-simulator", version: "0.2.0" }, actor: { agent_id: AGENT_ID, role: "simulated-coding-agent" }, status: "succeeded",
    correlation: { caused_by_event_id: null, artifact_ids: [] }, usage: null, attributes: { scenario: "passing" },
    payload: { command: "pytest -q", exit_code: 0, passed_count: 4, failed_count: 0, extra_future_field: { safe: true } } };
}
