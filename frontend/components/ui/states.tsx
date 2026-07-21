import Link from "next/link";

export function EmptyState({ title, children, action }: { title: string; children: React.ReactNode; action?: { href: string; label: string } }) {
  return <section className="empty"><h2>{title}</h2><p>{children}</p>{action ? <Link className="button" href={action.href}>{action.label}</Link> : null}</section>;
}

export function ErrorState({ title = "Unable to load data", message, retry = true }: { title?: string; message: string; retry?: boolean }) {
  return <section className="error-box" role="alert"><h1>{title}</h1><p>{message}</p>{retry ? <button className="button" type="button" onClick={() => location.reload()}>Retry</button> : <Link className="button" href="/">Back to projects</Link>}</section>;
}

export function PageSkeleton({ rows = 5 }: { rows?: number }) {
  return <div aria-busy="true" aria-label="Loading content"><div className="skeleton" style={{ width: 180, height: 26, marginBottom: 24 }} />
    <div className="panel" style={{ padding: 16 }}>{Array.from({ length: rows }, (_, i) => <div key={i} className="skeleton" style={{ height: 42, marginBottom: i === rows - 1 ? 0 : 12 }} />)}</div>
  </div>;
}
