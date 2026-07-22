import Link from "next/link";

export function AppShell({ children, project }: { children: React.ReactNode; project?: { id: string; name: string } }) {
  return <div className="shell">
    <header className="topbar"><div className="topbar-inner">
      <Link className="brand" href="/" aria-label="AgentScope projects">AgentScope</Link>
      {project ? <span className="project-context" title={project.name}>{project.name}</span> : null}
      {project ? <Link className="nav-link" href={`/projects/${project.id}/sessions`} aria-current="page">Sessions</Link> : null}
    </div></header>
    <main className="content">{children}</main>
  </div>;
}
