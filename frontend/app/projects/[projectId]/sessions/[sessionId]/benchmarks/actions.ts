"use server";

import { redirect } from "next/navigation";
import { z } from "zod";
import { api } from "@/lib/api/client";

const ids = z.object({ projectId: z.string().uuid(), sessionId: z.string().uuid() });

export async function startBenchmarkAction(formData: FormData): Promise<never> {
  const parsed = ids.parse(Object.fromEntries(formData));
  const run = await api.startBenchmark(parsed.projectId, parsed.sessionId);
  redirect(
    `/projects/${parsed.projectId}/sessions/${parsed.sessionId}/benchmarks/${run.id}`,
  );
}
