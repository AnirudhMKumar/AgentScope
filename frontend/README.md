# AgentScope Frontend

Phase 3 provides a read-only interface for stored Phase 2 projects, sessions, backend-derived summaries, and canonical event timelines.

## Prerequisites

- Node.js 22 or newer
- pnpm 10.11
- AgentScope backend and PostgreSQL running locally

## Local development

From `frontend/`:

```powershell
pnpm install --frozen-lockfile
$env:AGENTSCOPE_API_BASE_URL="http://localhost:8000"
pnpm dev
```

Open `http://localhost:3000`. The variable is server-only and must not use a `NEXT_PUBLIC_` prefix.

Create deterministic evidence from `backend/`:

```powershell
uv run python -m simulator run --scenario passing --base-url http://localhost:8000
uv run python -m simulator run --scenario contradiction --base-url http://localhost:8000
```

## Docker Compose

From the repository root:

```powershell
docker compose up -d --build --wait
docker compose ps
```

Compose exposes the frontend on port 3000 and supplies `AGENTSCOPE_API_BASE_URL=http://backend:8000` over the service network.

## Verification

```powershell
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm exec playwright install chromium
pnpm test:e2e
```

The Playwright smoke test expects deterministic simulator data in the running Phase 2 backend.

## Scope and limitations

The frontend always fetches fresh data server-side, validates responses at runtime, and preserves the event order returned by the backend. It does not calculate authoritative summaries, inspect artifact blobs, poll, stream, authenticate users, or implement Alert, review, contradiction, benchmark, metric, or score behaviour. Production deployment and security hardening are not configured.
