import type { Session } from "@/lib/api/contracts";
import { formatCosts, formatDuration, formatTimestamp, formatTokens, fullTimestamp } from "@/lib/formatting";
import { Status } from "@/components/ui/status";

export function SessionSummaryView({ session }: { session: Session }) {
  const values: Array<{ label: string; value: React.ReactNode; title?: string }> = [
    { label: "Status", value: <Status value={session.summary.status} /> },
    { label: "Agent", value: session.summary.agent_name },
    { label: "Started", value: <time dateTime={session.summary.started_at ?? undefined}>{formatTimestamp(session.summary.started_at)}</time>, title: fullTimestamp(session.summary.started_at) },
    { label: "Ended", value: <time dateTime={session.summary.ended_at ?? undefined}>{formatTimestamp(session.summary.ended_at)}</time>, title: fullTimestamp(session.summary.ended_at) },
    { label: "Duration", value: formatDuration(session.summary.duration_ms), title: session.summary.duration_ms === null ? "Unavailable" : `${session.summary.duration_ms} ms` },
    { label: "Events", value: formatTokens(session.summary.event_count) },
    { label: "Input tokens", value: formatTokens(session.summary.input_tokens) },
    { label: "Output tokens", value: formatTokens(session.summary.output_tokens) },
    { label: "Cached tokens", value: formatTokens(session.summary.cached_tokens) },
    { label: "Costs", value: <span className="cost-stack">{formatCosts(session.summary.costs_by_currency).map((value) => <span key={value}>{value}</span>)}</span> },
    { label: "Seed", value: String(session.seed) },
  ];
  return <dl className="summary" aria-label="Backend-derived session summary">{values.map((item) => <div className="summary-item" key={item.label} title={item.title}><dt className="label">{item.label}</dt><dd className="summary-value" style={{ margin: 0 }}>{item.value}</dd></div>)}</dl>;
}
