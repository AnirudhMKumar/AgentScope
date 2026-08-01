import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "@/lib/api/client";
import { PROJECT_ID, SESSION_ID } from "./fixtures";
import { BENCHMARK_RUN_ID, benchmarkRun } from "./benchmark-fixtures";

vi.mock("server-only", () => ({}));

function response(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function summary(index = 0): Record<string, unknown> {
  const item: Record<string, unknown> = {
    ...benchmarkRun,
    id: index
      ? `99999999-9999-4999-8999-${String(index).padStart(12, "0")}`
      : BENCHMARK_RUN_ID,
  };
  delete item.metrics;
  delete item.score;
  return item;
}

describe("benchmark API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  it("loads every page and preserves backend ordering", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const first = Array.from({ length: 100 }, (_, index) => summary(index + 1));
    const last = summary();
    const fetchMock = vi.fn((input: RequestInfo | URL) =>
      response(new URL(String(input)).searchParams.get("offset") === "0" ? first : [last]),
    );
    vi.stubGlobal("fetch", fetchMock);
    const runs = await api.benchmarkRuns(PROJECT_ID, SESSION_ID);
    expect(runs).toHaveLength(101);
    expect(runs.at(-1)?.id).toBe(BENCHMARK_RUN_ID);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("fails closed on malformed later pages", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const first = Array.from({ length: 100 }, (_, index) => summary(index + 1));
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) =>
        response(
          new URL(String(input)).searchParams.get("offset") === "0"
            ? first
            : [{ invalid: true }],
        ),
      ),
    );
    await expect(api.benchmarkRuns(PROJECT_ID, SESSION_ID)).rejects.toMatchObject({
      code: "malformed_backend_response",
      context: "benchmark runs",
    });
  });

  it.each([201, 200])(
    "treats HTTP %s benchmark results as stored success without recalculating",
    async (status) => {
      vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
      const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        void input;
        void init;
        return response(benchmarkRun, status);
      });
      vi.stubGlobal("fetch", fetchMock);
      await expect(api.startBenchmark(PROJECT_ID, SESSION_ID)).resolves.toEqual(benchmarkRun);
      await expect(api.benchmark(PROJECT_ID, SESSION_ID, BENCHMARK_RUN_ID)).resolves.toEqual(
        benchmarkRun,
      );
      expect(fetchMock.mock.calls[0][1]).toMatchObject({ method: "POST" });
    },
  );
});
