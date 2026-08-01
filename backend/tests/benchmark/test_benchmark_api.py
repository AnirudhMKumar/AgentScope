"""PostgreSQL-backed benchmark API and evidence tests."""

import asyncio
from uuid import uuid4

import pytest
from httpx import AsyncClient
from review.helpers import context
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.session import get_engine

from .helpers import missing_test_context, reviewed_context

pytestmark = pytest.mark.integration


def path(project_id: object, session_id: object) -> str:
    return f"/api/v1/projects/{project_id}/sessions/{session_id}/benchmark-runs"


def points(run: dict) -> dict[str, int]:
    return {metric["metric_key"]: metric["awarded_points"] for metric in run["metrics"]}


@pytest.mark.anyio
async def test_passing_score_is_explainable_idempotent_and_ordered(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id, review = await reviewed_context(client, "benchmark-passing")
    created = await client.post(path(project_id, session_id))
    assert created.status_code == 201
    run = created.json()
    assert run["total_value"] == 100
    assert points(run) == {
        "completion": 50,
        "required_test_result": 30,
        "claim_consistency": 20,
    }
    assert [metric["metric_key"] for metric in run["metrics"]] == [
        "completion",
        "required_test_result",
        "claim_consistency",
    ]
    assert run["benchmark"]["version"] == "1.0.0"
    assert run["score"]["formula_version"] == "mvp-session-score-v1"
    assert run["metrics"][1]["evidence_references"]["event_type"] == "test.run.completed"
    assert run["metrics"][2]["evidence_references"]["review_run_id"] == review["id"]
    retry = await client.post(path(project_id, session_id))
    assert retry.status_code == 200
    assert retry.json() == run
    listed = await client.get(path(project_id, session_id), params={"limit": 1, "offset": 0})
    assert listed.status_code == 200 and [item["id"] for item in listed.json()] == [run["id"]]
    assert (await client.get(f"{path(project_id, session_id)}/{run['id']}")).json() == run


@pytest.mark.parametrize("decision_value", ["accepted", "rejected"])
@pytest.mark.anyio
async def test_contradiction_and_human_decision_do_not_change_score(
    client: AsyncClient, clean_database: None, decision_value: str
) -> None:
    project_id, session_id, review = await reviewed_context(
        client, f"benchmark-contradiction-{decision_value}", "contradiction"
    )
    finding = review["findings"][0]
    decision = await client.post(
        f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews/{review['id']}"
        f"/findings/{finding['id']}/decision",
        json={"decision": decision_value, "decided_by": "benchmark-test", "note": None},
    )
    assert decision.status_code == 200
    run = (await client.post(path(project_id, session_id))).json()
    assert run["total_value"] == 50
    assert points(run) == {
        "completion": 50,
        "required_test_result": 0,
        "claim_consistency": 0,
    }
    assert run["metrics"][2]["evidence_references"]["contradiction_finding_id"] == finding["id"]


@pytest.mark.anyio
async def test_missing_test_scores_zero_without_fabricated_reference(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await missing_test_context(client, "missing-test")
    run = (await client.post(path(project_id, session_id))).json()
    assert run["total_value"] == 70
    assert points(run)["required_test_result"] == 0
    evidence = run["metrics"][1]["evidence_references"]
    assert evidence["kind"] == "missing_required_event" and evidence["event_id"] is None


@pytest.mark.anyio
async def test_terminal_and_completed_review_preconditions_are_typed(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await context(client, "benchmark-missing-review", "passing")
    missing_review = await client.post(path(project_id, session_id))
    assert missing_review.status_code == 409
    assert missing_review.json()["error"]["code"] == "benchmark_review_required"

    review = (
        await client.post(f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews")
    ).json()
    with get_engine().begin() as connection:
        connection.execute(
            text(
                "UPDATE review_runs SET status='running', result=NULL, ended_at=NULL "
                "WHERE id=:review_id"
            ),
            {"review_id": review["id"]},
        )
    incomplete_review = await client.post(path(project_id, session_id))
    assert incomplete_review.status_code == 409
    assert incomplete_review.json()["error"]["code"] == "benchmark_review_incomplete"

    project = (
        await client.post(
            "/api/v1/projects",
            json={"name": "Running", "slug": "benchmark-running", "description": ""},
        )
    ).json()
    agent = (
        await client.post(
            f"/api/v1/projects/{project['id']}/agents",
            json={
                "name": "A",
                "kind": "simulated",
                "adapter_name": "a",
                "adapter_version": "1",
                "configuration_snapshot": {},
            },
        )
    ).json()
    session = (
        await client.post(
            f"/api/v1/projects/{project['id']}/sessions",
            json={
                "agent_id": agent["id"],
                "external_session_id": "running",
                "task_name": "running",
                "seed": 1,
            },
        )
    ).json()
    running = await client.post(path(project["id"], session["id"]))
    assert running.status_code == 409
    assert running.json()["error"]["code"] == "session_not_benchmarkable"


@pytest.mark.anyio
async def test_concurrent_creation_produces_one_atomic_run(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id, _ = await reviewed_context(client, "benchmark-concurrent")
    responses = await asyncio.gather(
        client.post(path(project_id, session_id)), client.post(path(project_id, session_id))
    )
    assert sorted(response.status_code for response in responses) == [200, 201]
    runs = (await client.get(path(project_id, session_id))).json()
    assert len(runs) == 1
    with get_engine().connect() as connection:
        counts = connection.execute(
            text(
                "SELECT (SELECT count(*) FROM benchmark_runs), "
                "(SELECT count(*) FROM metrics), (SELECT count(*) FROM scores)"
            )
        ).one()
    assert tuple(counts) == (1, 3, 1)


@pytest.mark.anyio
async def test_multiple_test_events_fail_closed_without_partial_run(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id, _ = await reviewed_context(client, "benchmark-ambiguous")
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, schema_version, project_id, session_id, trace_id, span_id,
                    parent_span_id, actor_agent_id, sequence, event_type, occurred_at,
                    received_at, source, actor, status, correlation, usage, input_tokens,
                    output_tokens, cached_tokens, cost, currency, attributes, payload,
                    caused_by_event_id, content_fingerprint
                )
                SELECT :new_id, schema_version, project_id, session_id, trace_id, span_id,
                    parent_span_id, actor_agent_id, 13, event_type,
                    occurred_at + interval '1 second',
                    now(), source, actor, status, correlation, usage, input_tokens,
                    output_tokens, cached_tokens, cost, currency, attributes, payload,
                    caused_by_event_id, :fingerprint
                FROM events
                WHERE session_id = :session_id AND event_type = 'test.run.completed'
                """
            ),
            {
                "new_id": uuid4(),
                "session_id": session_id,
                "fingerprint": "b" * 64,
            },
        )
    response = await client.post(path(project_id, session_id))
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "benchmark_test_evidence_ambiguous"
    with get_engine().connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM benchmark_runs")).scalar_one() == 0


@pytest.mark.anyio
async def test_nested_ownership_validation_and_uuid_errors(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id, _ = await reviewed_context(client, "benchmark-nesting")
    run = (await client.post(path(project_id, session_id))).json()
    assert (await client.get(f"{path(uuid4(), session_id)}/{run['id']}")).status_code == 404
    assert (await client.get(f"{path(project_id, uuid4())}/{run['id']}")).status_code == 404
    malformed = await client.get(
        f"/api/v1/projects/not-a-uuid/sessions/{session_id}/benchmark-runs"
    )
    assert malformed.status_code == 422


@pytest.mark.anyio
async def test_used_benchmark_definition_is_database_immutable(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id, _ = await reviewed_context(client, "benchmark-immutable")
    await client.post(path(project_id, session_id))
    with pytest.raises(IntegrityError), get_engine().begin() as connection:
        connection.execute(
            text("UPDATE benchmarks SET description='changed' WHERE project_id=:project_id"),
            {"project_id": project_id},
        )


@pytest.mark.parametrize(
    ("session_status", "scenario", "expected_points", "expected_total"),
    [
        ("failed", "passing", (0, 30, 20), 50),
        ("failed", "contradiction", (0, 0, 0), 0),
        ("cancelled", "passing", (0, 30, 20), 50),
    ],
)
@pytest.mark.anyio
async def test_terminal_unsuccessful_statuses_score_components_independently(
    client: AsyncClient,
    clean_database: None,
    session_status: str,
    scenario: str,
    expected_points: tuple[int, int, int],
    expected_total: int,
) -> None:
    project_id, session_id, _ = await reviewed_context(
        client, f"benchmark-{session_status}-{scenario}", scenario
    )
    with get_engine().begin() as connection:
        connection.execute(
            text("UPDATE sessions SET status=:status WHERE id=:session_id"),
            {"status": session_status, "session_id": session_id},
        )

    response = await client.post(path(project_id, session_id))
    assert response.status_code == 201
    run = response.json()
    assert tuple(points(run).values()) == expected_points
    assert run["total_value"] == expected_total


@pytest.mark.anyio
async def test_claim_consistency_ignores_unrelated_review_findings(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id, review = await reviewed_context(client, "benchmark-finding-isolation")
    await reviewed_context(client, "benchmark-other-project", "contradiction")
    other_session_id = uuid4()
    other_claim_id = uuid4()
    other_test_id = uuid4()
    other_run_id = uuid4()
    old_rule_run_id = uuid4()

    with get_engine().begin() as connection:
        event_ids = connection.execute(
            text(
                "SELECT "
                "(SELECT id FROM events WHERE session_id=:session_id "
                "AND event_type='agent.claim' LIMIT 1), "
                "(SELECT id FROM events WHERE session_id=:session_id "
                "AND event_type='test.run.completed' LIMIT 1)"
            ),
            {"session_id": session_id},
        ).one()
        claim_id, test_id = event_ids
        connection.execute(
            text(
                "INSERT INTO sessions "
                "(id, project_id, agent_id, external_session_id, status, task_name, seed, "
                "started_at, ended_at) "
                "SELECT :new_id, project_id, agent_id, :external_id, status, task_name, seed, "
                "started_at, ended_at FROM sessions WHERE id=:source_id"
            ),
            {
                "new_id": other_session_id,
                "external_id": "same-project-unrelated-session",
                "source_id": session_id,
            },
        )
        copy_event = text(
            """
            INSERT INTO events (
                id, schema_version, project_id, session_id, trace_id, span_id,
                parent_span_id, actor_agent_id, sequence, event_type, occurred_at,
                received_at, source, actor, status, correlation, usage, input_tokens,
                output_tokens, cached_tokens, cost, currency, attributes, payload,
                caused_by_event_id, content_fingerprint
            )
            SELECT :new_id, schema_version, project_id, :new_session_id, NULL, NULL,
                NULL, actor_agent_id, :sequence, event_type, occurred_at,
                now(), source, actor, status, correlation, usage, input_tokens,
                output_tokens, cached_tokens, cost, currency, attributes, payload,
                NULL, :fingerprint
            FROM events
            WHERE session_id=:source_session_id AND event_type=:event_type
            LIMIT 1
            """
        )
        for new_id, sequence, event_type, fingerprint in (
            (other_test_id, 1, "test.run.completed", "4" * 64),
            (other_claim_id, 2, "agent.claim", "5" * 64),
        ):
            connection.execute(
                copy_event,
                {
                    "new_id": new_id,
                    "new_session_id": other_session_id,
                    "sequence": sequence,
                    "event_type": event_type,
                    "source_session_id": session_id,
                    "fingerprint": fingerprint,
                },
            )
        insert_run = text(
            """
            INSERT INTO review_runs (
                id, project_id, session_id, subject_kind, subject_ref, reviewer_kind,
                rule_set_version, status, result, started_at, ended_at
            )
            VALUES (
                :id, :project_id, :session_id, 'session', :subject_ref,
                'deterministic_rule', :rule_set_version, 'completed',
                'contradiction', now(), now()
            )
            """
        )
        connection.execute(
            insert_run,
            {
                "id": other_run_id,
                "project_id": project_id,
                "session_id": other_session_id,
                "subject_ref": str(other_session_id),
                "rule_set_version": "claim-tests-pass-consistency:1.0.0",
            },
        )
        connection.execute(
            insert_run,
            {
                "id": old_rule_run_id,
                "project_id": project_id,
                "session_id": session_id,
                "subject_ref": str(session_id),
                "rule_set_version": "claim-tests-pass-consistency:0.9.0",
            },
        )
        insert_finding = text(
            """
            INSERT INTO review_findings (
                id, review_run_id, project_id, session_id, finding_type, title,
                message, severity, confidence, status, rule_id, rule_version,
                evidence_snapshot, fingerprint, claim_event_id, test_event_id,
                decision, decided_by, decided_at, decision_note
            )
            VALUES (
                :id, :run_id, :project_id, :session_id, 'claim_test_contradiction',
                'Unrelated finding', 'Unrelated evidence.', 'high', 1.0, 'open',
                :rule_id, :rule_version, '{}'::jsonb, :fingerprint,
                :claim_id, :test_id, NULL, NULL, NULL, NULL
            )
            """
        )
        findings = (
            (review["id"], session_id, "other-rule", "1.0.0", claim_id, test_id, "6"),
            (
                review["id"],
                session_id,
                "claim-tests-pass-consistency",
                "9.9.9",
                claim_id,
                test_id,
                "7",
            ),
            (
                old_rule_run_id,
                session_id,
                "claim-tests-pass-consistency",
                "1.0.0",
                claim_id,
                test_id,
                "8",
            ),
            (
                other_run_id,
                other_session_id,
                "claim-tests-pass-consistency",
                "1.0.0",
                other_claim_id,
                other_test_id,
                "9",
            ),
        )
        for run_id, finding_session_id, rule_id, rule_version, claim, test, marker in findings:
            connection.execute(
                insert_finding,
                {
                    "id": uuid4(),
                    "run_id": run_id,
                    "project_id": project_id,
                    "session_id": finding_session_id,
                    "rule_id": rule_id,
                    "rule_version": rule_version,
                    "fingerprint": marker * 64,
                    "claim_id": claim,
                    "test_id": test,
                },
            )

    response = await client.post(path(project_id, session_id))
    assert response.status_code == 201
    run = response.json()
    assert points(run)["claim_consistency"] == 20
    assert run["total_value"] == 100


@pytest.mark.anyio
async def test_malformed_stored_test_evidence_fails_closed_atomically(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id, _ = await reviewed_context(client, "benchmark-malformed-test")
    with get_engine().begin() as connection:
        connection.execute(
            text(
                "UPDATE events SET payload = payload - 'failed_count' "
                "WHERE session_id=:session_id AND event_type='test.run.completed'"
            ),
            {"session_id": session_id},
        )

    response = await client.post(path(project_id, session_id))
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "benchmark_test_evidence_malformed"
    with get_engine().connect() as connection:
        counts = connection.execute(
            text(
                "SELECT (SELECT count(*) FROM benchmark_runs), "
                "(SELECT count(*) FROM metrics), (SELECT count(*) FROM scores)"
            )
        ).one()
    assert tuple(counts) == (0, 0, 0)
