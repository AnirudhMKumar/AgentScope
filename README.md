# AgentScope

AgentScope is a final-year engineering project for observing, verifying, and evaluating AI coding agents in one platform. Its three modules share one normalized session record so runtime evidence can support later trustworthy review findings and reproducible benchmark scores.

## Modules

1. **Agent Observability Platform (foundation):** captures sessions, traces, messages, tool calls, file operations, commands, test results, errors, latency, token usage, cost, and artifact metadata.
2. **Trustworthy AI Code Review:** will combine Git diffs, repository context, static analysis, tests, and trace evidence to produce findings with evidence, confidence, and human decisions.
3. **Multi-Agent Evaluation Benchmark:** will compare agent configurations across task success, code quality, reliability, coordination, efficiency, and reproducibility.

## Current status

Phase 6 implementation and local verification are complete, pending independent audit and team review. A clean isolated environment verifies the full simulator-to-timeline-to-review-to-decision-to-score flow, ten deterministic repeatability sessions, service recovery, request boundaries, safe structured logs, and desktop/mobile UI behavior.

No Alert persistence, ranking, leaderboard, comparative evaluation, WebSockets, Redis, Celery, authentication, authorization, production deployment, or real agent integration exists. Remote GitHub Actions execution remains to be confirmed after a pull request is opened.

## Architecture

AgentScope remains a modular monolith. The observability and frontend read path follows this dependency direction:

```text
Next.js Server Components -> validated REST client
FastAPI contracts and routes
        -> application service
        -> repository port / SQLAlchemy repository
        -> PostgreSQL
```

Routes never query ORM models directly. The deterministic simulator depends only on the public HTTP API and `httpx`; it does not import ORM models, repositories, or database sessions.

## Local setup

Prerequisites: Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22+, pnpm 10.11, Docker Desktop, and Docker Compose.

1. Copy `.env.example` to `.env` and replace every `change-me` placeholder. Never commit `.env`.
2. If host port 5432 is occupied, choose another free `POSTGRES_PORT` and make the host-side `DATABASE_URL` agree. PostgreSQL still uses port 5432 inside Compose.
3. Start PostgreSQL, the backend, and the frontend:

   ```powershell
   docker compose up -d --build --wait
   docker compose ps
   ```

4. Open `http://localhost:3000` and verify platform health:

   ```powershell
   Invoke-RestMethod http://localhost:8000/health
   Invoke-RestMethod http://localhost:8000/ready
   Invoke-WebRequest http://localhost:3000
   ```

5. Stop the stack when finished. The named volume is preserved unless explicitly removed:

   ```powershell
   docker compose down
   ```

FastAPI OpenAPI, Swagger, and Redoc remain disabled.

## Phase 6 verification artifacts

Run a clean isolated verification with generated verifier ownership and a sanitized, reproducible latency artifact:

```powershell
Set-Location backend
uv run python -m mvp_verify clean --evidence-output ../docs/evidence/phase6-mvp-evaluation.json
```

Each default run generates a unique `agentscope-phase6-verify-...` Compose project; `--project-name` is optional and is accepted only for that safe prefix. Independent project names, network/volume labels, runtime credentials, and selected ports keep concurrent verifier runs isolated. Diagnostics are written only after failures, to a temporary directory unless `--diagnostics-dir` is supplied; they are redacted, capped at 64 KiB, and never become a repository-root log. A primary verification error remains primary if diagnostics or cleanup also fail.

## Public API

Platform routes:

```text
GET /health
GET /ready
```

Phase 2 routes:

```text
POST /api/v1/projects
GET  /api/v1/projects
GET  /api/v1/projects/{project_id}

POST /api/v1/projects/{project_id}/agents
GET  /api/v1/projects/{project_id}/agents
GET  /api/v1/projects/{project_id}/agents/{agent_id}

POST /api/v1/projects/{project_id}/sessions
GET  /api/v1/projects/{project_id}/sessions
GET  /api/v1/projects/{project_id}/sessions/{session_id}

POST /api/v1/projects/{project_id}/sessions/{session_id}/events
GET  /api/v1/projects/{project_id}/sessions/{session_id}/events

GET  /api/v1/projects/{project_id}/sessions/{session_id}/artifacts
GET  /api/v1/projects/{project_id}/sessions/{session_id}/artifacts/{artifact_id}

POST /api/v1/projects/{project_id}/sessions/{session_id}/reviews
GET  /api/v1/projects/{project_id}/sessions/{session_id}/reviews
GET  /api/v1/projects/{project_id}/sessions/{session_id}/reviews/{run_id}
GET  /api/v1/projects/{project_id}/sessions/{session_id}/reviews/{run_id}/findings
GET  /api/v1/projects/{project_id}/sessions/{session_id}/reviews/{run_id}/findings/{finding_id}
POST /api/v1/projects/{project_id}/sessions/{session_id}/reviews/{run_id}/findings/{finding_id}/decision

POST /api/v1/projects/{project_id}/sessions/{session_id}/benchmark-runs
GET  /api/v1/projects/{project_id}/sessions/{session_id}/benchmark-runs
GET  /api/v1/projects/{project_id}/sessions/{session_id}/benchmark-runs/{run_id}
```

