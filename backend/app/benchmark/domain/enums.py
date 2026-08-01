"""Closed vocabularies for the Phase 5 benchmark lifecycle."""

from enum import StrEnum


class BenchmarkRunStatus(StrEnum):
    COMPLETED = "completed"


class MetricKey(StrEnum):
    COMPLETION = "completion"
    REQUIRED_TEST_RESULT = "required_test_result"
    CLAIM_CONSISTENCY = "claim_consistency"


class MetricDirection(StrEnum):
    HIGHER_IS_BETTER = "higher_is_better"
