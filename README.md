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

Phase 0, planning foundation, is complete when the documents above pass the consistency audit recorded in `PHASE_LOG.md`. No application code, dependencies, infrastructure, or Git repository is created by this phase.

## Guiding principles

- Evidence before claims.
- Deterministic behavior before model-based judgment.
- One vertical slice before breadth.
- Shared contracts with module-owned logic.
- Human decisions remain explicit and auditable.
- A feature is complete only after verification.
