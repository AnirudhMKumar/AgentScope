# System Architecture

## Architecture style

AgentScope is a modular monolith: one frontend application, one backend deployable, one PostgreSQL database, and clearly separated internal modules. Module boundaries are enforced in code and tests even though deployment remains simple.

## Logical components

```text
Deterministic simulator / future agent adapter
                    |
                    | normalized event REST API
                    v
+------------------------------------------------------+
| FastAPI modular monolith                             |
|                                                      |
| Platform/API | Observability | Review | Benchmarking |
|              | ingest/query  | rules  | scoring      |
|                     | shared domain contracts        |
+---------------------+--------------------------------+
                      |
                      v
                 PostgreSQL
                      ^
                      |
                 REST read API
                      |
               Next.js frontend
```

Redis and Celery are not in the MVP runtime. They may be introduced behind application service interfaces for long-running static analysis, retries, or benchmark batches only after measurements show that synchronous work is inadequate.

## Module boundaries

### Platform foundation

Owns configuration, database/session management, API composition, migrations, health checks, shared identifiers, error conventions, and cross-cutting test utilities. It must not contain observability, review, or benchmark business rules.

Phase 1 establishes only framework and database connectivity infrastructure. It creates no AgentScope business/domain tables; all MVP observability persistence begins in Phase 2.

### Observability

Owns projects, agents, sessions, traces, spans, normalized event ingest, artifacts, timeline queries, and derived session aggregates. Alert remains a deferred observability concept and is not persisted in the current MVP phases unless a later approved detector requires it. Adapters depend on the event contract, not storage internals.

### Trustworthy review

Owns review runs, findings, evidence references, confidence semantics, rule versions, and human decisions. It reads observability evidence through an application interface and never rewrites source events.

### Benchmarking

Owns benchmark definitions, benchmark runs, metric definitions/values, score formulas, score versions, and reproducibility metadata. It consumes immutable session evidence and published review results.

### Frontend

Owns routes, UI components, client-side API access, presentation formatting, and user interaction. It does not reproduce backend business rules or calculate authoritative scores.

## Dependency rules

- API routes call application services; routes do not query ORM models directly.
- Business modules may use shared platform primitives but not another module's database tables directly.
- Review and benchmarking consume observability through explicit interfaces/read models.
- The frontend consumes versioned API responses only.
- Source adapters emit normalized events; they do not know PostgreSQL or ORM details.
- Raw events are append-only. Corrections are represented by new events or audited decisions.

## MVP data flow

1. The simulator creates or selects a project, agent, and session through the API.
2. It submits schema `1.0` events with stable IDs and positive sequence values assigned monotonically within the source session. The deterministic simulator normally submits them in sequence order.
3. FastAPI authenticates only when authentication is introduced, then validates the envelope and type-specific payload.
4. The observability service checks session ownership, schema version, idempotency, and sequence uniqueness. HTTP arrival order is not canonical: an unused lower sequence may arrive after a higher sequence and still be accepted when all other validation succeeds.
5. PostgreSQL stores the event envelope and JSONB payload in one transaction.
6. Timeline queries order by `sequence`, then `occurred_at`, then `event_id` as a deterministic tie-breaker. Sequences need not be contiguous; reusing a sequence within a session is a conflict.
7. At session completion, the review rule evaluates stored claim/test evidence and writes a review run/finding if needed.
8. The benchmark service calculates `mvp-session-score-v1` and stores its component breakdown and evidence references.
9. Next.js fetches session, timeline, finding, and score read models through REST endpoints.

## API surface for the first slice

Exact paths may be refined before Phase 1, but the capability contract is:

- create/list/read project;
- register/list/read agent;
- create/list/read session;
- ingest one event and optionally a bounded batch using the same validation path;
- list ordered session events;
- trigger/read the MVP review run and record the finding's one-time human decision;
- trigger/read the MVP benchmark run and score;
- health and readiness endpoints.

API changes require an explicit roadmap and schema update; they must not be made silently.

## Storage strategy

- PostgreSQL is the single system of record.
- Relational columns store identity, ownership, status, ordering, timestamps, type, and commonly queried aggregates.
- JSONB stores type-specific event payload and bounded attributes.
- Foreign keys enforce project/session/agent ownership.
- ReviewFinding ownership and claim/test evidence references use composite project/session foreign keys, preventing evidence from an unrelated review subject from being persisted.
- Unique constraints cover `event_id`, session sequence, and rule/formula deduplication keys.
- Artifacts store metadata and content references in the database; large object storage is post-MVP.
- All timestamps are UTC; display localization is a frontend concern.

## Reliability and security baseline

- Reject unknown schema versions and invalid type-specific payloads.
- Cap request and batch sizes before implementation is accepted.
- Do not store secrets, environment dumps, or unrestricted file content by default.
- Use structured logs with request/session correlation but avoid duplicating captured sensitive payloads.
- Make ingestion retry-safe through client-supplied event IDs.
- Preserve evidence snapshots and human decisions as auditable records.
- Use least-privilege database credentials and parameterized ORM queries.

Authentication, authorization, retention, and production sandboxing require human-approved policies before real repository data is collected.

## Deployment and evolution

Local development will use Docker Compose for frontend, backend, and PostgreSQL after the relevant implementation phases. Production hosting is undecided. Redis/Celery, live streaming, object storage, and service extraction are evolutionary options, not assumed requirements.

## Architecture decisions requiring change control

Changes to module boundaries, event envelope fields, identity strategy, score formula, confidence meaning, data retention, or infrastructure require a documented decision, updated planning files, migrations when applicable, and tests.
