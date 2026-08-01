import { z } from "zod";
import { type StructuredValue } from "./contracts";

const uuid = z.string().uuid();
const utcDateTime = z.string().datetime({ offset: true });
const structuredValue: z.ZodType<StructuredValue> = z.lazy(() =>
  z.union([
    z.string(),
    z.number(),
    z.boolean(),
    z.null(),
    z.array(structuredValue),
    z.record(structuredValue),
  ]),
);

const benchmarkIdentitySchema = z
  .object({
    id: uuid,
    name: z.literal("deterministic-simulator-session"),
    version: z.literal("1.0.0"),
    description: z.string(),
    formula_version: z.literal("mvp-session-score-v1"),
  })
  .strict();

export const metricSchema = z
  .object({
    id: uuid,
    metric_key: z.enum(["completion", "required_test_result", "claim_consistency"]),
    name: z.string(),
    description: z.string(),
    value_type: z.literal("integer"),
    unit: z.literal("binary"),
    direction: z.literal("higher_is_better"),
    calculation_version: z.string(),
    run_value: z.number().int().min(0).max(1),
    awarded_points: z.number().int().nonnegative(),
    maximum_points: z.number().int().positive(),
    position: z.number().int().nonnegative(),
    evidence_references: z.record(structuredValue),
  })
  .strict();

export const scoreSchema = z
  .object({
    id: uuid,
    score_name: z.literal("mvp-session-score"),
    total_value: z.number().int().min(0).max(100),
    minimum_value: z.literal(0),
    maximum_value: z.literal(100),
    formula_version: z.literal("mvp-session-score-v1"),
    component_breakdown: z.array(z.record(structuredValue)),
    evidence_references: z.record(structuredValue),
    computed_at: utcDateTime,
  })
  .strict();

const runFields = {
  id: uuid,
  project_id: uuid,
  session_id: uuid,
  status: z.literal("completed"),
  benchmark: benchmarkIdentitySchema,
  simulator_seed: z.number().int(),
  environment_fingerprint: z.string().regex(/^[0-9a-f]{64}$/),
  configuration_snapshot: z.record(structuredValue),
  failure_details: z.string().nullable(),
  started_at: utcDateTime,
  completed_at: utcDateTime.nullable(),
  created_at: utcDateTime,
  total_value: z.number().int().min(0).max(100),
  maximum_value: z.literal(100),
};

export const benchmarkRunSummarySchema = z.object(runFields).strict();
export const benchmarkRunSchema = z
  .object({ ...runFields, metrics: z.array(metricSchema).length(3), score: scoreSchema })
  .strict();

export type BenchmarkMetric = z.infer<typeof metricSchema>;
export type BenchmarkRunSummary = z.infer<typeof benchmarkRunSummarySchema>;
export type BenchmarkRun = z.infer<typeof benchmarkRunSchema>;
