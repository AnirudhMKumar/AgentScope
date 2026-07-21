import { describe, expect, it } from "vitest";
import { apiErrorEnvelopeSchema, eventSchema, projectSchema, sessionSchema } from "@/lib/api/contracts";
import { event, project, session } from "./fixtures";

describe("Phase 2 response contracts", () => {
  it("accepts projects, sessions, timelines, nullable timestamps, decimal costs, and unknown payload fields", () => {
    expect(projectSchema.parse(project)).toEqual(project);
    expect(sessionSchema.parse(session).summary.costs_by_currency.XYZ).toBe("2.00000000");
    expect(sessionSchema.parse({ ...session, ended_at: null, summary: { ...session.summary, ended_at: null } }).ended_at).toBeNull();
    expect(eventSchema.array().parse([event(1, "2026-07-18T10:00:02Z")])[0].payload.extra_future_field).toEqual({ safe: true });
  });
  it("accepts the standard backend error envelope", () => expect(apiErrorEnvelopeSchema.parse({ error: { code: "not_found", message: "Missing", details: null } }).error.code).toBe("not_found"));
  it("rejects malformed backend data", () => { expect(projectSchema.safeParse({ ...project, id: "bad" }).success).toBe(false); expect(sessionSchema.safeParse({ ...session, summary: { ...session.summary, costs_by_currency: { USD: 0.1 } } }).success).toBe(false); });
});
