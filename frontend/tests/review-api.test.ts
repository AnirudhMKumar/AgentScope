import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "@/lib/api/client";
import { event, PROJECT_ID, SESSION_ID } from "./fixtures";

vi.mock("server-only", () => ({}));
const RUN_ID = "55555555-5555-4555-8555-555555555555";
const FINDING_ID = "66666666-6666-4666-8666-666666666666";

function summary(index = 0) {
  return { id: index ? `55555555-5555-4555-8555-${String(index).padStart(12, "0")}` : RUN_ID, project_id: PROJECT_ID, session_id: SESSION_ID, subject_kind: "session", subject_ref: SESSION_ID, reviewer_kind: "deterministic_rule", rule_set_version: "claim-tests-pass-consistency:1.0.0", status: "completed", result: "contradiction", started_at: "2026-07-18T10:31:00Z", ended_at: "2026-07-18T10:31:01Z", created_at: "2026-07-18T10:31:00Z", finding_count: 1 };
}

function finding() {
  return { id: FINDING_ID, review_run_id: RUN_ID, finding_type: "claim_test_contradiction", title: "Contradiction", message: "Evidence conflicts.", severity: "high", confidence: "1.000", status: "open", rule_id: "claim-tests-pass-consistency", rule_version: "1.0.0", evidence_snapshot: { safe: true }, fingerprint: "a".repeat(64), claim_event_id: event(9, "2026-07-18T10:30:09Z").event_id, test_event_id: event(8, "2026-07-18T10:30:08Z").event_id, created_at: "2026-07-18T10:31:01Z", decision: null, decided_by: null, decided_at: null, decision_note: null };
}

function response(body: unknown) {
  return new Response(JSON.stringify(body), { headers: { "Content-Type": "application/json" } });
}

describe("review API client", () => {
  afterEach(() => { vi.unstubAllGlobals(); vi.unstubAllEnvs(); });

  it("loads every review page and preserves backend order", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const first = Array.from({ length: 100 }, (_, index) => summary(index + 1));
    const last = [summary()];
    const fetchMock = vi.fn((input: RequestInfo | URL) => response(new URL(String(input)).searchParams.get("offset") === "0" ? first : last));
    vi.stubGlobal("fetch", fetchMock);
    await expect(api.reviews(PROJECT_ID, SESSION_ID)).resolves.toEqual([...first, ...last]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("rejects malformed later review pages", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const first = Array.from({ length: 100 }, (_, index) => summary(index + 1));
    vi.stubGlobal("fetch", vi.fn((input: RequestInfo | URL) => response(new URL(String(input)).searchParams.get("offset") === "0" ? first : [{ invalid: true }])));
    await expect(api.reviews(PROJECT_ID, SESSION_ID)).rejects.toMatchObject({ code: "malformed_backend_response", context: "reviews" });
  });

  it("sends typed review creation and final decision requests", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const run = { ...summary(), findings: [finding()] };
    const fetchMock = vi.fn((...args: Parameters<typeof fetch>) => response(String(args[0]).endsWith("/decision") ? { ...finding(), decision: "accepted", decided_by: "reviewer", decided_at: "2026-07-18T10:32:00Z" } : run));
    vi.stubGlobal("fetch", fetchMock);
    await expect(api.startReview(PROJECT_ID, SESSION_ID)).resolves.toEqual(run);
    await expect(api.decideFinding(PROJECT_ID, SESSION_ID, RUN_ID, FINDING_ID, { decision: "accepted", decided_by: "reviewer", note: null })).resolves.toMatchObject({ decision: "accepted" });
    expect(fetchMock.mock.calls[0][1]).toMatchObject({ method: "POST" });
    expect(fetchMock.mock.calls[1][1]).toMatchObject({ method: "POST" });
  });
});
