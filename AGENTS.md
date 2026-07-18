# Instructions for Future Codex Sessions

These instructions apply to the entire repository. More specific nested `AGENTS.md` files may add constraints but may not weaken these rules.

## Before changing anything

1. Read `README.md`, `PROJECT_VISION.md`, `MVP_SCOPE.md`, `SYSTEM_ARCHITECTURE.md`, `DOMAIN_MODEL.md`, `EVENT_SCHEMA.md`, `IMPLEMENTATION_ROADMAP.md`, `TEAM_RESPONSIBILITIES.md`, and `PHASE_LOG.md` as relevant to the task.
2. Identify the single active phase in `IMPLEMENTATION_ROADMAP.md` and verify its prerequisites in `PHASE_LOG.md`.
3. Inspect the current repository and uncommitted work. Preserve user changes.
4. When codebase-memory-mcp is available and configured, it may be used for repository discovery. When it is unavailable, use ordinary repository inspection, file search, and text search. Its absence must never block a task or be treated as an error.
5. State the intended phase-scoped change and checks before implementation.

## Scope discipline

- Work only on the active phase.
- Do not implement future phases early.
- Do not perform unrelated refactoring, cleanup, dependency upgrades, or formatting churn.
- Do not initialize or introduce infrastructure that the active phase does not require.
- Keep frontend, backend foundation, observability/integrations, trustworthy review, and benchmarking implementation in their designated phases.
- A future-phase stub may exist only when essential for compilation and must contain no future business logic.

## Architecture and schema discipline

- Follow the modular-monolith boundaries and dependency rules in `SYSTEM_ARCHITECTURE.md`.
- Treat `EVENT_SCHEMA.md` and the domain invariants as contracts.
- Do not change architecture, APIs, event fields/types, domain semantics, confidence meaning, score formulas, or persistence schemas silently.
- For an intentional contract change, explain the conflict, update every affected planning document and migration/fixture, and add compatibility tests.
- Preserve raw events and evidence snapshots; do not rewrite history to make a result pass.
- Redis/Celery, real-time streaming, extra databases, microservices, LLM judges, and additional integrations require their planned phase and evidence of need.

## Implementation quality

- Add tests for every implemented feature, including happy path, boundary conditions, and relevant failures.
- Prefer deterministic fixtures and explicit versions for rules, formulas, schemas, and adapters.
- Make external inputs validated, size-bounded, retry-safe where specified, and safe for logs.
- Never claim a feature works without verification.
- Run all checks relevant to the changed area before claiming completion. If a check cannot run, report exactly why and do not describe it as passing.

## Phase completion

Before declaring a task or phase complete:

1. Compare the result with the active phase objective, acceptance criteria, testing requirements, and checklist.
2. Run relevant unit, integration, contract, migration, frontend, browser, or end-to-end checks.
3. Update `IMPLEMENTATION_ROADMAP.md` task/checklist status accurately.
4. Append an entry to `PHASE_LOG.md` with date, scope, modified files, commands, exact results, limitations, decisions, and remaining work.
5. Clearly report to the human:
   - modified files;
   - commands run;
   - test/check results;
   - limitations and unverified behavior;
   - remaining work and the next allowed phase.

## Human decisions

- Make reasonable, reversible implementation choices that remain inside approved contracts.
- Ask for a human decision only when there is a genuine architectural conflict, destructive action, security/privacy policy choice, externally visible behavior choice, or ambiguity that would materially change the approved scope.
- Do not use a preference question to avoid routine engineering work.
- Record approved architectural decisions in the relevant planning documents and `PHASE_LOG.md` before implementing them.

## Prohibited completion claims

Do not say “done,” “working,” “fixed,” “secure,” “production-ready,” or equivalent unless the relevant acceptance criteria were verified. Code presence, a successful build alone, or visual plausibility is not proof of end-to-end behavior.
