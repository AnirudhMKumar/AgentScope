# MVP Scope

## MVP goal

Prove that a single normalized session can drive observability, one trustworthy verification finding, and one explainable benchmark score.

## MVP features

### Deterministic simulator

- One simulated coding-agent scenario with a fixed seed and repeatable event order. Each benchmark fixture contains exactly one required `test.run.completed` event.
- The scenario emits a session start, messages, a command/test sequence, an agent claim, and a session completion.
- At least one fixture deliberately records a failed test followed by a `tests_passed` claim.
- The simulator uses the public ingest contract, not direct database writes.

### Backend and persistence

- FastAPI endpoints to create/read projects, register/read simulated agents, create/read sessions, ingest events, and list a session timeline.
- Pydantic validation against event schema version `1.0`.
- SQLAlchemy models and Alembic migrations for the MVP subset of the domain.
- PostgreSQL persistence with idempotency on `event_id` and stable timeline ordering.
- Clear validation and conflict errors; no silent event repair.

### Observability UI

- A Next.js session list/detail flow.
- Session summary containing status, agent, start/end time, latency, event count, token totals, and recorded cost when present.
- An ordered event timeline with type, timestamp, status, actor, and expandable payload/evidence identifiers.
- Loading, empty, invalid-session, and API-error states.

### Evidence-backed verification

- One deterministic rule: when an `agent.claim` with `claim_type = tests_passed` conflicts with a failed `test.run.completed` event in the same session, create one `ReviewRun` and one deduplicated `ReviewFinding`.
- The finding records the rule version, message, severity, confidence, claim event ID, test event ID, and evidence snapshot.
- Confidence is `1.0` only because both structured contradictory events are present; this is rule confidence, not an LLM probability.
- A finding decision begins unset and may transition exactly once to `accepted` or `rejected`, recording actor, timestamp, and an optional note.
- A recorded decision cannot be overwritten or deleted; attempts to change it return a conflict. The finding evidence, rule result, and confidence remain unchanged.
- Multi-decision history and a separate append-only `ReviewDecision` entity are post-MVP.

### Benchmarking

- One benchmark definition for the simulator scenario and one `BenchmarkRun` per evaluated session.
- One 0–100 score with an explainable breakdown:
  - 50 points if the session completes successfully;
  - 30 points if the fixture's single required `test.run.completed` event passes;
  - 20 claim consistency points when no verified `claim-tests-pass-consistency` contradiction finding exists for the evaluated session, otherwise 0 points.
- Missing required test evidence earns zero for the test component. Selection across multiple test suites or scopes is post-MVP.
- Claim consistency measures only consistency between structured claims and recorded test evidence. It does not measure general honesty, truthfulness, safety, or model integrity.
- The stored score records formula version `mvp-session-score-v1` and source evidence IDs.

### Verification and documentation

- Unit, integration, API-contract, migration, and frontend component tests appropriate to each phase.
- One end-to-end test for the complete simulator-to-score path.
- Docker Compose for local application services only when implementation begins.
- Setup, demo, limitations, and verification instructions kept current.

## Post-MVP features

- First real coding-agent adapter with exactly one supported tool.
- Git diff capture and repository-aware context building.
- Static-analysis and test-runner adapters.
- Multiple review rules, LLM-assisted candidate findings, confidence calibration, and policy-based routing.
- Additional benchmark tasks, metrics, configuration comparisons, seeds, repetitions, and exports.
- Multi-agent sessions, topology and coordination metrics.
- Live updates through WebSocket or Server-Sent Events.
- Redis/Celery for measured long-running or retryable workloads.
- Artifact blob storage, retention policies, configurable redaction, and secrets detection.
- Authentication, role-based access, multi-project isolation, and deployment hardening.
- Trace graphs, diff viewers, analytics dashboards, replay, and experiment reports.

## Explicitly excluded features

The following are not part of the MVP and must not be implemented early:

- multiple real agent/framework integrations;
- more than one tool in the first real integration;
- autonomous pull-request comments, merges, or code fixes;
- model training, fine-tuning, or self-improving production behavior;
- LLM-as-judge scoring in the MVP;
- distributed microservices, Kafka, Kubernetes, ClickHouse, TimescaleDB, or a separate vector database;
- Redis/Celery without a demonstrated synchronous bottleneck;
- real-time collaboration, public leaderboard, billing, or enterprise tenancy;
- production-grade sandboxing of untrusted code;
- full OpenTelemetry collector compatibility in the MVP;
- mobile applications or browser extensions.

## MVP exit criteria

The MVP is complete only when the deterministic fixture is ingested through the API, shown in the UI, produces the expected evidence-backed finding and score, survives a clean database migration, and passes all checks specified in the roadmap. A screenshot or plausible code path is not sufficient evidence.
