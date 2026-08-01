# AgentScope MVP Evaluation

## Objective

Evaluate whether the completed deterministic MVP can reproducibly ingest normalized simulator evidence, expose a canonical timeline, create the approved evidence-backed review result, preserve one immutable human decision, and calculate the documented score from a clean environment.

## Evaluation questions

1. Do passing and contradiction fixtures preserve their exact 12-event evidence contract?
2. Are review and benchmark executions deterministic, idempotent, and free from duplicates?
3. Does a human decision remain immutable and score-neutral?
4. Can a clean stack migrate, recover from service interruption, and reproduce the UI flow?
5. Do existing request limits reject unsafe inputs without partial persistence?
6. What client-observed local API latency occurred during the repeatability run?

## Deterministic scenarios and expected evidence

Both scenarios use seed `20260718`, sequences 1-12, and exactly one `test.run.completed`. Passing evidence records a successful test and receives no contradiction finding. Contradiction evidence records a failed test followed by a structured `tests_passed` claim and receives exactly one high-severity confidence-`1.000` `claim-tests-pass-consistency` finding.

## Expected scores

The fixed `mvp-session-score-v1` result is 100 (50/30/20) for passing and 50 (50/0/0) for contradiction. Claim consistency measures consistency between structured claims and recorded test evidence. It does not measure honesty, truthfulness, safety, or model integrity.

## Method

On 2026-08-01, `python -m mvp_verify clean` built PostgreSQL, backend, and frontend under the dedicated `agentscope-phase6-verify` Compose project, migrated an empty database to head, exercised public HTTP/UI boundaries, interrupted and restarted each service, ran the full parallel browser suite, ran five fresh passing and five fresh contradiction sessions, and removed the dedicated volume.

Each repeatability run created a fresh session, ingested 12 events, started review and benchmark through public APIs, retried both actions, and checked unique events/runs/findings/metrics/scores. Contradiction decisions alternated accepted/rejected to verify score neutrality.

## Ten-run results

All 5 passing sessions scored 100 with 50/30/20 and no finding. All 5 contradiction sessions scored 50 with 50/0/0, exactly one approved finding, high severity, confidence `1.000`, and alternating immutable decisions. All 120 events retained canonical sequence order. No duplicate event, review, finding, benchmark, metric, or score was observed. Idempotent retries returned stored run IDs.

All ten runs produced the same safe environment fingerprint:

`b77f722003cd08fe8272be303a305a8b3eb1dd23b33220b56220524b05fa85e4`

## Local latency observations

Measurements use a monotonic timer around client-observed HTTP operations in an isolated local Docker Desktop stack. They are not server-internal timings and not a production SLA.

Across 120 individual event requests:

| Statistic | Milliseconds |
| --- | ---: |
| Minimum | 13.019 |
| Median | 18.130 |
| p95 (nearest rank) | 40.183 |
| Maximum | 69.618 |

Total ingest durations per 12-event session (ms): 377.731, 475.277, 303.294, 215.501, 230.856, 215.493, 201.437, 193.437, 180.392, 202.466.

Review durations per session (ms): 28.610, 31.402, 19.614, 25.290, 32.817, 31.371, 21.271, 24.263, 27.142, 25.526.

Benchmark durations per session (ms): 50.479, 51.121, 38.095, 22.907, 32.060, 28.355, 29.242, 21.639, 22.536, 21.779.

Full scenario durations per session (ms): 688.861, 775.891, 533.301, 392.156, 444.229, 465.163, 419.976, 394.341, 369.491, 391.605.

## Request-limit validation

The suite verified exactly 192 KiB is accepted by the whole-request guard and 192 KiB plus one byte returns stable 413. It also verified payload, attributes, and configuration snapshot limits; page size above 100; bounded strings/collections; and prohibited absolute/escaping paths. Rejections retained stable envelopes, stored no partial event, performed no silent truncation, left health/readiness available, and allowed a valid subsequent request.

## Recovery results

- PostgreSQL interruption: `/health` remained 200, `/ready` returned typed 503, restart restored readiness, stored session/review/decision/score remained intact, and retries stayed idempotent.
- Backend restart: the backend was confirmed unavailable, the frontend returned safe HTML without the isolated password, connection string, or traceback, readiness recovered, and persisted records remained accessible.
- Frontend restart: backend readiness remained healthy; session, review, and benchmark deep links returned successfully after restart.
- Invalid/duplicate/concurrent operations: inherited Phase 2-5 tests confirmed atomic rollback and uniqueness; no retry worker was introduced.

## Logging and privacy

Backend operational logs are JSON lines using the standard library. Records include UTC timestamp, level, service, action, request ID, normalized route, method, status, duration, safe domain IDs/outcome, and stable error code. The request ID is returned as `x-request-id`. Tests cover ingest, rejection, review, benchmark, and readiness. Passwords, URLs, bodies, payloads, evidence snapshots, file content, cookies, tokens, and raw command output are not allowlisted.

## Migration and automated checks

The clean run migrated an empty database through `0005_phase5_benchmark_score (head)`; Phase 6 adds no migration or table. The full isolated Playwright run passed 12 tests using four parallel workers across desktop and mobile in 47.9 seconds. The final local backend/frontend suite counts and migration downgrade/upgrade checks are recorded in `PHASE_LOG.md`.

The GitHub Actions workflow validates backend lint/format/tests/migrations, frontend lint/typecheck/tests/build, and full-stack clean Playwright verification on pull requests and pushes to `main`. Local commands were verified; remote GitHub Actions has not run because no pull request is open.

## Reproducibility evidence

The verifier is cross-platform Python, uses a fixed Compose project prefix and free host ports, touches only its dedicated volume, creates demonstration records through public boundaries, emits machine-readable JSON, and cleans up in `finally`. Playwright data is isolated per test, project, worker, and retry rather than shared by viewport or ambient database state.

## Limitations and threats to validity

- Simulator results do not establish real-agent performance.
- One benchmark and one review rule limit generalizability.
- Local Docker timings depend on host load and are not a production SLA.
- Authentication and authorization are absent; `decided_by` remains caller-supplied.
- Synchronous review/benchmark execution is an intentional MVP choice.
- No real coding-agent adapter is included.
- The deterministic fixtures exercise controlled structured evidence, not unrestricted real repositories, command output, or file content.
- Environment fingerprint stability shows version/configuration reproducibility, not behavioral equivalence across different machines.
- The evaluated stack is local development infrastructure, not production deployment.

## Post-MVP work

Human approval is required before any real single-tool agent adapter, authentication/authorization design, privacy/retention policy, additional review rule or benchmark, comparative research evaluation, production deployment, or Phase 7 work.
