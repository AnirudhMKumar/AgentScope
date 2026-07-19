# Phase Log

This file is append-only for phase history. Correct mistakes with a new entry rather than erasing prior evidence.

## Entry template

### YYYY-MM-DD — Phase N — Short title

- **Status:** started / blocked / complete
- **Objective:**
- **Scope completed:**
- **Modified files:**
- **Commands/checks:**
- **Results:**
- **Limitations/unverified:**
- **Decisions made:**
- **Human approvals required:**
- **Remaining work / next allowed phase:**

---

## 2026-07-18 — Phase 0 — Planning foundation

- **Status:** complete
- **Objective:** establish the planning-only foundation for the new AgentScope repository.
- **Scope completed:** defined the three-module vision; MVP/post-MVP/excluded scope; modular-monolith architecture; domain entities; normalized event schema `1.0`; deterministic contradiction rule; score formula; phase plan; four-member workstreams; and strict future-session instructions.
- **Modified files:** `README.md`, `PROJECT_VISION.md`, `MVP_SCOPE.md`, `SYSTEM_ARCHITECTURE.md`, `DOMAIN_MODEL.md`, `EVENT_SCHEMA.md`, `IMPLEMENTATION_ROADMAP.md`, `TEAM_RESPONSIBILITIES.md`, `AGENTS.md`, `PHASE_LOG.md`.
- **Commands/checks:** inspected repository state and codebase knowledge graph; extracted text from the supplied `Project.pptx`; checked required filenames and headings; searched cross-document terminology, versions, entities, event types, exclusions, and phase ownership; checked local Markdown links.
- **Results:** all ten requested planning files are present; the repository remains planning-only; cross-document audit found the architecture, event version `1.0`, rule `claim-tests-pass-consistency` `1.0.0`, formula `mvp-session-score-v1`, phase boundaries, and MVP exclusions aligned.
- **Limitations/unverified:** no application behavior exists or was tested; member assignment is inferred from presentation order; production hosting, authentication, retention/redaction policy, first real agent/tool, and final research thresholds remain undecided.
- **Decisions made:** observability is the shared foundation; PostgreSQL is the sole MVP store; synchronous REST is the MVP transport; raw events are append-only; Redis/Celery and live streaming are deferred; review confidence `1.0` applies only to structured rule evidence; frontend does not compute authoritative results.
- **Human approvals required:** confirm member-to-workstream mapping; choose production deployment/authentication and data-governance policies before real data; select the first real agent and its one tool; approve benchmark weights and review policy before research claims are finalized.
- **Remaining work / next allowed phase:** Phase 1, backend and platform foundation. It must not begin until the team accepts the planning baseline and resolves any blocking approval item relevant to Phase 1.

---

## 2026-07-18 — Phase 0 — Focused planning correction pass

- **Status:** complete; Phase 1 remains not started
- **Objective:** correct only the approved planning contracts for discovery tooling, phase boundaries, Alert deferral, event ordering, review decisions, and benchmark evidence/terminology.
- **Scope completed:** made codebase-memory-mcp optional; prohibited all AgentScope business tables and logic in Phase 1; moved all MVP observability persistence to Phase 2 while excluding Alert; made HTTP delivery order non-canonical and explicitly allowed unused lower sequences; defined one-time immutable ReviewFinding decisions; renamed the benchmark component to claim consistency; fixed the deterministic benchmark fixture to exactly one required test-completion event.
- **Modified files:** `AGENTS.md`, `MVP_SCOPE.md`, `SYSTEM_ARCHITECTURE.md`, `DOMAIN_MODEL.md`, `EVENT_SCHEMA.md`, `IMPLEMENTATION_ROADMAP.md`, `TEAM_RESPONSIBILITIES.md`, `PHASE_LOG.md`.
- **Commands/checks:** reread all ten root planning documents; searched all Markdown for Alert, sequence, decision, business-table, codebase-memory, test-selection, and integrity terminology; checked phase-scoped sections; verified the required sequence clauses and one-time decision clauses across affected files; searched for obsolete benchmark component wording; enumerated all root items and checked for `.git`, framework manifests, source directories, migrations, Docker files, and application/infrastructure artifacts.
- **Results:** PASS — Phase 1 contains infrastructure foundation only and no business tables/logic; Phase 2 owns Project/Agent/Session/Trace/Span/Event/Artifact persistence and contains no Alert persistence, review logic, or benchmark logic; Phase 4 owns ReviewRun/ReviewFinding and the one-time decision transition; Phase 5 owns Benchmark/BenchmarkRun/Metric/Score and uses claim consistency; event sequence and test-evidence contracts agree across documents; no application or infrastructure files were introduced.
- **Limitations/unverified:** planning contracts only; no application behavior exists or was tested.
- **Decisions made:** Alert is deferred beyond current MVP phases; out-of-order arrival is accepted for unused sequences; ReviewFinding has a single immutable MVP decision; multiple test-suite selection and multi-decision history are post-MVP.
- **Human approvals required:** confirm member-to-workstream mapping; approve production deployment/authentication and data-governance policies before real data; select the first real agent and its one tool; approve benchmark weights and review policy before final research claims.
- **Remaining work / next allowed phase:** Phase 1 is ready to begin after human acceptance of this corrected planning baseline; it remains marked Next, not started.
- **Final audit evidence:** PASS — 21 of 21 targeted checks passed; zero failures.
- **Conflicts found during audit:** one residual Phase 4 phrase still referred to “latest prior failed-test events”; it was corrected to the fixture's single required failed-test event. No unresolved cross-document conflicts remain.
---

