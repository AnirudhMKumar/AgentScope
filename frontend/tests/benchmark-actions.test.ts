import { beforeEach, describe, expect, it, vi } from "vitest";
import { startBenchmarkAction } from "@/app/projects/[projectId]/sessions/[sessionId]/benchmarks/actions";
import { AgentScopeApiError, api } from "@/lib/api/client";
import { benchmarkRun } from "./benchmark-fixtures";
import { PROJECT_ID, SESSION_ID } from "./fixtures";

vi.mock("server-only", () => ({}));

function formData() {
  const data = new FormData();
  data.set("projectId", PROJECT_ID);
  data.set("sessionId", SESSION_ID);
  return data;
}

describe("start benchmark server action", () => {
  beforeEach(() => vi.restoreAllMocks());

  it.each([
    [
      "benchmark_review_required",
      "The approved deterministic review must run before benchmarking.",
    ],
    ["session_not_benchmarkable", "Only a terminal session can be benchmarked."],
    [
      "benchmark_test_evidence_ambiguous",
      "The MVP benchmark requires at most one test.run.completed event.",
    ],
  ])("returns the typed %s failure without leaking internals", async (code, message) => {
    vi.spyOn(api, "startBenchmark").mockRejectedValue(
      new AgentScopeApiError(409, code, message, "start benchmark"),
    );

    await expect(startBenchmarkAction(null, formData())).resolves.toEqual({
      ok: false,
      code,
      message,
      status: 409,
    });
  });

  it("returns a serializable success result for a stored run", async () => {
    vi.spyOn(api, "startBenchmark").mockResolvedValue(benchmarkRun);
    await expect(startBenchmarkAction(null, formData())).resolves.toEqual({
      ok: true,
      runId: benchmarkRun.id,
    });
  });

  it("does not disguise unexpected programming errors as precondition failures", async () => {
    const unexpected = new TypeError("programming error");
    vi.spyOn(api, "startBenchmark").mockRejectedValue(unexpected);
    await expect(startBenchmarkAction(null, formData())).rejects.toBe(unexpected);
  });
});
