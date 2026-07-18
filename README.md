# AgentScope

AgentScope is a final-year engineering project for observing, verifying, and evaluating AI coding agents in one platform. Its three modules share one normalized session record so that runtime evidence can support both trustworthy review findings and reproducible benchmark scores.

## Modules

1. **Agent Observability Platform (foundation):** captures sessions, traces, messages, tool calls, file operations, commands, test results, errors, latency, token usage, and cost.
2. **Trustworthy AI Code Review:** combines Git diffs, repository context, static analysis, tests, and trace evidence to produce review findings with evidence, confidence, and human decisions.
3. **Multi-Agent Evaluation Benchmark:** compares agent configurations across task success, code quality, reliability, coordination, efficiency, and reproducibility.

## MVP vertical slice

The first end-to-end slice is intentionally small:

1. A deterministic simulated coding agent starts a session.
2. The simulator sends normalized events.
3. FastAPI validates and stores them in PostgreSQL.
4. A Next.js page displays the session and ordered event timeline.
5. A deterministic rule produces an evidence-backed finding if the agent claims tests passed while a test event records failure.
6. A transparent formula produces one benchmark score for the session.

No real coding-agent integration is part of the MVP. The first later integration will expose exactly one tool.

## Technical direction

- Frontend: Next.js, TypeScript, Tailwind CSS, shadcn/ui
- Backend: Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- Database: PostgreSQL
- Background work: Redis and Celery only after a measured need
- Local development: Docker Compose
- Architecture: modular monolith with explicit module boundaries
- MVP transport: synchronous REST ingest and read APIs; live streaming is post-MVP

## Planning map

- [Project vision](PROJECT_VISION.md)
- [MVP scope](MVP_SCOPE.md)
- [System architecture](SYSTEM_ARCHITECTURE.md)
- [Domain model](DOMAIN_MODEL.md)
- [Normalized event schema](EVENT_SCHEMA.md)
- [Implementation roadmap](IMPLEMENTATION_ROADMAP.md)
- [Team responsibilities](TEAM_RESPONSIBILITIES.md)
- [Instructions for future coding sessions](AGENTS.md)
- [Phase history](PHASE_LOG.md)

## Current status

Phase 1, backend and platform foundation, is complete. The repository now contains a Python 3.12 FastAPI shell, validated settings, SQLAlchemy/PostgreSQL connectivity, an empty Alembic baseline, standard API errors, `/health`, `/ready`, tests, and Docker Compose for backend plus PostgreSQL. Phase 2 has not started; there are no AgentScope business models, tables, APIs, event contracts, review rules, benchmark logic, simulator, or frontend.

## Phase 1 local setup

Prerequisites: Python 3.12, [uv](https://docs.astral.sh/uv/), Docker Desktop, and Docker Compose.

1. Copy `.env.example` to `.env`.
2. Replace every `change-me` placeholder. Do not commit `.env`.
3. If host port 5432 is already occupied, set `POSTGRES_PORT` to another free port such as `55432` and update the host-side `DATABASE_URL` accordingly.
4. Start both allowed services:

   ```powershell
   docker compose up -d --build --wait
   ```

5. Verify the only application endpoints:

   ```powershell
   Invoke-RestMethod http://localhost:8000/health
   Invoke-RestMethod http://localhost:8000/ready
   ```

6. Stop the stack when finished. The named PostgreSQL volume is preserved unless explicitly removed:

   ```powershell
   docker compose down
   ```

## Backend development checks

From `backend/`:

```powershell
uv sync --extra dev --python 3.12
uv run ruff format --check app tests alembic
uv run ruff check app tests alembic
uv run pytest -v
```

The integration and migration tests require the configured PostgreSQL database to be running. Type checking is not configured in Phase 1.

## Migrations

From `backend/`, with the root `.env` configured:

```powershell
uv run alembic upgrade head
uv run alembic current
uv run alembic downgrade base
```

`0001_phase1_baseline` is intentionally empty. It creates no AgentScope business tables. The backend container runs `alembic upgrade head` before starting Uvicorn.

## Guiding principles

- Evidence before claims.
- Deterministic behavior before model-based judgment.
- One vertical slice before breadth.
- Shared contracts with module-owned logic.
- Human decisions remain explicit and auditable.
- A feature is complete only after verification.
