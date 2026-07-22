import { z } from "zod";

const uuid = z.string().uuid();
const utcDateTime = z.string().datetime({ offset: true });
const structuredValue: z.ZodType<StructuredValue> = z.lazy(() =>
  z.union([z.string(), z.number(), z.boolean(), z.null(), z.array(structuredValue), z.record(structuredValue)]),
);

export type StructuredValue =
  | string
  | number
  | boolean
  | null
  | StructuredValue[]
  | { [key: string]: StructuredValue };

export const projectSchema = z.object({
  id: uuid,
  name: z.string(),
  slug: z.string(),
  description: z.string(),
  created_at: utcDateTime,
  updated_at: utcDateTime,
}).strict();

export const agentSchema = z.object({
  id: uuid,
  project_id: uuid,
  name: z.string(),
  kind: z.string(),
  adapter_name: z.string(),
  adapter_version: z.string(),
  configuration_snapshot: z.record(structuredValue),
  created_at: utcDateTime,
}).strict();

export const sessionSummarySchema = z.object({
  status: z.string(),
  agent_id: uuid,
  agent_name: z.string(),
  started_at: utcDateTime.nullable(),
  ended_at: utcDateTime.nullable(),
  duration_ms: z.number().int().nonnegative().nullable(),
  event_count: z.number().int().nonnegative(),
  input_tokens: z.number().int().nonnegative(),
  output_tokens: z.number().int().nonnegative(),
  cached_tokens: z.number().int().nonnegative(),
  costs_by_currency: z.record(z.string().regex(/^\d+(?:\.\d+)?$/)),
}).strict();

export const sessionSchema = z.object({
  id: uuid,
  project_id: uuid,
  agent_id: uuid,
  external_session_id: z.string(),
  status: z.string(),
  task_name: z.string(),
  seed: z.number().int(),
  started_at: utcDateTime.nullable(),
  ended_at: utcDateTime.nullable(),
  created_at: utcDateTime,
  summary: sessionSummarySchema,
}).strict();

export const eventSourceSchema = z.object({ name: z.string(), version: z.string() }).strict();
export const eventActorSchema = z.object({ agent_id: uuid.nullable(), role: z.string() }).strict();
export const correlationSchema = z.object({
  caused_by_event_id: uuid.nullable(),
  artifact_ids: z.array(uuid),
}).strict();
export const usageSchema = z.object({
  input_tokens: z.number().int().nonnegative(),
  output_tokens: z.number().int().nonnegative(),
  cached_tokens: z.number().int().nonnegative(),
  cost: z.string().regex(/^\d+(?:\.\d+)?$/),
  currency: z.string(),
}).strict();

export const eventSchema = z.object({
  schema_version: z.string(),
  event_id: uuid,
  project_id: uuid,
  session_id: uuid,
  trace_id: uuid.nullable(),
  span_id: uuid.nullable(),
  parent_span_id: uuid.nullable(),
  sequence: z.number().int().positive(),
  occurred_at: utcDateTime,
  received_at: utcDateTime,
  event_type: z.string(),
  source: eventSourceSchema,
  actor: eventActorSchema,
  status: z.string(),
  correlation: correlationSchema,
  usage: usageSchema.nullable(),
  attributes: z.record(structuredValue),
  payload: z.record(structuredValue),
}).strict();

export const artifactSchema = z.object({
  id: uuid,
  project_id: uuid,
  session_id: uuid,
  event_id: uuid,
  kind: z.string(),
  name: z.string(),
  media_type: z.string(),
  uri_or_storage_key: z.string(),
  sha256: z.string(),
  size_bytes: z.number().int().nonnegative(),
  metadata: z.record(structuredValue),
  created_at: utcDateTime,
}).strict();

export const apiErrorEnvelopeSchema = z.object({
  error: z.object({ code: z.string(), message: z.string(), details: z.unknown().nullable() }).strict(),
}).strict();

export type Project = z.infer<typeof projectSchema>;
export type Agent = z.infer<typeof agentSchema>;
export type SessionSummary = z.infer<typeof sessionSummarySchema>;
export type Session = z.infer<typeof sessionSchema>;
export type EventSource = z.infer<typeof eventSourceSchema>;
export type EventActor = z.infer<typeof eventActorSchema>;
export type Correlation = z.infer<typeof correlationSchema>;
export type Usage = z.infer<typeof usageSchema>;
export type Event = z.infer<typeof eventSchema>;
export type Artifact = z.infer<typeof artifactSchema>;
export type ApiErrorEnvelope = z.infer<typeof apiErrorEnvelopeSchema>;