## 2026-07-18 — Phase 1 — Backend and platform foundation

- **Status:** complete; Phase 2 remains not started
- **Objective:** establish only the Python/FastAPI/PostgreSQL platform infrastructure required by later phases, with no AgentScope business logic or persistence.
- **Scope completed:** added the Python 3.12 FastAPI application shell; Pydantic settings and environment validation; SQLAlchemy engine, session factory, request-scoped dependency, and transaction convention; PostgreSQL connectivity probe; standard JSON errors; only `GET /health` and `GET /ready`; Alembic configuration with an empty baseline; pytest coverage; Ruff formatting/linting; Docker Compose for backend and PostgreSQL; repository-wide ignore rules; environment template; and local development documentation.
- **Created files:** `.gitignore`, `.env.example`, `docker-compose.yml`, `backend/.dockerignore`, `backend/Dockerfile`, `backend/pyproject.toml`, `backend/uv.lock`, the `backend/app/` platform package, Alembic configuration/baseline, and eleven tests under `backend/tests/`.
- **Modified files:** `README.md`, `IMPLEMENTATION_ROADMAP.md`, `PHASE_LOG.md`.
- **Commands/checks:** `uv sync --extra dev --python <Python-3.12>` resolved the final 36-package environment; `ruff format --check app tests alembic` reported 18 files already formatted; `ruff check app tests alembic` reported all checks passed; `python -m pytest -v` reported 11 passed in 1.02s; explicit Alembic upgrade/current/downgrade/current/upgrade/current completed with final `0001_phase1_baseline (head)`; `docker compose up -d --build --wait` built the Python 3.12 image and left backend/PostgreSQL healthy; HTTP checks returned the expected health/readiness JSON; a real PostgreSQL stop test returned `/health` 200 and `/ready` 503 with `database_unavailable`, then recovered to `/ready` 200; `psql \dt` showed only `alembic_version`; the final phase-boundary audit passed 12 of 12 checks.
- **Results:** PASS — FastAPI starts; PostgreSQL connects; both allowed routes behave correctly; readiness fails during a real database outage; migration upgrade/downgrade succeeds; all tests, formatting, and linting pass; Compose contains and starts only backend plus PostgreSQL; SQLAlchemy metadata has zero business tables; Phase 2 artifacts and logic are absent.
- **Limitations/unverified:** no type checker is configured, so no type-check command was run. Host port 5432 was occupied by an unrelated native PostgreSQL process, so verification used host port 55432 while the Compose service retained internal port 5432. Authentication, authorization, production deployment/security, observability, review, benchmark, simulator, and frontend behavior remain intentionally unimplemented.
- **Decisions made:** disable FastAPI documentation/OpenAPI routes so the application exposes exactly `/health` and `/ready`; use synchronous SQLAlchemy with psycopg for the Phase 1 probe/session convention; keep Alembic metadata and the baseline migration empty; lock development dependencies with `uv.lock`; preserve PostgreSQL data in a named volume.
- **Human approvals required:** confirm member-to-workstream mapping; approve production deployment/authentication and data-governance policies before real data; select the first real agent and its one tool; approve benchmark weights and review policy before final research claims.
- **Remaining work / next allowed phase:** Phase 2 is marked `Next` but has not started. Begin it only after human acceptance of Phase 1 and continue to exclude Alert persistence, review logic, and benchmark logic from Phase 2.

---

## 2026-07-19 — Phase 2 — Observability ingest and deterministic simulator

