# Team Responsibilities

## Proposed four-member assignment

The names come from the supplied project presentation. The mapping is proposed and requires team confirmation.

| Member | Primary workstream | Main ownership |
| --- | --- | --- |
| Anirudh Kumar | Backend and platform foundation | FastAPI composition, configuration, PostgreSQL/SQLAlchemy, Alembic, API conventions, Docker Compose, integration test infrastructure |
| Sumit Maurya | Observability and agent integrations | Event schema implementation, sessions/traces/spans/events, ingest/timeline services, simulator, future one-tool adapter |
| Sukriti Prajapati | Trustworthy code review and verification | Review runs/findings, evidence model, contradiction rule, confidence semantics, human decision audit, later diff/static-analysis verification |
| Kalyani Kurunkar | Benchmarking, frontend analytics and research evaluation | Benchmark definitions/runs/metrics/scores, Next.js analytics views, experiment design, reproducibility, academic evaluation |

## Shared responsibilities

All members share responsibility for:

- reviewing changes to shared contracts before implementation;
- adding and maintaining tests for owned features;
- running relevant checks and recording evidence;
- reviewing privacy, security, and research-ethics implications;
- updating `IMPLEMENTATION_ROADMAP.md` and `PHASE_LOG.md`;
- participating in the Phase 6 end-to-end demonstration.

## Boundary expectations

### Backend and platform foundation

- Provides stable infrastructure and application interfaces.
- Does not absorb observability, review, or benchmark business rules.
- Coordinates migrations and cross-module API conventions.

### Observability and agent integrations

- Owns the normalized evidence pipeline and adapter contract.
- Does not persist through private shortcuts or create review/score semantics.
- Coordinates schema changes with every downstream owner.

### Trustworthy code review and verification

- Owns finding evidence, deduplication, confidence meaning, and human decisions.
- Does not mutate raw events or treat confidence as proof.
- Coordinates with observability for evidence interfaces and benchmarking for claim consistency metrics.

### Benchmarking, frontend analytics and research evaluation

- Owns formula versions, experimental controls, score/read-model visualization, and research reporting.
- Does not calculate authoritative metrics in the browser.
- Frontend platform components may be reviewed jointly with the backend owner.

## Collaboration workflow

1. The active phase owner proposes a small task tied to acceptance criteria.
2. Any contract/schema change is reviewed by all affected owners before code changes.
3. At least one non-author reviews each feature and its tests.
4. The owner records commands, results, limitations, and remaining work in the phase log.
5. Phase completion requires team review; architecture conflicts go to a human decision record.

## Recommended review pairs

- Backend changes: Anirudh + the consuming module owner.
- Event/adapter changes: Sumit + Sukriti or Kalyani depending on downstream impact.
- Review logic: Sukriti + Sumit for evidence correctness.
- Benchmark/formula changes: Kalyani + Sukriti for validity and claim consistency semantics.
- Frontend changes: Kalyani + the backend owner of the displayed read model.

## Workload note

Frontend analytics and benchmarking share one workstream because their outputs are closely related, but Phase 3 frontend foundation and Phase 5 benchmark implementation remain separate. If workload becomes unbalanced, tasks may be reassigned without changing domain ownership or silently merging phases.
