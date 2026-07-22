import "server-only";

import type { z } from "zod";
import {
  agentSchema,
  apiErrorEnvelopeSchema,
  artifactSchema,
  eventSchema,
  projectSchema,
  sessionSchema,
} from "./contracts";

export class AgentScopeApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly context: string,
  ) {
    super(message);
    this.name = "AgentScopeApiError";
  }
}

function apiBaseUrl(): string {
  return (process.env.AGENTSCOPE_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");
}

async function request<T>(path: string, schema: z.ZodType<T>, context: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl()}${path}`, {
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
  } catch {
    throw new AgentScopeApiError(503, "backend_unavailable", "AgentScope backend is unavailable.", context);
  }

  const raw: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const parsed = apiErrorEnvelopeSchema.safeParse(raw);
    throw new AgentScopeApiError(
      response.status,
      parsed.success ? parsed.data.error.code : "unexpected_api_error",
      parsed.success ? parsed.data.error.message : "The backend returned an unexpected error.",
      context,
    );
  }

  const parsed = schema.safeParse(raw);
  if (!parsed.success) {
    throw new AgentScopeApiError(502, "malformed_backend_response", "The backend returned malformed data.", context);
  }
  return parsed.data;
}

function page(path: string, limit: number, offset: number): string {
  const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  return `${path}?${query}`;
}

const EVENT_PAGE_SIZE = 100;
// This is a fail-closed safety ceiling, not a presentation limit: 10,000 pages permits one million events.
const MAX_EVENT_PAGES = 10_000;

async function requestPaginatedCollection<T>(path: string, schema: z.ZodType<T[]>, context: string): Promise<T[]> {
  const values: T[] = [];
  for (let pageNumber = 0; pageNumber < MAX_EVENT_PAGES; pageNumber += 1) {
    const offset = pageNumber * EVENT_PAGE_SIZE;
    const currentPage = await request(page(path, EVENT_PAGE_SIZE, offset), schema, context);
    values.push(...currentPage);
    if (currentPage.length < EVENT_PAGE_SIZE) return values;
  }
  throw new AgentScopeApiError(
    502,
    "pagination_limit_exceeded",
    "The backend returned more event pages than the frontend safety limit permits.",
    context,
  );
}

export const api = {
  projects: (limit = 100, offset = 0) => request(page("/api/v1/projects", limit, offset), projectSchema.array(), "projects"),
  project: (projectId: string) => request(`/api/v1/projects/${projectId}`, projectSchema, "project"),
  agents: (projectId: string) => request(page(`/api/v1/projects/${projectId}/agents`, 100, 0), agentSchema.array(), "agents"),
  sessions: (projectId: string, limit: number, offset: number) =>
    request(page(`/api/v1/projects/${projectId}/sessions`, limit, offset), sessionSchema.array(), "sessions"),
  session: (projectId: string, sessionId: string) =>
    request(`/api/v1/projects/${projectId}/sessions/${sessionId}`, sessionSchema, "session"),
  events: (projectId: string, sessionId: string) =>
    requestPaginatedCollection(
      `/api/v1/projects/${projectId}/sessions/${sessionId}/events`,
      eventSchema.array().max(EVENT_PAGE_SIZE),
      "events",
    ),
  artifacts: (projectId: string, sessionId: string) =>
    request(page(`/api/v1/projects/${projectId}/sessions/${sessionId}/artifacts`, 100, 0), artifactSchema.array(), "artifacts"),
};