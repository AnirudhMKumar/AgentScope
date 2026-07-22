import { redirect } from "next/navigation";
import { AppShell } from "@/components/layout/app-shell";
import { ProjectChooser } from "@/components/projects/project-chooser";
import { EmptyState } from "@/components/ui/states";
import { api } from "@/lib/api/client";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const projects = await api.projects();
  if (projects.length === 1) redirect(`/projects/${projects[0].id}/sessions`);
  return <AppShell><header className="page-header"><div><span className="eyebrow">Workspace</span><h1>Projects</h1><p className="lede">Select a stored project to inspect its agent sessions.</p></div></header>
    {projects.length ? <ProjectChooser projects={projects} /> : <EmptyState title="No stored projects">Run <code className="mono">cd backend &amp;&amp; uv run python -m simulator run --scenario passing --base-url http://localhost:8000</code> after starting the backend to create deterministic data.</EmptyState>}
  </AppShell>;
}
