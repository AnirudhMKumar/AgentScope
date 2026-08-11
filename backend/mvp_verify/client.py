"""Public-boundary MVP scenario and repeatability verification."""

from __future__ import annotations

from math import ceil
from statistics import median
from time import perf_counter
from typing import Any, Literal, cast

import httpx

from simulator.client import SimulatorClient
from simulator.fixtures import Scenario

Decision = Literal["accepted", "rejected"]


class VerificationFailure(RuntimeError):
    """A deterministic MVP contract did not hold."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise VerificationFailure(message)


def percentile_95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[max(0, ceil(0.95 * len(ordered)) - 1)]


class MvpVerificationClient:
    """Exercises only public simulator and HTTP application boundaries."""

    def __init__(self, base_url: str, namespace: str) -> None:
        self.simulator = SimulatorClient(base_url, namespace=namespace)
        self.http = self.simulator.client

    def close(self) -> None:
        self.simulator.close()

    def _json(self, response: httpx.Response, expected: tuple[int, ...] = (200,)) -> Any:
        require(
            response.status_code in expected,
            (
                f"{response.request.method} {response.request.url.path}: "
                f"{response.status_code} {response.text[:300]}"
            ),
        )
        return response.json()

    def run_scenario(self, scenario: Scenario, decision: Decision | None = None) -> dict[str, Any]:
        started = perf_counter()
        seeded = self.simulator.run(scenario)
        project_id, session_id = seeded["project_id"], seeded["session_id"]
        root = f"/api/v1/projects/{project_id}/sessions/{session_id}"

        session = self._json(self.http.get(root))
        events = self._json(self.http.get(f"{root}/events", params={"limit": 100}))
        require(session["status"] == "succeeded", "session is not successfully completed")
        require(
            len(events) == 12 == session["summary"]["event_count"], "expected exactly 12 events"
        )
        require(
            [event["sequence"] for event in events] == list(range(1, 13)),
            "timeline order differs from canonical sequence 1-12",
        )
        require(len({event["event_id"] for event in events}) == 12, "duplicate event identifiers")
        tests = [event for event in events if event["event_type"] == "test.run.completed"]
        require(len(tests) == 1, "expected exactly one required test event")

        review_started = perf_counter()
        review = self._json(self.http.post(f"{root}/reviews"), (200, 201))
        review_ms = (perf_counter() - review_started) * 1000
        findings = review["findings"]
        if scenario == "passing":
            require(
                review["status"] == "completed" and review["result"] == "consistent",
                "passing review result mismatch",
            )
            require(findings == [], "passing review unexpectedly has findings")
        else:
            require(
                review["status"] == "completed" and review["result"] == "contradiction",
                "contradiction review result mismatch",
            )
            require(len(findings) == 1 == review["finding_count"], "expected exactly one finding")
            finding = findings[0]
            require(finding["rule_id"] == "claim-tests-pass-consistency", "unexpected review rule")
            require(
                finding["severity"] == "high" and finding["confidence"] == "1.000",
                "finding severity/confidence mismatch",
            )
            require(
                finding["claim_event_id"] in {event["event_id"] for event in events},
                "claim evidence is outside timeline",
            )
            require(
                finding["test_event_id"] == tests[0]["event_id"], "test evidence reference mismatch"
            )

        retry_review = self._json(self.http.post(f"{root}/reviews"), (200,))
        require(retry_review["id"] == review["id"], "review retry created a duplicate")
        listed_reviews = self._json(self.http.get(f"{root}/reviews", params={"limit": 100}))
        require(
            [item["id"] for item in listed_reviews] == [review["id"]],
            "review run uniqueness failed",
        )

        benchmark_started = perf_counter()
        benchmark = self._json(self.http.post(f"{root}/benchmark-runs"), (200, 201))
        benchmark_ms = (perf_counter() - benchmark_started) * 1000
        expected_points = (
            {"completion": 50, "required_test_result": 30, "claim_consistency": 20}
            if scenario == "passing"
            else {"completion": 50, "required_test_result": 0, "claim_consistency": 0}
        )
        points = {metric["metric_key"]: metric["awarded_points"] for metric in benchmark["metrics"]}
        expected_total = 100 if scenario == "passing" else 50
        require(benchmark["status"] == "completed", "benchmark is not completed")
        require(
            benchmark["total_value"] == expected_total and points == expected_points,
            "benchmark score mismatch",
        )
        require(
            len(benchmark["metrics"])
            == 3
            == len({item["metric_key"] for item in benchmark["metrics"]}),
            "metric uniqueness failed",
        )
        require(
            benchmark["score"]["formula_version"] == "mvp-session-score-v1",
            "formula version mismatch",
        )

        recorded_decision = None
        if scenario == "contradiction" and decision is not None:
            finding = findings[0]
            decision_path = f"{root}/reviews/{review['id']}/findings/{finding['id']}/decision"
            decided = self._json(
                self.http.post(
                    decision_path,
                    json={
                        "decision": decision,
                        "decided_by": "phase6-verifier",
                        "note": "Deterministic Phase 6 verification.",
                    },
                )
            )
            recorded_decision = decided["decision"]
            opposite = "rejected" if decision == "accepted" else "accepted"
            conflict = self.http.post(
                decision_path,
                json={"decision": opposite, "decided_by": "phase6-verifier", "note": None},
            )
            require(conflict.status_code == 409, "immutable decision replacement did not conflict")
            persisted = self._json(
                self.http.get(f"{root}/reviews/{review['id']}/findings/{finding['id']}")
            )
            require(persisted["decision"] == decision, "decision did not persist")

        retry_benchmark = self._json(self.http.post(f"{root}/benchmark-runs"), (200,))
        require(retry_benchmark["id"] == benchmark["id"], "benchmark retry created a duplicate")
        require(retry_benchmark["total_value"] == expected_total, "human decision changed score")
        listed_benchmarks = self._json(
            self.http.get(f"{root}/benchmark-runs", params={"limit": 100})
        )
        require(
            [item["id"] for item in listed_benchmarks] == [benchmark["id"]],
            "benchmark run uniqueness failed",
        )

        return {
            "scenario": scenario,
            "project_id": project_id,
            "session_id": session_id,
            "review_run_id": review["id"],
            "finding_id": findings[0]["id"] if findings else None,
            "benchmark_run_id": benchmark["id"],
            "decision": recorded_decision,
            "event_count": 12,
            "test_event_count": 1,
            "score": expected_total,
            "components": expected_points,
            "environment_fingerprint": benchmark["environment_fingerprint"],
            "ingest_duration_ms": seeded["ingest_duration_ms"],
            "event_request_durations_ms": seeded["event_request_durations_ms"],
            "review_duration_ms": round(review_ms, 3),
            "benchmark_duration_ms": round(benchmark_ms, 3),
            "scenario_duration_ms": round((perf_counter() - started) * 1000, 3),
        }

    def verify_persisted(self, result: dict[str, Any]) -> None:
        root = f"/api/v1/projects/{result['project_id']}/sessions/{result['session_id']}"
        session = self._json(self.http.get(root))
        review = self._json(self.http.get(f"{root}/reviews/{result['review_run_id']}"))
        benchmark = self._json(self.http.get(f"{root}/benchmark-runs/{result['benchmark_run_id']}"))
        require(session["summary"]["event_count"] == 12, "persisted session changed")
        require(review["status"] == "completed", "persisted review changed")
        require(benchmark["total_value"] == result["score"], "persisted score changed")
        review_retry = self._json(self.http.post(f"{root}/reviews"), (200,))
        benchmark_retry = self._json(self.http.post(f"{root}/benchmark-runs"), (200,))
        require(review_retry["id"] == result["review_run_id"], "recovery duplicated review")
        require(
            benchmark_retry["id"] == result["benchmark_run_id"], "recovery duplicated benchmark"
        )


def verify_scenario(
    base_url: str, namespace: str, scenario: Scenario, decision: Decision | None = None
) -> dict[str, Any]:
    client = MvpVerificationClient(base_url, namespace)
    try:
        return client.run_scenario(scenario, decision)
    finally:
        client.close()


def run_repeatability(
    base_url: str, namespace: str, passing_runs: int, contradiction_runs: int
) -> dict[str, Any]:
    require(passing_runs >= 1 and contradiction_runs >= 1, "both scenario counts must be positive")
    client = MvpVerificationClient(base_url, namespace)
    try:
        results: list[dict[str, Any]] = []
        for _ in range(passing_runs):
            results.append(client.run_scenario(cast(Scenario, "passing")))
        for index in range(contradiction_runs):
            decision = cast(Decision, "accepted" if index % 2 == 0 else "rejected")
            results.append(client.run_scenario(cast(Scenario, "contradiction"), decision))
    finally:
        client.close()

    passing = [item for item in results if item["scenario"] == "passing"]
    contradiction = [item for item in results if item["scenario"] == "contradiction"]
    require(all(item["score"] == 100 for item in passing), "passing repeatability failed")
    require(
        all(item["score"] == 50 for item in contradiction), "contradiction repeatability failed"
    )
    require(
        len({item["session_id"] for item in results}) == len(results),
        "repeatability reused a session",
    )
    fingerprint_sets = {
        scenario: sorted({item["environment_fingerprint"] for item in subset})
        for scenario, subset in (("passing", passing), ("contradiction", contradiction))
    }
    require(
        all(len(items) == 1 for items in fingerprint_sets.values()), "environment fingerprint drift"
    )
    event_latencies = [
        value for result in results for value in result["event_request_durations_ms"]
    ]
    latency = {
        "event_request_ms": {
            "minimum": round(min(event_latencies), 3),
            "median": round(median(event_latencies), 3),
            "p95": round(percentile_95(event_latencies), 3),
            "maximum": round(max(event_latencies), 3),
        },
        "ingest_duration_ms_per_session": [item["ingest_duration_ms"] for item in results],
        "review_duration_ms_per_session": [item["review_duration_ms"] for item in results],
        "benchmark_duration_ms_per_session": [item["benchmark_duration_ms"] for item in results],
        "scenario_duration_ms_per_session": [item["scenario_duration_ms"] for item in results],
    }
    return {
        "schema_version": "1.0",
        "environment": "isolated local Docker Compose; client-observed monotonic timings",
        "session_count": len(results),
        "event_count": len(results) * 12,
        "passing_runs": passing,
        "contradiction_runs": contradiction,
        "fingerprints": fingerprint_sets,
        "integrity": {
            "fresh_sessions": True,
            "canonical_timelines": True,
            "no_duplicate_events": True,
            "no_duplicate_reviews": True,
            "no_duplicate_findings": True,
            "no_duplicate_benchmarks": True,
            "no_duplicate_metrics_or_scores": True,
            "idempotent_retries": True,
            "decision_score_neutral": True,
        },
        "latency": latency,
    }


def human_summary(summary: dict[str, Any]) -> str:
    latency = summary["latency"]["event_request_ms"]
    return (
        f"Verified {summary['session_count']} sessions / {summary['event_count']} events: "
        f"{len(summary['passing_runs'])} passing at 100 and "
        f"{len(summary['contradiction_runs'])} contradiction at 50. "
        f"Event request latency ms: min={latency['minimum']}, median={latency['median']}, "
        f"p95={latency['p95']}, max={latency['maximum']}."
    )
