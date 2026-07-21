"use client";

import {
  AlertCircle, Box, ChevronDown, ChevronRight, CircleDot, FileCode2, MessageSquare,
  Network, PlaySquare, TerminalSquare, TestTube2, Wrench,
} from "lucide-react";
import { useId, useState } from "react";
import type { Event, StructuredValue } from "@/lib/api/contracts";
import { eventLabel, eventSummary, formatTimestamp, fullTimestamp, truncateIdentifier } from "@/lib/formatting";
import { Status } from "@/components/ui/status";
import { StructuredData } from "./structured-data";

const icons = {
  session: PlaySquare, trace: Network, span: Network, message: MessageSquare, agent: MessageSquare,
  tool: Wrench, command: TerminalSquare, file: FileCode2, test: TestTube2, error: AlertCircle, artifact: Box,
};

function eventDetails(event: Event): Record<string, StructuredValue> {
  return {
    schema_version: event.schema_version, event_id: event.event_id, project_id: event.project_id,
    session_id: event.session_id, trace_id: event.trace_id, span_id: event.span_id,
    parent_span_id: event.parent_span_id, sequence: event.sequence, occurred_at: event.occurred_at,
    received_at: event.received_at, event_type: event.event_type, source: event.source,
    actor: event.actor, status: event.status, correlation: event.correlation, usage: event.usage,
    attributes: event.attributes, payload: event.payload,
  };
}

function TimelineEvent({ event }: { event: Event }) {
  const [expanded, setExpanded] = useState(false);
  const generatedId = useId();
  const detailsId = `event-details-${generatedId.replaceAll(":", "")}`;
  const family = event.event_type.split(".")[0] as keyof typeof icons;
  const Icon = icons[family] ?? CircleDot;
  const trace = event.span_id ? `Span ${truncateIdentifier(event.span_id, 5)}` : event.trace_id ? `Trace ${truncateIdentifier(event.trace_id, 5)}` : null;
  return <li className="event" data-testid="timeline-event" data-sequence={event.sequence}>
    <button className="event-toggle" type="button" aria-expanded={expanded} aria-controls={detailsId} onClick={() => setExpanded((value) => !value)}>
      <span className="sequence mono">#{event.sequence}</span><Icon className="event-icon" size={18} aria-hidden="true" />
      <span className="event-name"><strong>{eventLabel(event.event_type)}</strong><span className="event-summary mono">{event.event_type}</span></span>
      <Status value={event.status} />
      <span className="event-time"><time dateTime={event.occurred_at} title={fullTimestamp(event.occurred_at)}>{formatTimestamp(event.occurred_at)}</time><span className="event-actor">{event.actor.role}{trace ? ` · ${trace}` : ""}</span><span className="event-actor">{eventSummary(event)}</span></span>
      {expanded ? <ChevronDown size={17} aria-hidden="true" /> : <ChevronRight size={17} aria-hidden="true" />}
    </button>
    {expanded ? <section className="event-details" id={detailsId} aria-label={`Technical details for event ${event.sequence}`}><h3 className="details-heading">Stored event fields</h3><StructuredData value={eventDetails(event)} /></section> : null}
  </li>;
}

export function EventTimeline({ events }: { events: Event[] }) {
  return <ol className="timeline" aria-label="Ordered event timeline">{events.map((event) => <TimelineEvent event={event} key={event.event_id} />)}</ol>;
}
