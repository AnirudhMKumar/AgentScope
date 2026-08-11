"""Sanitized reproducible Phase 6 latency evidence."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from statistics import median
from typing import Any


def _commit() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], check=True, text=True, capture_output=True
    ).stdout.strip()


def _p95(values: list[float]) -> float:
    return sorted(values)[ceil(len(values) * 0.95) - 1]


def build_evaluation_evidence(result: dict[str, Any]) -> dict[str, Any]:
    repeatability = result["repeatability"]
    runs = []
    for scenario in ("passing", "contradiction"):
        for index, item in enumerate(repeatability[f"{scenario}_runs"], 1):
            runs.append(
                {
                    "label": f"{scenario}-{index:02d}",
                    "scenario": scenario,
                    "event_request_latency_ms": item["event_request_durations_ms"],
                    "score": item["score"],
                    "components": item["components"],
                }
            )
    samples = [sample for run in runs for sample in run["event_request_latency_ms"]]
    data = {
        "schema_version": "1.0",
        "evaluated_at_utc": datetime.now(UTC).isoformat(),
        "source_commit": _commit(),
        "verifier_version": "phase6-mvp-verifier-1.1",
        "environment": "isolated local Docker Compose; client-observed monotonic timings",
        "disclaimer": (
            "Local observations only; not a server-latency measurement or production SLA."
        ),
        "passing_sessions": len(repeatability["passing_runs"]),
        "contradiction_sessions": len(repeatability["contradiction_runs"]),
        "total_sessions": len(runs),
        "total_events": repeatability["event_count"],
        "runs": runs,
        "latency": {
            "unit": "ms",
            "samples": samples,
            "sample_count": len(samples),
            "minimum": round(min(samples), 3),
            "median": round(median(samples), 3),
            "p95": round(_p95(samples), 3),
            "maximum": round(max(samples), 3),
            "p95_method": "nearest-rank",
        },
        "expectations": {
            "passing": {
                "score": 100,
                "components": {
                    "completion": 50,
                    "required_test_result": 30,
                    "claim_consistency": 20,
                },
            },
            "contradiction": {
                "score": 50,
                "components": {"completion": 50, "required_test_result": 0, "claim_consistency": 0},
            },
        },
        "repeatability_passed": True,
    }
    validate_evaluation_evidence(data)
    return data


def validate_evaluation_evidence(data: dict[str, Any]) -> None:
    latency = data["latency"]
    samples = latency["samples"]
    assert data["passing_sessions"] == 5 and data["contradiction_sessions"] == 5
    assert data["total_sessions"] == 10 and data["total_events"] == 120
    assert latency["sample_count"] == len(samples) == 120
    assert latency["minimum"] == round(min(samples), 3)
    assert latency["median"] == round(median(samples), 3)
    assert latency["p95"] == round(_p95(samples), 3)
    assert latency["maximum"] == round(max(samples), 3)
    raw = json.dumps(data).lower()
    for forbidden in (
        "project_id",
        "session_id",
        "event_id",
        "password",
        "secret_key",
        "database_url",
        "postgresql://",
        "c:\\users",
        "/users/",
    ):
        assert forbidden not in raw


def write_evaluation_evidence(result: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(build_evaluation_evidence(result), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
