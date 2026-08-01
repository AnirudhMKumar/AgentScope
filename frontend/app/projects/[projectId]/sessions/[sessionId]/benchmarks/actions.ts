"use server";

import { z } from "zod";
import { AgentScopeApiError, api } from "@/lib/api/client";

const ids = z.object({ projectId: z.string().uuid(), sessionId: z.string().uuid() });

export type StartBenchmarkActionResult =
  | { ok: true; runId: string }
  | { ok: false; code: string; message: string; status: number };

export async function startBenchmarkAction(
  _previous: StartBenchmarkActionResult | null,
  formData: FormData,
): Promise<StartBenchmarkActionResult> {
  const parsed = ids.parse(Object.fromEntries(formData));
  try {
    const run = await api.startBenchmark(parsed.projectId, parsed.sessionId);
    return { ok: true, runId: run.id };
  } catch (error) {
    if (error instanceof AgentScopeApiError) {
      return {
        ok: false,
        code: error.code,
        message: error.message,
        status: error.status,
      };
    }
    throw error;
  }
}
