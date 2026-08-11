# AgentScope MVP Demonstration Runbook

## 1. Purpose

This runbook demonstrates the completed academic MVP: deterministic simulator evidence flows through observability, timeline inspection, trustworthy review, an immutable human decision, and the stored benchmark score.

## 2. Architecture summary

The modular monolith uses a Next.js frontend, FastAPI backend, PostgreSQL, and a deterministic HTTP simulator. Review and benchmark modules consume stored evidence; the frontend never calculates authoritative findings or scores.

## 3. Prerequisites

Install Python 3.12, uv, Node.js 22, pnpm 10.11, Docker Desktop with Compose, and Chromium for Playwright. Copy `.env.example` to `.env`, replace placeholders, and never commit `.env`.

## 4. Clean startup

For normal development, from the repository root:

```powershell
docker compose up -d --build --wait
docker compose ps
```

For an isolated verification that never removes the normal development volume:

```powershell
Set-Location backend
uv sync --extra dev --python 3.12
uv run python -m mvp_verify clean --evidence-output ../docs/evidence/phase6-mvp-evaluation.json
```

The equivalent POSIX command is `cd backend && uv sync --extra dev --python 3.12 && uv run python -m mvp_verify clean`. The verifier generates a unique `agentscope-phase6-verify-<suffix>` Compose project by default; an explicit safe project name is optional. Each run uses dedicated free host ports and labeled resources, so concurrent runs clean up only their own containers, network, and volume. Failure diagnostics are redacted, capped, and written only to a temporary or explicitly supplied diagnostics directory; a primary verification failure is never replaced by secondary diagnostics or cleanup errors.

## 5. Service URLs

- Frontend: `http://localhost:3000`
- Backend liveness: `http://localhost:8000/health`
- Backend readiness: `http://localhost:8000/ready`

FastAPI Swagger, Redoc, and OpenAPI endpoints are intentionally disabled.

## 6. Passing scenario

From `backend/`:

```powershell
uv run python -m simulator run --scenario passing --base-url http://localhost:8000 --namespace demo-passing
```

Copy the returned project and session IDs. The session must contain 12 events and one successful `test.run.completed`.

## 7. Contradiction scenario

```powershell
uv run python -m simulator run --scenario contradiction --base-url http://localhost:8000 --namespace demo-contradiction
```

This stores one failed test event and a later structured `tests_passed` claim. It does not create a finding or score until the explicit UI actions are used.

## 8. Timeline inspection

Open `http://localhost:3000`, select the simulator project and session, and verify 12 events ordered by sequence 1 through 12. Expand events to inspect the normalized schema and safe payload summaries.

## 9. Review finding inspection

Select **Run deterministic review** on the contradiction session. Verify one high-severity, confidence `1.000`, `claim-tests-pass-consistency` finding. Expand **Why was this finding created?**.

## 10. Human decision demonstration

Enter a reviewer identifier and accept or reject the finding. Refresh the page. The decision, actor, server timestamp, and optional note remain visible; the buttons disappear because the decision is immutable.

## 11. Benchmark score demonstration

Return to the session and select **Run benchmark evaluation**. Inspect the three stored components, formula version, evidence links, safe configuration snapshot, and SHA-256 environment fingerprint.

## 12. Expected passing score

The passing fixture scores 100: completion 50, required test result 30, claim consistency 20.

## 13. Expected contradiction score

The contradiction fixture scores 50: completion 50, required test result 0, claim consistency 0. Acceptance or rejection of the finding does not change this score.

## 14. Evidence navigation

From a score component, use **Open timeline evidence** or **Open deterministic review**. From a finding, use the claim-event and test-event links to return to the exact stored timeline evidence.

## 15. Recovery demonstration

The clean verifier automatically stops and restarts PostgreSQL, backend, and frontend. It confirms `/health` remains live during database loss, `/ready` returns 503, persisted records survive, idempotent retries do not duplicate data, the frontend response contains no secret/traceback during backend loss, and deep links recover after service restart.

## 16. Repeatability command

With a running stack:

```powershell
Set-Location backend
uv run python -m mvp_verify repeatability --base-url http://localhost:8000 --namespace demo-repeatability --passing-runs 5 --contradiction-runs 5 --output "$env:TEMP\agentscope-repeatability.json"
```

POSIX: `uv run python -m mvp_verify repeatability --base-url http://localhost:8000 --namespace demo-repeatability --passing-runs 5 --contradiction-runs 5 --output /tmp/agentscope-repeatability.json`.

The command prints a concise summary to stderr and JSON to stdout/file. The report contains safe IDs and local timings but no environment secrets or absolute repository paths.

## 17. Test commands

Backend, from `backend/`:

```powershell
uv run ruff check .
uv run pytest -q
uv run python -m pytest -q
uv run alembic current
```

Frontend, from `frontend/`:

```powershell
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm test:e2e -- --workers=4
```

## 18. Cleanup

Normal development cleanup preserves its database:

```powershell
docker compose down
```

The clean verifier removes only `agentscope-phase6-verify` and its volume in a `finally` block. If interrupted externally, run `docker compose -p agentscope-phase6-verify down --volumes --remove-orphans`.

## 19. Troubleshooting

- Occupied PostgreSQL port: set a free `POSTGRES_PORT` and make host `DATABASE_URL` match.
- Unhealthy database: inspect `docker compose ps` and `docker compose logs postgres`; do not delete the normal volume as a first response.
- Missing simulator records: use a new normalized `--namespace` and copy the exact returned IDs.
- Stale verification environment: remove only `agentscope-phase6-verify` with the cleanup command above.
- Corepack/pnpm signature failure: verify Node/Corepack and the pinned pnpm 10.11 installation; do not bypass lockfile verification.
- Windows CRLF observation: the checkout may make a full-tree Ruff format check report inherited files; format/check changed Python paths and use LF in CI without reformatting unrelated history.
- Docker daemon unavailable: start Docker Desktop and wait for `docker info` to succeed.
- Playwright browser missing: run `pnpm exec playwright install chromium` (or `--with-deps chromium` in Linux CI).
- Readiness unavailable: `/health` proves process liveness; inspect PostgreSQL before expecting `/ready` to return 200.

## 20. Known limitations

The MVP has no authentication or authorization; `decided_by` is caller-supplied. Execution is synchronous. It has one simulator, one review rule, one fixed benchmark, no real agent adapter, no production deployment, no streaming/background jobs, and no artifact blob/file-content capture. Claim consistency is only agreement between structured claims and stored test evidence; it is not honesty, truthfulness, safety, or model integrity.
