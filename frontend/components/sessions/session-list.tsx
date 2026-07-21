import { ArrowRight } from "lucide-react";
import Link from "next/link";
import type { Session } from "@/lib/api/contracts";
import { formatCosts, formatDuration, formatTimestamp, formatTokens, fullTimestamp } from "@/lib/formatting";
import { Status } from "@/components/ui/status";

function TokenValues({ session }: { session: Session }) {
  const summary = session.summary;
  return <span className="token-stack" aria-label={`Input ${summary.input_tokens}, output ${summary.output_tokens}, cached ${summary.cached_tokens} tokens`}>
    <span>I {formatTokens(summary.input_tokens)}</span><span>O {formatTokens(summary.output_tokens)}</span><span>C {formatTokens(summary.cached_tokens)}</span>
  </span>;
}

function Costs({ session }: { session: Session }) {
  return <span className="cost-stack">{formatCosts(session.summary.costs_by_currency).map((cost) => <span key={cost}>{cost}</span>)}</span>;
}

export function SessionList({ projectId, sessions }: { projectId: string; sessions: Session[] }) {
  return <div className="panel">
    <div className="table-wrap desktop-table"><table><caption className="sr-only">Stored execution sessions</caption><thead><tr>
      <th scope="col">Task</th><th scope="col">Agent</th><th scope="col">Status</th><th scope="col">Events</th><th scope="col">Duration</th><th scope="col">Tokens</th><th scope="col">Cost</th><th scope="col">Started</th><th scope="col"><span className="sr-only">Open</span></th>
    </tr></thead><tbody>{sessions.map((session) => <tr key={session.id}>
      <td><Link className="task-link" href={`/projects/${projectId}/sessions/${session.id}`}>{session.task_name}</Link><span className="secondary mono" title={session.external_session_id}>{session.external_session_id}</span></td>
      <td>{session.summary.agent_name}</td><td><Status value={session.summary.status} /></td><td>{formatTokens(session.summary.event_count)}</td>
      <td title={session.summary.duration_ms === null ? "Unavailable" : `${session.summary.duration_ms} ms`}>{formatDuration(session.summary.duration_ms)}</td>
      <td><TokenValues session={session} /></td><td><Costs session={session} /></td>
      <td><time dateTime={session.summary.started_at ?? undefined} title={fullTimestamp(session.summary.started_at)}>{formatTimestamp(session.summary.started_at)}</time></td>
      <td><Link className="button" href={`/projects/${projectId}/sessions/${session.id}`} aria-label={`Open session ${session.task_name}`}><ArrowRight size={14} aria-hidden="true" /></Link></td>
    </tr>)}</tbody></table></div>
    <div className="mobile-sessions" aria-label="Stored execution sessions">{sessions.map((session) => <Link className="mobile-session" href={`/projects/${projectId}/sessions/${session.id}`} key={session.id}>
      <div className="mobile-title"><span>{session.task_name}</span><Status value={session.summary.status} /></div><span className="secondary mono">{session.external_session_id}</span>
      <div className="mobile-grid"><div><span className="label">Agent</span>{session.summary.agent_name}</div><div><span className="label">Events</span>{session.summary.event_count}</div><div><span className="label">Duration</span>{formatDuration(session.summary.duration_ms)}</div><div><span className="label">Started</span>{formatTimestamp(session.summary.started_at)}</div><div><span className="label">Tokens I / O / C</span>{formatTokens(session.summary.input_tokens)} / {formatTokens(session.summary.output_tokens)} / {formatTokens(session.summary.cached_tokens)}</div><div><span className="label">Cost</span><Costs session={session} /></div></div>
    </Link>)}</div>
  </div>;
}
