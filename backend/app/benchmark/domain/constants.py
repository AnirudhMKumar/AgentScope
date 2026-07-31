"""Versioned identifiers and immutable definition for the MVP benchmark."""

from typing import Any

from app.benchmark.domain.enums import MetricKey

BENCHMARK_NAME = "deterministic-simulator-session"
BENCHMARK_VERSION = "1.0.0"
FORMULA_VERSION = "mvp-session-score-v1"
EVALUATOR_VERSION = "1.0.0"
EVENT_SCHEMA_VERSION = "1.0"
SCORE_NAME = "mvp-session-score"
REQUIRED_EVENT_TYPE = "test.run.completed"

COMPONENT_DEFINITIONS: tuple[dict[str, Any], ...] = (
    {
        "key": MetricKey.COMPLETION.value,
        "name": "Session completion",
        "description": "Whether the authoritative stored session status is succeeded.",
        "maximum_points": 50,
    },
    {
        "key": MetricKey.REQUIRED_TEST_RESULT.value,
        "name": "Required test result",
        "description": "Whether the single required structured test result passed.",
        "maximum_points": 30,
    },
    {
        "key": MetricKey.CLAIM_CONSISTENCY.value,
        "name": "Claim consistency",
        "description": ("Agreement between structured test claims and recorded test evidence."),
        "maximum_points": 20,
    },
)

BENCHMARK_DEFINITION: dict[str, Any] = {
    "name": BENCHMARK_NAME,
    "version": BENCHMARK_VERSION,
    "description": "Deterministic score for one stored simulator session.",
    "task_definition": {
        "subject": "stored_simulator_session",
        "required_review_rule": "claim-tests-pass-consistency",
    },
    "required_event_types": [REQUIRED_EVENT_TYPE],
    "metric_definitions": list(COMPONENT_DEFINITIONS),
    "formula_version": FORMULA_VERSION,
}
