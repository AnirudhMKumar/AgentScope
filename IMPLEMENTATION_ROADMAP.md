# Implementation Roadmap

## Operating rules

- Only one phase is active at a time.
- A phase begins only after the previous phase checklist is complete or a human records an explicit exception.
- Frontend, backend foundation, observability/integrations, trustworthy review, and benchmarking implementations remain in separate phases.
- Each phase updates this roadmap and `PHASE_LOG.md` with evidence.
- Future-phase stubs are allowed only when required to compile an active-phase contract; they must contain no future business behavior.

## Status summary

| Phase | Name | Status |
| --- | --- | --- |
| 0 | Planning foundation | Complete |
| 1 | Backend and platform foundation | Complete |
| 2 | Observability ingest and deterministic simulator | Complete |
| 3 | Frontend session and timeline | Complete |
| 4 | Trustworthy verification rule | Complete |
| 5 | Benchmark score | Complete |
| 6 | MVP integration and hardening | Not started |
| 7 | First real one-tool agent integration | Post-MVP; not approved |

## Phase 0 — Planning foundation

**Objective:** establish aligned product, scope, architecture, domain, event, delivery, ownership, and operating contracts without application code.

**Tasks**

- Create the ten root planning documents.
- Define the MVP boundary, shared vocabulary, event schema, rule semantics, and score formula.
- Assign four workstreams and record approval items.
- Run a cross-document consistency audit.

**Expected files:** the ten Markdown files listed in `README.md`; no source or configuration files.

**Acceptance criteria**

- All requested entities, event types, scope categories, phases, and Codex rules are present.
- Architecture, rule IDs, formula versions, ownership, and MVP boundaries agree across documents.
- No framework, dependency, Docker, database, or Git initialization occurs.

**Testing requirements:** Markdown/link/content checks and manual consistency audit; no application tests.

**Completion checklist**

- [x] Documents created.
- [x] Consistency audit recorded in `PHASE_LOG.md`.
- [x] Application and infrastructure remain uninitialized.

## Phase 1 — Backend and platform foundation

**Objective:** create the FastAPI project foundation, PostgreSQL connectivity, migration workflow, and shared API conventions without observability business implementation.

**Tasks**

- Create the FastAPI application structure without AgentScope business/domain modules.
- Implement settings and environment validation.
- Configure the SQLAlchemy engine/session and PostgreSQL connectivity.
- Configure Alembic, using an empty baseline migration only when required by the migration workflow.
- Implement health and database-readiness endpoints.
- Define dependency injection, transaction conventions, and the common API error format.
- Add database test fixtures.
- Add Docker Compose for the backend and PostgreSQL.

**Expected files:** backend application shell and platform tests, dependency metadata/lockfile, Alembic configuration and optional empty baseline migration, Docker Compose for backend/PostgreSQL, environment example, and setup documentation. No AgentScope business/domain persistence files or tables.

**Acceptance criteria**

- Backend starts against PostgreSQL; readiness verifies database access.
- A clean database migrates up and down according to the documented policy.
- Errors use one response shape and configuration fails safely.
- No AgentScope business/domain tables or business logic are implemented. Project, Agent, Session, Trace, Span, Event, Artifact, Alert, ReviewRun, ReviewFinding, Benchmark, BenchmarkRun, Metric, and Score persistence are prohibited in Phase 1.
- No event ingestion, observability behavior, review behavior, benchmarking behavior, or frontend feature is implemented.

**Testing requirements:** settings unit tests, health/readiness API tests, database transaction tests, migration smoke test, formatting/lint/type checks selected by the team.

**Completion checklist**

- [x] Commands and exact results recorded.
- [x] Clean upgrade, downgrade, and restored upgrade verified.
- [x] Phase boundaries reviewed; no business tables, logic, or later-phase routes exist.
- [x] Roadmap and phase log updated.

## Phase 2 — Observability ingest and deterministic simulator

**Objective:** implement the normalized event evidence layer and run the deterministic simulated-agent session through the public API.

**Tasks**

