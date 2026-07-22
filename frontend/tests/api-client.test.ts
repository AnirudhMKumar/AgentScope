import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "@/lib/api/client";
import { event, PROJECT_ID, SESSION_ID } from "./fixtures";

vi.mock("server-only", () => ({}));

function events(startSequence: number, count: number, occurredAt: string) {
  return Array.from({ length: count }, (_, index) => event(startSequence + index, occurredAt));
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { headers: { "Content-Type": "application/json" }, status });
}

function mockedFetch(respond: (url: URL) => Response | Promise<Response>) {
  const fetchMock = vi.fn((input: RequestInfo | URL) => respond(new URL(String(input))));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function requestedOffsets(calls: unknown[][]) {
  return calls.map(([input]) => new URL(String(input)).searchParams.get("offset"));
}

describe("event timeline pagination", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  it("requests one page at offset zero and preserves a short page order", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const supplied = events(1, 12, "2026-07-18T10:00:00Z");
    const fetchMock = mockedFetch(() => jsonResponse(supplied));

    await expect(api.events(PROJECT_ID, SESSION_ID)).resolves.toEqual(supplied);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(requestedOffsets(fetchMock.mock.calls)).toEqual(["0"]);
  });

  it("requests an empty page after an exact full page without sorting stored events", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const supplied = events(1, 100, "2026-07-18T10:00:00Z");
    const fetchMock = mockedFetch((url) => jsonResponse(url.searchParams.get("offset") === "0" ? supplied : []));

    await expect(api.events(PROJECT_ID, SESSION_ID)).resolves.toEqual(supplied);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(requestedOffsets(fetchMock.mock.calls)).toEqual(["0", "100"]);
  });

  it("combines multiple pages in supplied API order despite out-of-order timestamps", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const firstPage = events(1, 100, "2026-07-18T23:00:00Z");
    const secondPage = events(101, 100, "2026-07-18T01:00:00Z");
    const lastPage = events(201, 5, "2026-07-18T12:00:00Z");
    const fetchMock = mockedFetch((url) => {
      const offset = Number(url.searchParams.get("offset"));
      return jsonResponse(offset === 0 ? firstPage : offset === 100 ? secondPage : lastPage);
    });

    const timeline = await api.events(PROJECT_ID, SESSION_ID);

    expect(timeline).toHaveLength(205);
    expect(requestedOffsets(fetchMock.mock.calls)).toEqual(["0", "100", "200"]);
    expect(timeline.map((item) => item.sequence)).toEqual(Array.from({ length: 205 }, (_, index) => index + 1));
    expect(timeline[0].sequence).toBe(1);
    expect(timeline[204].sequence).toBe(205);
  });

  it("throws the typed backend error when a later page fails instead of returning partial evidence", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const firstPage = events(1, 100, "2026-07-18T10:00:00Z");
    const fetchMock = mockedFetch((url) =>
      url.searchParams.get("offset") === "0"
        ? jsonResponse(firstPage)
        : jsonResponse({ error: { code: "database_unavailable", message: "Unavailable", details: null } }, 503),
    );

    await expect(api.events(PROJECT_ID, SESSION_ID)).rejects.toMatchObject({
      status: 503,
      code: "database_unavailable",
      context: "events",
    });
    expect(requestedOffsets(fetchMock.mock.calls)).toEqual(["0", "100"]);
  });

  it("throws a typed malformed-response error when a later page is invalid", async () => {
    vi.stubEnv("AGENTSCOPE_API_BASE_URL", "http://backend.test");
    const firstPage = events(1, 100, "2026-07-18T10:00:00Z");
    const fetchMock = mockedFetch((url) => jsonResponse(url.searchParams.get("offset") === "0" ? firstPage : [{ invalid: true }]));

    await expect(api.events(PROJECT_ID, SESSION_ID)).rejects.toMatchObject({
      status: 502,
      code: "malformed_backend_response",
      context: "events",
    });
    expect(requestedOffsets(fetchMock.mock.calls)).toEqual(["0", "100"]);
  });
});