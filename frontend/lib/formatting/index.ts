import type { Event, StructuredValue } from "@/lib/api/contracts";

const integer = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
const dateTime = new Intl.DateTimeFormat("en-GB", {
  timeZone: "UTC",
  year: "numeric",
  month: "short",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hour12: false,
});

export function formatTimestamp(value: string | null): string {
  return value ? `${dateTime.format(new Date(value))} UTC` : "—";
}

export function fullTimestamp(value: string | null): string {
  return value ? new Date(value).toISOString() : "Unavailable";
}

export function formatDuration(value: number | null): string {
  if (value === null) return "—";
  if (value < 1000) return `${value} ms`;
  if (value < 60_000) return `${(value / 1000).toFixed(2)} s`;
  return `${Math.floor(value / 60_000)}m ${((value % 60_000) / 1000).toFixed(0)}s`;
}

export function formatTokens(value: number): string {
  return integer.format(value);
}

export function formatCosts(costs: Record<string, string>): string[] {
  const entries = Object.entries(costs);
  return entries.length ? entries.sort(([a], [b]) => a.localeCompare(b)).map(([currency, cost]) => `${currency} ${cost}`) : ["—"];
}

export function truncateIdentifier(value: string, size = 8): string {
  return value.length <= size * 2 + 1 ? value : `${value.slice(0, size)}…${value.slice(-size)}`;
}

export function eventLabel(type: string): string {
  return type.split(".").map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(" ");
}

function primitive(payload: Record<string, StructuredValue>, keys: string[]): string | undefined {
  for (const key of keys) {
    const value = payload[key];
    if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") return `${key.replaceAll("_", " ")}: ${String(value)}`;
  }
}

export function eventSummary(event: Event): string {
  const byFamily: Record<string, string[]> = {
    session: ["outcome_summary", "failure_category", "task_name"],
    trace: ["name", "duration_ms"],
    span: ["result_summary", "error_summary", "name"],
    message: ["content_summary", "sender_role"],
    agent: ["claim_summary", "claim_type"],
    tool: ["result_summary", "error_summary", "tool_name"],
    command: ["stdout_summary", "executable", "exit_code"],
    file: ["path", "byte_count"],
    test: ["command", "failed_count", "passed_count"],
    error: ["safe_message", "category"],
    artifact: ["name", "kind"],
  };
  return primitive(event.payload, byFamily[event.event_type.split(".")[0]] ?? []) ?? "Stored event evidence";
}