List routes accept bounded `limit` and `offset` query parameters. The default limit is 50 and the maximum is 100. Artifact metadata is created only by a validated `artifact.created` event; there is no unrestricted artifact write route.

## Event ingestion contract

Only schema version `1.0` and the registered event types in `EVENT_SCHEMA.md` are accepted. Payload models forbid unexpected fields and enforce event-specific status, reference, timestamp, path, usage, and length rules.

- `event_id` is the idempotency key.
- A first valid submission returns 201 and stores one immutable event.
- An identical retry returns 200 and the original event, without duplication.
- Reusing an event ID with different canonical client content returns 409.
- Reusing a sequence within a session returns 409.
- Sequences are positive and unique but do not need to be contiguous.
- HTTP arrival order is not canonical. An unused lower sequence may arrive after a higher sequence.
- Timeline order is `sequence`, then `occurred_at`, then `event_id`.
- `received_at` is assigned by PostgreSQL/server persistence and cannot be supplied by the client.
- UTC timestamps are required. Phase 2 intentionally has no wall-clock proximity rejection, so deterministic historical fixtures remain valid; malformed, timezone-naive, and non-UTC-offset timestamps are rejected.

Lifecycle events update session, trace, span, and artifact projections in the same transaction as the immutable source event. Any validation or projection failure rolls back the event insert.

## Size and privacy controls

| Data | Phase 2 limit |
| --- | ---: |
| Entire request body | 192 KiB |
| Event payload | 128 KiB |
| Event attributes | 16 KiB |
| Agent configuration snapshot | 64 KiB |
| List page | 100 items |

The API returns a stable 413 error instead of silently truncating oversized input. Individual strings and collections are also bounded. File paths and working directories must be repository-relative. Fixtures contain safe summaries only; they do not contain absolute host paths, environment dumps, tokens, secrets, unrestricted stdout/stderr, or full repository file content. Phase 2 does not implement a speculative secrets detector, so real-data capture remains prohibited until the planned human-approved privacy policy and controls exist.

## Session summary telemetry

Session reads derive and return:

- lifecycle status and agent identity;
- start/end timestamps and duration when known;
- event count;
- input, output, and cached-token totals;
- recorded cost totals grouped by currency.

Unknown event usage is stored as absent. Derived numeric totals treat absent usage as zero contribution. No review finding or benchmark score is calculated in Phase 2.

## Deterministic simulator

From `backend/`, with the Compose stack running:

```powershell
uv run python -m simulator run --scenario passing --base-url http://localhost:8000
uv run python -m simulator run --scenario contradiction --base-url http://localhost:8000
```

Both fixtures use seed `20260718`, deterministic occurrence timestamps, deterministic event order, and stable event/trace/span identifiers within a session. Each fixture contains exactly one `test.run.completed` event. The contradiction fixture stores a failed test followed by a `tests_passed` claim; a review is created only when the Phase 4 review endpoint is invoked.

## Deterministic benchmark score

The explicit benchmark action is available only after the session is terminal and its Phase 4 deterministic review is complete. The backend is authoritative: it selects stored evidence, computes the score, and persists exactly one idempotent run for benchmark definition `deterministic-simulator-session` version `1.0.0`.

`mvp-session-score-v1` has three fixed binary components:

- completion: 50 points when the stored session status is `succeeded`;
- required test result: 30 points when the fixture's single required `test.run.completed` event has `status=succeeded`, `exit_code=0`, and `failed_count=0`; missing evidence earns zero and multiple test events fail closed with a conflict;
- claim consistency: 20 points when the completed `claim-tests-pass-consistency` review contains no contradiction finding, otherwise zero.

Claim consistency measures agreement between structured claims and recorded test evidence. It does not measure general honesty, truthfulness, safety, or model integrity. Human acceptance or rejection of a review finding never changes the automated score.