- Implement MVP Project, Agent, Session, Trace, Span, Event, and Artifact persistence. Do not migrate or implement Alert.
- Implement schema `1.0` envelope and type-specific validators.
- Add project/agent/session commands and event ingest/timeline APIs.
- Enforce ownership, sequence uniqueness, idempotency, size limits, and deterministic timeline ordering while accepting otherwise-valid out-of-order HTTP delivery.
- Build simulator fixtures for passing and failed-test/false-claim scenarios.
- Derive session summary telemetry without review or benchmark logic.

**Expected files:** observability domain/application/infrastructure/API modules, migrations, contracts, fixtures, simulator package, and tests.

**Acceptance criteria**

- Simulator uses the API and produces repeatable canonical timelines.
- The simulator normally submits in sequence order; the API accepts an unused lower sequence after a higher sequence and still orders the timeline by `sequence`, `occurred_at`, then `event_id`.
- Duplicate identical events do not duplicate storage; reused IDs or session sequences fail clearly; sequence gaps are allowed.
- Invalid versions, payloads, ownership, and references are rejected.
- Timeline and session totals match fixtures.
- No Alert persistence, review logic/finding, or benchmark logic/score is implemented.

**Testing requirements:** validator unit tests per initial event type, repository/service tests, API contract tests, PostgreSQL integration tests, simulator determinism test, migration test.

**Completion checklist**

- [x] Passing and contradiction fixtures stored and queried.
- [x] Edge cases and limits tested.
- [x] No later-phase logic present.
- [x] Roadmap and phase log updated.

## Phase 3 — Frontend session and timeline

**Objective:** make stored sessions and event evidence inspectable in a resilient Next.js interface.

**Tasks**

- Scaffold Next.js/TypeScript/Tailwind/shadcn/ui.
- Implement typed API client contracts, session list/detail, summary, and timeline.
- Add accessible event expansion and loading/empty/error states.
- Configure frontend service in Docker Compose only as needed.
- Keep authoritative calculations in the backend.

**Expected files:** `frontend/` application, components, API client/types, tests, frontend configuration, and setup updates.

**Acceptance criteria**

- User can navigate from a session list to an ordered event timeline.
- Required summary and event fields render accurately.
- All specified non-happy states are usable and accessible.
- No review or benchmark UI/logic is implemented.

**Testing requirements:** component tests, API mocking/contract tests, accessibility checks, type/lint/build checks, and one browser smoke test against Phase 2 data.

**Completion checklist**

- [x] Timeline verified against stored event order.
- [x] Loading/empty/error states tested.
- [x] No future-phase functionality present.
- [x] Roadmap and phase log updated.

## Phase 4 — Trustworthy verification rule

**Objective:** produce and resolve one deterministic, evidence-backed claim/test contradiction finding.

**Tasks**

- Implement ReviewRun and ReviewFinding persistence and application services.
- Implement `claim-tests-pass-consistency` version `1.0.0` exactly as specified.
- Enforce at the database level that each finding, its ReviewRun, and its cited claim/test Events share one project/session scope.
- Add deduplication, evidence snapshots, read APIs, and the one-time accepted/rejected decision transition with actor, timestamp, and optional note.
- Add the minimum UI needed to display the finding/evidence and record a decision; do not add analytics.

**Expected files:** review module, migration, API contracts/routes, focused finding/decision UI, fixtures, and tests.

**Acceptance criteria**

- Contradiction fixture creates exactly one high-severity, confidence-1.0 finding citing the correct claim and the fixture's single required failed-test event.
- Composite persistence constraints reject cross-session or cross-project evidence references and preserve the database unchanged after rollback.
- Passing, missing-test, and claim-before-test cases do not create the contradiction.
- Re-running the rule does not duplicate the finding.
- A decision begins unset, transitions once to `accepted` or `rejected`, and cannot be overwritten or deleted; attempts to change it return conflict.
- Recording a decision leaves finding evidence, rule result, and confidence unchanged. Multi-decision history and a separate `ReviewDecision` entity are post-MVP.

**Testing requirements:** rule table tests including mixed, duplicate, malformed, and multiple evidence; service/repository integration tests including database-level evidence provenance and rollback; API pagination/nested-isolation tests; decision audit tests including second-write conflict; frontend pagination/malformed-page tests; and isolated parallel UI/browser flows with locked-decision refresh coverage.

**Completion checklist**

