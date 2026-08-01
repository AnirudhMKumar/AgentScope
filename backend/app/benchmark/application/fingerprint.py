"""Safe canonical environment identity for deterministic benchmark runs."""

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any


def canonical_fingerprint(value: Mapping[str, Any]) -> str:
    """Hash JSON deterministically without depending on insertion order."""
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_environment_snapshot(
    *,
    benchmark_name: str,
    benchmark_version: str,
    formula_version: str,
    event_schema_version: str,
    evaluator_version: str,
    simulator_seed: int,
    agent_adapter_name: str,
    agent_adapter_version: str,
    required_event_types: Sequence[str],
    metric_keys: Sequence[str],
) -> dict[str, Any]:
    """Build the bounded version-only input stored and hashed by Phase 5."""
    return {
        "benchmark_name": benchmark_name,
        "benchmark_version": benchmark_version,
        "formula_version": formula_version,
        "event_schema_version": event_schema_version,
        "evaluator_version": evaluator_version,
        "simulator_seed": simulator_seed,
        "agent_adapter_name": agent_adapter_name,
        "agent_adapter_version": agent_adapter_version,
        "required_event_types": list(required_event_types),
        "metric_calculation_versions": {
            metric_key: evaluator_version for metric_key in metric_keys
        },
    }