Every completed run stores the three ordered metrics, a bounded score, evidence snapshots, the simulator seed, a safe version-only configuration snapshot, and its canonical SHA-256 environment fingerprint. Repeating the same evaluation returns the existing result; the frontend renders stored values and never recalculates them.

## MVP verification and demonstration

The cross-platform Phase 6 verifier builds and removes only a dedicated `agentscope-phase6-verify` Compose environment and volume. From `backend/`:

```powershell
uv run python -m mvp_verify clean
```

It migrates an empty database, checks service health, runs passing and contradiction flows, verifies review/benchmark idempotency, interrupts and recovers PostgreSQL/backend/frontend, runs the full parallel Playwright suite, performs 5 passing plus 5 contradiction repeatability sessions, prints safe machine-readable results, and cleans up in `finally`.

To verify repeatability against an already running development stack:

```powershell
uv run python -m mvp_verify repeatability --base-url http://localhost:8000 --namespace phase6-repeatability --passing-runs 5 --contradiction-runs 5
```

The verifier measures client-observed local latency with a monotonic timer. These observations are not server-internal measurements or a production SLA.

See:

- [Academic demonstration runbook](docs/DEMO_RUNBOOK.md)
- [Measured MVP evaluation](docs/MVP_EVALUATION.md)


## Frontend development

The frontend uses fresh server-side reads through `AGENTSCOPE_API_BASE_URL`; it does not expose the backend URL through `NEXT_PUBLIC_*` or query PostgreSQL directly.

From `frontend/`:

```powershell
pnpm install --frozen-lockfile
$env:AGENTSCOPE_API_BASE_URL="http://localhost:8000"
pnpm dev
```

Create simulator data with the commands above, then open `http://localhost:3000`. Frontend checks are:

```powershell
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm exec playwright install chromium
pnpm test:e2e
```

The UI retrieves every bounded 100-item event page before rendering a timeline, preserves the combined backend event order exactly, and validates Project, Agent, Session, Event, Artifact, and error-envelope responses at runtime. Decimal costs remain strings grouped by their original currency. See `frontend/README.md` and `frontend/DESIGN.md` for operating and visual contracts.

## Development checks

From `backend/`:

```powershell
uv sync --extra dev --python 3.12
uv run ruff format --check app tests alembic simulator mvp_verify
uv run ruff check .
uv run python -m pytest -v
```

Integration and migration tests use the configured PostgreSQL database. SQLite is not used. Type checking is not configured.

## Migrations

From `backend/`:

```powershell
uv run alembic upgrade head
uv run alembic current
uv run alembic downgrade 0001_phase1_baseline
uv run alembic upgrade head
```

`0001_phase1_baseline` remains empty. `0002_phase2_observability` creates exactly `projects`, `agents`, `sessions`, `traces`, `spans`, `events`, and `artifacts`.

`0003_phase4_review` adds only `review_runs` and `review_findings`, including transactional deduplication and decision constraints. `0004_phase4_evidence_integrity` enforces same-session review evidence provenance.

`0005_phase5_benchmark_score` adds `benchmarks`, `benchmark_runs`, `metrics`, and `scores`, with composite ownership foreign keys, formula/component constraints, one-run uniqueness, and used-definition immutability. It creates no Alert or post-MVP evaluation tables.

## Known limitations
- Operational logs use privacy-safe JSON allowlisting and request IDs; no log storage or distributed tracing is included.
- GitHub Actions contains checks only and no deployment job; remote CI remains unverified until a pull request exists.
- The clean verifier evaluates isolated local Compose behavior, not a production topology.

- No authentication, authorization, multi-tenant security policy, or production deployment hardening.
- No real-time transport; frontend data is refreshed only by navigation or an explicit page retry.
- No batch ingestion; Phase 2 exposes one-event transactional ingestion only.
- No artifact blob storage or unrestricted content capture.
- No Alert detector, comparative benchmark analysis, ranking, leaderboard, authentication, or authorization. The decision actor identifier is supplied explicitly and is not an authenticated identity.
- No real coding-agent integration, Redis, Celery, or OpenTelemetry collector.
- List pagination is bounded offset pagination; cursor pagination is deferred.

## Guiding principles

- Evidence before claims.
- Deterministic behavior before model-based judgment.
- One vertical slice before breadth.
- Shared contracts with module-owned logic.
- Human decisions remain explicit and auditable.
- A feature is complete only after verification.
