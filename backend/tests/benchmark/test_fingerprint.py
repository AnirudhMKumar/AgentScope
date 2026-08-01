"""Environment fingerprint reproducibility and safe-input tests."""

from copy import deepcopy

import pytest

from app.benchmark.application.fingerprint import (
    build_environment_snapshot,
    canonical_fingerprint,
)


def snapshot(**overrides: object) -> dict:
    values = {
        "benchmark_name": "deterministic-simulator-session",
        "benchmark_version": "1.0.0",
        "formula_version": "mvp-session-score-v1",
        "event_schema_version": "1.0",
        "evaluator_version": "1.0.0",
        "simulator_seed": 20260718,
        "agent_adapter_name": "deterministic-simulator",
        "agent_adapter_version": "0.2.0",
        "required_event_types": ["test.run.completed"],
        "metric_keys": ["completion", "required_test_result", "claim_consistency"],
    }
    values.update(overrides)
    return build_environment_snapshot(**values)


def test_identical_inputs_and_different_key_order_have_identical_fingerprints() -> None:
    first = snapshot()
    reordered = dict(reversed(list(first.items())))
    reordered["metric_calculation_versions"] = dict(
        reversed(list(first["metric_calculation_versions"].items()))
    )

    assert canonical_fingerprint(first) == canonical_fingerprint(first)
    assert canonical_fingerprint(first) == canonical_fingerprint(reordered)


@pytest.mark.parametrize(
    ("field", "changed"),
    [
        ("simulator_seed", 20260719),
        ("benchmark_version", "1.0.1"),
        ("formula_version", "mvp-session-score-v2"),
        ("evaluator_version", "1.0.1"),
        ("agent_adapter_version", "0.2.1"),
    ],
)
def test_relevant_environment_changes_change_fingerprint(field: str, changed: object) -> None:
    baseline = snapshot()
    changed_snapshot = snapshot(**{field: changed})

    assert canonical_fingerprint(changed_snapshot) != canonical_fingerprint(baseline)


def test_snapshot_contains_only_approved_safe_versioned_inputs() -> None:
    value = snapshot()
    assert set(value) == {
        "benchmark_name",
        "benchmark_version",
        "formula_version",
        "event_schema_version",
        "evaluator_version",
        "simulator_seed",
        "agent_adapter_name",
        "agent_adapter_version",
        "required_event_types",
        "metric_calculation_versions",
    }
    serialized = repr(value).lower()
    for forbidden in (
        "secret",
        "password",
        "token",
        "timestamp",
        "c:\\\\",
        "/home/",
        "users\\\\",
    ):
        assert forbidden not in serialized

    mutated = deepcopy(value)
    mutated["simulator_seed"] += 1
    assert canonical_fingerprint(mutated) != canonical_fingerprint(value)
