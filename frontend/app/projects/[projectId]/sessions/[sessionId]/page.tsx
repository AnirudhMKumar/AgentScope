import type { Metadata } from "next";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { z } from "zod";
import { BenchmarkPanel } from "@/components/benchmarks/benchmark-panel";
import { AppShell } from "@/components/layout/app-shell";
import { ReviewPanel } from "@/components/reviews/review-panel";
import { SessionSummaryView } from "@/components/sessions/session-summary";
import { EventTimeline } from "@/components/timeline/event-timeline";
import { EmptyState } from "@/components/ui/states";
import { Status } from "@/components/ui/status";
import { AgentScopeApiError, api } from "@/lib/api/client";

const idSchema = z.string().uuid();
export const metadata: Metadata = { title: "Session evidence" };
export const dynamic = "force-dynamic";

export default async function SessionPage({ params }: { params: Promise<{ projectId: string; sessionId: string }> }) {
  const { projectId, sessionId } = await params;
  if (!idSchema.safeParse(projectId).success || !idSchema.safeParse(sessionId).success) notFound();
  try {
    const [project, session, events, reviews, benchmarkRuns] = await Promise.all([api.project(projectId), api.session(projectId, sessionId), api.events(projectId, sessionId), api.reviews(projectId, sessionId), api.benchmarkRuns(projectId, sessionId)]);
    return <AppShell project={project}>
      <Link className="back" href={`/projects/${projectId}/sessions`}><ArrowLeft size={15} aria-hidden="true" /> Back to Sessions</Link>
      <header><span className="eyebrow">Session evidence</span><div className="detail-title"><h1>{session.task_name}</h1><Status value={session.summary.status} /></div><p className="lede">{session.summary.agent_name} · <span className="mono">{session.external_session_id}</span></p><p className="technical-line mono">Session ID: {session.id}</p></header>
      <SessionSummaryView session={session} />
      <ReviewPanel projectId={projectId} sessionId={sessionId} runs={reviews} />
      <BenchmarkPanel projectId={projectId} sessionId={sessionId} sessionStatus={session.status} reviewReady={reviews.some((run) => run.status === "completed")} runs={benchmarkRuns} />
      <section aria-labelledby="timeline-heading"><div className="section-heading"><h2 id="timeline-heading">Event timeline</h2><span className="count">{session.summary.event_count} events reported</span></div>{events.length ? <EventTimeline events={events} /> : <EmptyState title="No stored events">This session exists, but the backend has not stored any event evidence for it.</EmptyState>}</section>
    </AppShell>;
  } catch (error) {
    if (error instanceof AgentScopeApiError && error.status === 404) notFound();
    throw error;
  }
}
