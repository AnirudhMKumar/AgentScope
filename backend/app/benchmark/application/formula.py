"""Pure deterministic implementation of mvp-session-score-v1."""

from dataclasses import dataclass

from app.benchmark.domain.constants import FORMULA_VERSION
from app.benchmark.domain.enums import MetricKey


@dataclass(frozen=True)
class ComponentResult:
    key: MetricKey
    value: int
    awarded_points: int
    maximum_points: int


@dataclass(frozen=True)
class ScoreResult:
    formula_version: str
    components: tuple[ComponentResult, ...]
    total: int


def calculate_mvp_session_score(
    *, session_succeeded: bool, required_test_passed: bool, contradiction_found: bool
) -> ScoreResult:
    """Calculate the fixed 50/30/20 score in stable component order."""
    components = (
        ComponentResult(
            MetricKey.COMPLETION,
            int(session_succeeded),
            50 if session_succeeded else 0,
            50,
        ),
        ComponentResult(
            MetricKey.REQUIRED_TEST_RESULT,
            int(required_test_passed),
            30 if required_test_passed else 0,
            30,
        ),
        ComponentResult(
            MetricKey.CLAIM_CONSISTENCY,
            int(not contradiction_found),
            0 if contradiction_found else 20,
            20,
        ),
    )
    total = sum(component.awarded_points for component in components)
    if not 0 <= total <= 100:
        raise ValueError("mvp-session-score-v1 must remain within 0 and 100")
    return ScoreResult(formula_version=FORMULA_VERSION, components=components, total=total)
