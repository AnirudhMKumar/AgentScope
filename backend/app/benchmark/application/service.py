"""Transactional deterministic benchmark evaluation service."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from app.benchmark.application.fingerprint import (
    build_environment_snapshot,
    canonical_fingerprint,
)
from app.benchmark.application.formula import calculate_mvp_session_score
from app.benchmark.application.ports import BenchmarkRepositoryPort
from app.benchmark.contracts import (
    BenchmarkIdentity,
    BenchmarkRunRead,
    BenchmarkRunSummary,
    MetricRead,
    ScoreRead,
)
from app.benchmark.domain.constants import (
    BENCHMARK_DEFINITION,
    BENCHMARK_NAME,
    BENCHMARK_VERSION,
    COMPONENT_DEFINITIONS,
    EVALUATOR_VERSION,
    EVENT_SCHEMA_VERSION,
    FORMULA_VERSION,
    REQUIRED_EVENT_TYPE,
    SCORE_NAME,
)
from app.benchmark.domain.enums import BenchmarkRunStatus, MetricDirection
from app.core.errors import AppError
from app.observability.contracts.events import TestRunCompletedPayload
from app.review.domain.constants import RULE_ID, RULE_SET_VERSION, RULE_VERSION
from app.review.domain.enums import ReviewRunStatus

TERMINAL_SESSION_STATUSES = {"succeeded", "failed", "cancelled"}


def _error(status: int, code: str, message: str) -> AppError:
    return AppError(status_code=status, code=code, message=message)


def _iso(value: datetime | None) -> str | None:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z") if value else None


class BenchmarkService:
    def __init__(self, repository: BenchmarkRepositoryPort) -> None:
        self.repository = repository

    def start_benchmark(self, project_id: UUID, session_id: UUID) -> tuple[BenchmarkRunRead, bool]:
        if self.repository.lock_project(project_id) is None:
            raise _error(404, "project_not_found", "Project was not found.")
        session = self.repository.lock_session(project_id, session_id)
        if session is None:
            raise _error(404, "session_not_found", "Session was not found in this project.")
        if session.status not in TERMINAL_SESSION_STATUSES or session.ended_at is None:
            raise _error(
                409,
                "session_not_benchmarkable",
                "Only a terminal session can be benchmarked.",
            )

        benchmark = self._ensure_benchmark(project_id)
        existing = self.repository.get_run_for_benchmark_session(benchmark.id, session_id)
        if existing is not None:
            return self._run_read(existing), False

        review = self.repository.get_review_run(project_id, session_id, RULE_SET_VERSION)
        if review is None:
            raise _error(
                409,
                "benchmark_review_required",
                "The approved deterministic review must run before benchmarking.",
            )
        if review.status != ReviewRunStatus.COMPLETED.value or review.ended_at is None:
            raise _error(
                409,
                "benchmark_review_incomplete",
                "The approved deterministic review must be completed before benchmarking.",
            )

        test_events = self.repository.list_test_events(project_id, session_id)
        if len(test_events) > 1:
            raise _error(
                409,
                "benchmark_test_evidence_ambiguous",
                "The MVP benchmark requires at most one test.run.completed event.",
            )
        test_event = test_events[0] if test_events else None
        test_payload = self._validated_test_payload(test_event) if test_event is not None else None
        required_test_passed = test_event is not None and self._test_passed(
            test_event.status, test_payload
        )
        contradiction = self.repository.get_contradiction_finding(review.id, RULE_ID, RULE_VERSION)
        result = calculate_mvp_session_score(
            session_succeeded=session.status == "succeeded",
            required_test_passed=required_test_passed,
            contradiction_found=contradiction is not None,
        )

        agent = self.repository.get_agent(project_id, session.agent_id)
        if agent is None:
            raise _error(409, "benchmark_agent_missing", "Session agent evidence is unavailable.")
        configuration = self._configuration_snapshot(session, agent)
        fingerprint = canonical_fingerprint(configuration)
        completion_evidence = self._completion_evidence(session)
        test_evidence = self._test_evidence(project_id, session_id, test_event, test_payload)
        consistency_evidence = self._consistency_evidence(review, contradiction)
        evidence_by_key = {
            "completion": completion_evidence,
            "required_test_result": test_evidence,
            "claim_consistency": consistency_evidence,
        }

        now = datetime.now(UTC)
        run = self.repository.create_run(
            {
                "project_id": project_id,
                "benchmark_id": benchmark.id,
                "session_id": session_id,
                "status": BenchmarkRunStatus.COMPLETED.value,
                "configuration_snapshot": configuration,
                "simulator_seed": session.seed,
                "environment_fingerprint": fingerprint,
                "started_at": now,
                "completed_at": now,
                "failure_details": None,
            }
        )
        self.repository.flush()
        breakdown: list[dict[str, Any]] = []
        for position, (component, definition) in enumerate(
            zip(result.components, COMPONENT_DEFINITIONS, strict=True)
        ):
            evidence = evidence_by_key[component.key.value]
            self.repository.create_metric(
                {
                    "benchmark_run_id": run.id,
                    "project_id": project_id,
                    "session_id": session_id,
                    "metric_key": component.key.value,
                    "name": definition["name"],
                    "description": definition["description"],
                    "value_type": "integer",
                    "unit": "binary",
                    "direction": MetricDirection.HIGHER_IS_BETTER.value,
                    "calculation_version": EVALUATOR_VERSION,
                    "run_value": component.value,
                    "awarded_points": component.awarded_points,
                    "maximum_points": component.maximum_points,
                    "position": position,
                    "evidence_references": evidence,
                }
            )
            breakdown.append(
                {
                    "metric_key": component.key.value,
                    "awarded_points": component.awarded_points,
                    "maximum_points": component.maximum_points,
                }
            )
        self.repository.create_score(
            {
                "benchmark_run_id": run.id,
                "project_id": project_id,
                "session_id": session_id,
                "score_name": SCORE_NAME,
                "total_value": result.total,
                "minimum_value": 0,
                "maximum_value": 100,
                "formula_version": result.formula_version,
                "component_breakdown": breakdown,
                "evidence_references": evidence_by_key,
                "computed_at": now,
            }
        )
        self.repository.flush()
        return self._run_read(run), True

    def list_runs(
        self, project_id: UUID, session_id: UUID, limit: int, offset: int
    ) -> list[BenchmarkRunSummary]:
        self._require_session(project_id, session_id)
        return [
            self._run_summary(run)
            for run in self.repository.list_runs(project_id, session_id, limit, offset)
        ]

    def get_run(self, project_id: UUID, session_id: UUID, run_id: UUID) -> BenchmarkRunRead:
        run = self.repository.get_run(project_id, session_id, run_id)
        if run is None:
            raise _error(404, "benchmark_run_not_found", "Benchmark run was not found.")
        return self._run_read(run)

    def _ensure_benchmark(self, project_id: UUID) -> Any:
        benchmark = self.repository.get_benchmark(project_id, BENCHMARK_NAME, BENCHMARK_VERSION)
        if benchmark is None:
            benchmark = self.repository.create_benchmark(
                {"project_id": project_id, **BENCHMARK_DEFINITION}
            )
            self.repository.flush()
            return benchmark
        stored = {
            key: getattr(benchmark, key)
            for key in (
                "name",
                "version",
                "description",
                "task_definition",
                "required_event_types",
                "metric_definitions",
                "formula_version",
            )
        }
        if stored != BENCHMARK_DEFINITION:
            raise _error(
                409,
                "benchmark_definition_conflict",
                "The stored benchmark definition differs from the approved immutable version.",
            )
        return benchmark

    def _require_session(self, project_id: UUID, session_id: UUID) -> Any:
        session = self.repository.lock_session(project_id, session_id)
        if session is None:
            raise _error(404, "session_not_found", "Session was not found in this project.")
        return session

    @staticmethod
    def _validated_test_payload(event: Any) -> TestRunCompletedPayload:
        if event.status not in {"succeeded", "failed"}:
            raise _error(
                409,
                "benchmark_test_evidence_malformed",
                "The stored required test evidence is malformed.",
            )
        try:
            return TestRunCompletedPayload.model_validate(event.payload)
        except ValidationError as error:
            raise _error(
                409,
                "benchmark_test_evidence_malformed",
                "The stored required test evidence is malformed.",
            ) from error

    @staticmethod
    def _test_passed(status: str, payload: TestRunCompletedPayload | None) -> bool:
        return (
            status == "succeeded"
            and payload is not None
            and payload.exit_code == 0
            and payload.failed_count == 0
        )

    @staticmethod
    def _completion_evidence(session: Any) -> dict[str, Any]:
        return {
            "kind": "session_status",
            "project_id": str(session.project_id),
            "session_id": str(session.id),
            "status": session.status,
            "started_at": _iso(session.started_at),
            "ended_at": _iso(session.ended_at),
        }

    @staticmethod
    def _test_evidence(
        project_id: UUID,
        session_id: UUID,
        event: Any | None,
        payload: TestRunCompletedPayload | None,
    ) -> dict[str, Any]:
        if event is None:
            return {
                "kind": "missing_required_event",
                "project_id": str(project_id),
                "session_id": str(session_id),
                "event_type": REQUIRED_EVENT_TYPE,
                "event_id": None,
            }
        if payload is None:
            raise AssertionError("validated test evidence payload is required")
        return {
            "kind": "event",
            "event_id": str(event.id),
            "project_id": str(event.project_id),
            "session_id": str(event.session_id),
            "trace_id": str(event.trace_id) if event.trace_id else None,
            "span_id": str(event.span_id) if event.span_id else None,
            "sequence": event.sequence,
            "occurred_at": _iso(event.occurred_at),
            "event_type": event.event_type,
            "status": event.status,
            "result": {
                key: getattr(payload, key)
                for key in (
                    "framework",
                    "command",
                    "exit_code",
                    "passed_count",
                    "failed_count",
                    "skipped_count",
                    "duration_ms",
                )
            },
        }

    @staticmethod
    def _consistency_evidence(review: Any, finding: Any | None) -> dict[str, Any]:
        return {
            "kind": "completed_review",
            "review_run_id": str(review.id),
            "project_id": str(review.project_id),
            "session_id": str(review.session_id),
            "review_status": review.status,
            "review_result": review.result,
            "review_completed_at": _iso(review.ended_at),
            "rule_set_version": review.rule_set_version,
            "rule_id": RULE_ID,
            "rule_version": RULE_VERSION,
            "contradiction_finding_id": str(finding.id) if finding else None,
        }

    @staticmethod
    def _configuration_snapshot(session: Any, agent: Any) -> dict[str, Any]:
        return build_environment_snapshot(
            benchmark_name=BENCHMARK_NAME,
            benchmark_version=BENCHMARK_VERSION,
            formula_version=FORMULA_VERSION,
            event_schema_version=EVENT_SCHEMA_VERSION,
            evaluator_version=EVALUATOR_VERSION,
            simulator_seed=session.seed,
            agent_adapter_name=agent.adapter_name,
            agent_adapter_version=agent.adapter_version,
            required_event_types=[REQUIRED_EVENT_TYPE],
            metric_keys=[definition["key"] for definition in COMPONENT_DEFINITIONS],
        )

    @staticmethod
    def _benchmark_identity(benchmark: Any) -> BenchmarkIdentity:
        return BenchmarkIdentity.model_validate(benchmark)

    def _run_summary(self, run: Any) -> BenchmarkRunSummary:
        benchmark = self.repository.get_benchmark_by_id(run.project_id, run.benchmark_id)
        score = self.repository.get_score(run.id)
        if benchmark is None or score is None:
            raise _error(409, "benchmark_run_incomplete", "Benchmark run data is incomplete.")
        return BenchmarkRunSummary.model_validate(
            {
                **self._run_values(run),
                "benchmark": self._benchmark_identity(benchmark),
                "total_value": score.total_value,
                "maximum_value": score.maximum_value,
            }
        )

    def _run_read(self, run: Any) -> BenchmarkRunRead:
        benchmark = self.repository.get_benchmark_by_id(run.project_id, run.benchmark_id)
        score = self.repository.get_score(run.id)
        if benchmark is None or score is None:
            raise _error(409, "benchmark_run_incomplete", "Benchmark run data is incomplete.")
        metrics = [
            MetricRead.model_validate(metric) for metric in self.repository.list_metrics(run.id)
        ]
        return BenchmarkRunRead.model_validate(
            {
                **self._run_values(run),
                "benchmark": self._benchmark_identity(benchmark),
                "total_value": score.total_value,
                "maximum_value": score.maximum_value,
                "metrics": metrics,
                "score": ScoreRead.model_validate(score),
            }
        )

    @staticmethod
    def _run_values(run: Any) -> dict[str, Any]:
        return {
            key: getattr(run, key)
            for key in (
                "id",
                "project_id",
                "session_id",
                "status",
                "configuration_snapshot",
                "simulator_seed",
                "environment_fingerprint",
                "started_at",
                "completed_at",
                "failure_details",
                "created_at",
            )
        }