- **Status:** complete; Phase 3 is next and remains not started
- **Objective:** implement the normalized observability evidence layer and run deterministic passing and failed-test/false-claim sessions through the public HTTP API without any later-phase analysis.
- **Scope completed:** added modular Project, Agent, Session, Trace, Span, Event, and Artifact metadata persistence; strict schema `1.0` contracts for all 22 registered event types; public `/api/v1` CRUD/read, single-event ingest, timeline, artifact, and derived-session-summary APIs; transactional lifecycle projections; idempotent immutable event storage; out-of-order delivery tolerance; centrally bounded request/configuration/event data; and HTTP-only passing plus contradiction simulator fixtures.
- **Created files:** `backend/alembic/versions/0002_phase2_observability.py`; `backend/app/core/request_limits.py`; the `backend/app/observability/` package containing API dependencies/routes, application port/service, contracts, domain constants/enums, SQLAlchemy models, and repository; the `backend/simulator/` package; and PostgreSQL-backed contract, constraint, API, and simulator tests under `backend/tests/observability/`.
- **Modified files:** `README.md`, `IMPLEMENTATION_ROADMAP.md`, `PHASE_LOG.md`, `backend/Dockerfile`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/alembic/env.py`, `backend/app/main.py`, `backend/app/core/errors.py`, `backend/app/db/metadata.py`, `backend/tests/conftest.py`, `backend/tests/test_health.py`, and `backend/tests/test_migrations.py`.
- **Commands/checks:** verified `git status`, branch, and log before edits; refreshed the dependency lock with `uv lock --offline`; ran `uv run ruff format app tests alembic simulator`, `uv run ruff format --check app tests alembic simulator`, and `uv run ruff check app tests alembic simulator`; ran `uv run python -m pytest -v`; ran Alembic upgrade/current/downgrade/current/restored-upgrade/current; ran `docker compose up -d --build --wait` and `docker compose ps`; ran both `python -m simulator run` scenarios against the live backend; exercised live health, readiness, project, agent, session, event timeline, identical retry, out-of-order sequence, and sequence-conflict behavior; queried PostgreSQL `pg_tables`; inspected route, metadata, dependency-boundary, prohibited-entity, and directory scope; checked `.env` ignore/tracking state; ran `git diff --check` and final `git status`.
- **Results:** PASS — Ruff formatting and lint checks passed; the final suite passed all 83 tests in 7.92 seconds against PostgreSQL; Alembic downgraded to `0001_phase1_baseline` and restored `0002_phase2_observability (head)`; Compose rebuilt with backend and PostgreSQL healthy; `/health` and `/ready` returned 200; live project/agent/session creates returned 201 and reads returned 200; sequences 20 then 10 were both accepted and read back as 10 then 20; identical retry returned 200; reused sequence returned 409 `event_sequence_conflict`; both simulator scenarios completed with status `succeeded`, 12 events, and exactly one `test.run.completed`; PostgreSQL contains only `alembic_version`, `projects`, `agents`, `sessions`, `traces`, `spans`, `events`, and `artifacts`.
- **Limitations/unverified:** type checking is not configured; authentication, authorization, production deployment/security, frontend, real-time updates, batch ingestion, artifact blob storage, secrets detection, retention/redaction policy, real agent integrations, Alert detection/persistence, review behavior, contradiction evaluation, benchmark behavior, Redis, Celery, and OpenTelemetry collection remain intentionally absent. The API accepts historical UTC fixture timestamps and has no wall-clock proximity rejection in Phase 2.
- **Decisions made:** use single-event all-or-nothing ingestion; use 192 KiB request, 128 KiB payload, 16 KiB attributes, 64 KiB configuration, and 100-item page limits; retain strict repository-relative file paths and safe summaries; derive absent usage as zero contribution only in session totals; store actor, causality, timeline, and usage query fields relationally while preserving bounded structured envelope fields in JSONB; keep the simulator API-only and deterministic within each fresh session.
- **Human approvals required:** none to begin Phase 3. Existing future decisions remain: confirm production deployment/authentication and data-governance policies before real data; select the first real agent and its one tool before Phase 7; approve benchmark weights and review policy before final research claims.
- **Remaining work / next allowed phase:** Phase 3 frontend session and timeline only. Phase 4 review and Phase 5 benchmark work must not begin early.
- **Scope-boundary audit:** PASS — no Alert, ReviewRun, ReviewFinding, Benchmark, BenchmarkRun, Metric, or Score table/implementation; no contradiction detector, review rule, benchmark formula, frontend directory, WebSocket/SSE, Redis, Celery, authentication, authorization, multi-agent, real-agent, collector, or artifact-blob implementation; OpenAPI/Swagger/Redoc remain disabled.
- **Final pre-commit audit correction:** the live passing simulator initially observed 11 events because request-scoped yield cleanup committed the final event after the HTTP response. The observability database dependency now uses function scope so commit completes before the response; a regression test guards the convention. A rebuilt live backend then returned 12 events and `succeeded` immediately for both scenarios, with exactly one `test.run.completed` and no finding or score.
- **Git actions:** no commit, push, branch switch, or pull request was performed; `.env` remained ignored and untracked.
