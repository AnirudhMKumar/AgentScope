import { z } from "zod";
import { type StructuredValue } from "./contracts";

const uuid = z.string().uuid();
const utcDateTime = z.string().datetime({ offset: true });
const structuredValue: z.ZodType<StructuredValue> = z.lazy(() =>
  z.union([z.string(), z.number(), z.boolean(), z.null(), z.array(structuredValue), z.record(structuredValue)]),
);

export const reviewFindingSchema = z.object({
  id: uuid, review_run_id: uuid, finding_type: z.string(), title: z.string(), message: z.string(),
  severity: z.literal("high"), confidence: z.string().regex(/^\d+(?:\.\d+)?$/), status: z.literal("open"),
  rule_id: z.literal("claim-tests-pass-consistency"), rule_version: z.literal("1.0.0"),
  evidence_snapshot: z.record(structuredValue), fingerprint: z.string().regex(/^[0-9a-f]{64}$/),
  claim_event_id: uuid, test_event_id: uuid, created_at: utcDateTime,
  decision: z.enum(["accepted", "rejected"]).nullable(), decided_by: z.string().nullable(),
  decided_at: utcDateTime.nullable(), decision_note: z.string().nullable(),
}).strict();

const reviewRunFields = {
  id: uuid, project_id: uuid, session_id: uuid, subject_kind: z.literal("session"),
  subject_ref: z.string(), reviewer_kind: z.literal("deterministic_rule"),
  rule_set_version: z.literal("claim-tests-pass-consistency:1.0.0"),
  status: z.enum(["running", "completed", "failed"]),
  result: z.enum(["consistent", "contradiction", "insufficient_evidence", "not_applicable"]).nullable(),
  started_at: utcDateTime, ended_at: utcDateTime.nullable(), created_at: utcDateTime,
  finding_count: z.number().int().nonnegative(),
};

export const reviewRunSummarySchema = z.object(reviewRunFields).strict();
export const reviewRunSchema = z.object({ ...reviewRunFields, findings: z.array(reviewFindingSchema) }).strict();
export type ReviewFinding = z.infer<typeof reviewFindingSchema>;
export type ReviewRunSummary = z.infer<typeof reviewRunSummarySchema>;
export type ReviewRun = z.infer<typeof reviewRunSchema>;
