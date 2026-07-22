# AgentScope Phase 3 Interface Design

## Product interface principles

AgentScope is an evidence inspector for engineering teams. The interface prioritizes canonical execution data, compact scanning, precise labels, and predictable navigation. It does not infer review outcomes, quality, or benchmark results.

## Page hierarchy

1. `/` selects a stored project, or redirects directly when only one exists.
2. `/projects/{projectId}/sessions` lists stored sessions using backend summaries.
3. `/projects/{projectId}/sessions/{sessionId}` presents the authoritative summary and ordered event evidence.

## Application shell

A 52px top bar contains the AgentScope wordmark, current project context, and the single Phase 3 destination, Sessions. The main region is centered and never uses a decorative sidebar or future-feature navigation.

## Layout and spacing

- Maximum content width: 1280px, with 20px desktop and 16px mobile gutters.
- Spacing scale: 4, 8, 12, 16, 24, 32, and 48px.
- Dense tables and timeline rows use 12-16px internal spacing.
- Sections use borders and whitespace instead of nested cards.

## Typography

System sans-serif is used for interface copy. The system monospace stack is reserved for identifiers, event types, sequences, paths, and technical values. Page headings are 24-28px rather than hero-sized.

## Colour, borders, and radius

- Neutral ink and cool-gray surfaces provide hierarchy.
- Blue is the sole interaction accent.
- Green, amber, red, and blue status colours appear only with visible text labels.
- Borders are 1px and shadows are avoided except for the sticky header separation.
- Controls use a 6px radius; bounded panels use 8px.

## Session list anatomy

Desktop uses a semantic table with Task, Agent, Status, Events, Duration, Tokens, Cost, and Started columns. The task cell includes the external session ID. Mobile uses purpose-built linked rows with the same evidence arranged as labelled values; the desktop table is not squeezed.

## Timeline anatomy

Each event is rendered in the exact API response order. Its row exposes sequence, family icon, human label, raw type, status text, timestamp, actor, evidence summary, and trace/span context. A full-width button controls expansion.

## Event expansion

The disclosure button carries `aria-expanded` and identifies a labelled details region. Expanded data uses a recursive, escaped key/value renderer for primitives, arrays, and objects. Long values wrap or scroll. No HTML interpretation or browser-console payload logging is used.

## States

Loading skeletons match the final project, table, summary, and timeline geometry and disable motion under reduced-motion. Empty states explain the exact missing resource and relevant simulator action. Error states expose a safe message plus retry or navigation action. Invalid or absent resources use intentional not-found pages.

## Responsive behaviour

- At 768px and above, session data is a table and timeline metadata uses a multi-column grid.
- Below 768px, sessions become labelled rows, the header wraps, summary values use two columns, and timeline metadata stacks.
- At 375px, identifiers and structured values wrap without horizontal page overflow.

## Accessibility

The implementation uses landmarks, one page-level heading, semantic tables, labelled status text, real links and buttons, visible focus rings, keyboard-native disclosure controls, accessible full timestamps/IDs, logical DOM order, and reduced-motion rules. Colour is never the only status signal.

## Anti-slop rules

No gradients, glass, glow, giant cards, decorative charts, fake metrics, marketing language, oversized headings, theme toggle, excessive pills, or disabled future navigation. Every visible value is either backend evidence or factual interface copy.
