import type { Metadata } from "next";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { z } from "zod";
import { AppShell } from "@/components/layout/app-shell";
import { ReviewDetail } from "@/components/reviews/review-detail";
import { AgentScopeApiError, api } from "@/lib/api/client";

const idSchema = z.string().uuid();
export const metadata: Metadata = { title: "Trustworthy review" };
export const dynamic = "force-dynamic";

export default async function ReviewPage({ params }: { params: Promise<{ projectId: string; sessionId: string; runId: string }> }) {
  const { projectId, sessionId, runId } = await params;
  if (![projectId, sessionId, runId].every((value) => idSchema.safeParse(value).success)) notFound();
  try {
    const [project, session, run] = await Promise.all([api.project(projectId), api.session(projectId, sessionId), api.review(projectId, sessionId, runId)]);
    return <AppShell project={project}><Link className="back" href={`/projects/${projectId}/sessions/${sessionId}`}><ArrowLeft size={15} aria-hidden="true" /> Back to session evidence</Link><header><span className="eyebrow">Trustworthy review</span><h1>{session.task_name}</h1><p className="lede">Deterministic evidence review · <span className="mono">{run.id}</span></p></header><ReviewDetail projectId={projectId} sessionId={sessionId} run={run} /></AppShell>;
  } catch (error) {
    if (error instanceof AgentScopeApiError && error.status === 404) notFound();
    throw error;
  }
}
