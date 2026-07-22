import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { AppShell } from "@/components/layout/app-shell";
import { SessionList } from "@/components/sessions/session-list";
import { EmptyState } from "@/components/ui/states";
import { AgentScopeApiError, api } from "@/lib/api/client";
import { z } from "zod";

const PAGE_SIZE = 20;
const idSchema = z.string().uuid();

export const metadata: Metadata = { title: "Sessions" };
export const dynamic = "force-dynamic";

function parseOffset(value: string | string[] | undefined): number {
  const input = Array.isArray(value) ? value[0] : value;
  const parsed = Number(input ?? 0);
  return Number.isSafeInteger(parsed) && parsed >= 0 ? parsed : 0;
}

export default async function SessionsPage({ params, searchParams }: { params: Promise<{ projectId: string }>; searchParams: Promise<{ offset?: string | string[] }> }) {
  const { projectId } = await params;
  if (!idSchema.safeParse(projectId).success) notFound();
  const offset = parseOffset((await searchParams).offset);
  try {
    const [project, sessions] = await Promise.all([api.project(projectId), api.sessions(projectId, PAGE_SIZE, offset)]);
    const previous = Math.max(0, offset - PAGE_SIZE);
    return <AppShell project={project}><header className="page-header"><div><span className="eyebrow mono">{project.slug}</span><h1>Sessions</h1><p className="lede">Stored execution sessions for this project.</p></div></header>
      {sessions.length ? <><SessionList projectId={projectId} sessions={sessions} /><nav className="pagination" aria-label="Session pages"><span className="pagination-note">Showing offset {offset}</span><span style={{ display: "flex", gap: 8 }}>
        {offset === 0 ? <span className="button disabled" aria-disabled="true">Previous</span> : <Link className="button" href={`?offset=${previous}`}>Previous</Link>}
        {sessions.length === PAGE_SIZE ? <Link className="button primary" href={`?offset=${offset + PAGE_SIZE}`}>Next</Link> : <span className="button disabled" aria-disabled="true">Next</span>}
      </span></nav></> : <EmptyState title="No stored sessions" action={{ href: "/", label: "Choose another project" }}>Run the deterministic simulator against the backend to create a session for this project.</EmptyState>}
    </AppShell>;
  } catch (error) {
    if (error instanceof AgentScopeApiError && error.status === 404) notFound();
    throw error;
  }
}