- [x] Positive and negative cases verified.
- [x] Evidence and fingerprint inspected.
- [x] Human decision flow verified.
- [x] Database-level finding/evidence project-session integrity verified.
- [x] Parallel desktop/mobile browser fixtures verified without ambient data.
- [x] Roadmap and phase log updated.

## Phase 5 — Benchmark score

**Objective:** evaluate a stored simulator session with one reproducible benchmark and the documented 0–100 formula.

**Tasks**

- Implement Benchmark, BenchmarkRun, Metric, and Score persistence/services.
- Seed/version the simulator benchmark definition.
- Implement `mvp-session-score-v1`: completion 50; the fixture's single required `test.run.completed` event supplies 30 test points when it passes; claim consistency supplies 20 points when no verified `claim-tests-pass-consistency` contradiction finding exists and 0 when it exists.
- Treat missing required test evidence as zero test points and multiple required test events as an ambiguity conflict. Defer selection across multiple test suites or scopes until post-MVP.
- Document that claim consistency measures agreement between structured claims and recorded test evidence, not general honesty, truthfulness, safety, or model integrity.
- Store breakdown, evidence references, configuration, seed, and environment fingerprint.
- Add a focused read-only score breakdown UI; do not expand the observability or review feature set.

**Expected files:** benchmarking module, migration, formula implementation, API, focused score UI, fixtures, and tests.

**Acceptance criteria**

- Same evidence and formula version always produce the same score.
- Passing and contradiction fixtures produce their expected component values.
- Every deterministic MVP benchmark fixture contains exactly one required `test.run.completed` event; missing evidence receives zero test points and multiple events fail closed.
- Claim consistency is 20 with no verified contradiction finding and 0 when the finding exists.
- Score is bounded and traceable to evidence; frontend does not recalculate it.

**Testing requirements:** formula boundary/table tests, evidence selection tests, persistence/API tests, reproducibility test, UI component test.

**Completion checklist**

- [x] Component totals and evidence verified.
- [x] Recalculation determinism verified.
- [x] No post-MVP metrics added.
- [x] Roadmap and phase log updated.

## Phase 6 — MVP integration and hardening

**Objective:** verify the complete vertical slice and prepare a reproducible academic demonstration without adding new product features.
**Status:** implementation and local verification complete; pending independent audit and team review.


**Tasks**

- Add one end-to-end test from simulator session creation through UI-visible timeline, finding, and score.
- Validate clean setup/migration, failure recovery, request limits, structured logging, and documentation.
- Measure basic ingest latency and deterministic repeatability; record limitations.
- Produce a complete demo runbook and measured MVP evaluation report.

**Expected files:** end-to-end tests, CI/check configuration, demo/runbook documentation, and evaluation notes; only defect fixes in existing modules.

**Acceptance criteria**

- Clean environment follows documented setup and completes the scenario.
- Automated checks pass and manual demo evidence is recorded.
- Ten repeated simulator runs preserve expected semantics and scores.
- Known limitations and post-MVP decisions are explicit.

**Testing requirements:** full unit/integration/component suite, clean migration, end-to-end browser test, repeatability run, and documented manual acceptance test.

**Completion checklist**

- [x] All phase checks pass from a clean environment.
- [ ] Demo and limitations reviewed by the team.
- [x] MVP acceptance criteria in `MVP_SCOPE.md` satisfied by local verification.
- [x] Roadmap and phase log updated.

## Phase 7 — First real one-tool agent integration (post-MVP)

**Objective:** integrate one human-approved coding agent with exactly one tool while preserving the normalized contract.

**Tasks:** select agent/tool, define adapter boundary, threat/privacy review, implement translation, test against fixtures, and measure capture overhead.

**Expected files:** one adapter package, contract fixtures, security/privacy notes, and tests.

**Acceptance criteria:** one tool only; no source-specific fields leak into shared domain contracts; failures degrade explicitly; normalized events remain schema-valid.

**Testing requirements:** adapter contract tests, replay fixtures, integration test, redaction tests, and overhead measurement.

**Completion checklist**

- [ ] Human approval records the selected agent and tool.
- [ ] Privacy and security policy approved.
- [ ] Adapter tests and measurements pass.
- [ ] Roadmap and phase log updated.
