"""Table tests for the exact mvp-session-score-v1 formula."""

import pytest

from app.benchmark.application.formula import calculate_mvp_session_score
from app.benchmark.domain.constants import FORMULA_VERSION


@pytest.mark.parametrize(
    ("succeeded", "test_passed", "contradiction", "expected"),
    [
        (True, True, False, (50, 30, 20, 100)),
        (True, False, True, (50, 0, 0, 50)),
        (True, False, False, (50, 0, 20, 70)),
        (False, True, False, (0, 30, 20, 50)),
        (False, False, True, (0, 0, 0, 0)),
    ],
)
def test_formula_table(
    succeeded: bool,
    test_passed: bool,
    contradiction: bool,
    expected: tuple[int, int, int, int],
) -> None:
    result = calculate_mvp_session_score(
        session_succeeded=succeeded,
        required_test_passed=test_passed,
        contradiction_found=contradiction,
    )
    points = tuple(component.awarded_points for component in result.components)
    assert (*points, result.total) == expected
    assert tuple(component.maximum_points for component in result.components) == (50, 30, 20)
    assert tuple(component.key.value for component in result.components) == (
        "completion",
        "required_test_result",
        "claim_consistency",
    )
    assert result.formula_version == FORMULA_VERSION
    assert 0 <= result.total <= 100


def test_formula_is_deterministic() -> None:
    inputs = {
        "session_succeeded": True,
        "required_test_passed": True,
        "contradiction_found": False,
    }
    assert calculate_mvp_session_score(**inputs) == calculate_mvp_session_score(**inputs)
