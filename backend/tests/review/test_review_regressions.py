"""Regression coverage from the independent Phase 4 audit."""

from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, insert, select
from sqlalchemy.exc import IntegrityError

from app.db.session import get_engine
from app.review.infrastructure.models import ReviewFindingModel

from .helpers import context, session_in_project

pytestmark = pytest.mark.integration


def _clone(
    source: dict[str, object],
    *,
    finding_id: UUID,
    fingerprint_seed: str,
    created_at: datetime | None = None,
    claim_event_id: UUID | None = None,
    test_event_id: UUID | None = None,
) -> dict[str, object]:
    values = dict(source)
    values.update(
        {
            "id": finding_id,
            "fingerprint": sha256(fingerprint_seed.encode()).hexdigest(),
        }
    )
    if created_at is not None:
        values["created_at"] = created_at
    if claim_event_id is not None:
        values["claim_event_id"] = claim_event_id
    if test_event_id is not None:
        values["test_event_id"] = test_event_id
    return values


@pytest.mark.anyio
async def test_finding_pagination_preserves_database_order(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await context(client, "finding-pagination")
    reviews_path = f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    run = (await client.post(reviews_path)).json()
    original_id = UUID(run["findings"][0]["id"])
    first_id = uuid4()
    second_id = uuid4()
    table = ReviewFindingModel.__table__

    with get_engine().begin() as connection:
        source = dict(
            connection.execute(select(table).where(table.c.id == original_id)).mappings().one()
        )
        connection.execute(
            insert(table),
            [
                _clone(
                    source,
                    finding_id=first_id,
                    fingerprint_seed="pagination-first",
                    created_at=datetime(2026, 1, 1, tzinfo=UTC),
                ),
                _clone(
                    source,
                    finding_id=second_id,
                    fingerprint_seed="pagination-second",
                    created_at=datetime(2026, 1, 2, tzinfo=UTC),
                ),
            ],
        )

    findings_path = f"{reviews_path}/{run['id']}/findings"
    first_page = (await client.get(findings_path, params={"limit": 2, "offset": 0})).json()
    second_page = (await client.get(findings_path, params={"limit": 2, "offset": 2})).json()

    assert [item["id"] for item in first_page] == [str(first_id), str(second_id)]
    assert [item["id"] for item in second_page] == [str(original_id)]


@pytest.mark.anyio
async def test_review_routes_reject_wrong_project_and_session_nesting(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await context(client, "nested-primary")
    other_project_id, other_session_id = await context(client, "nested-other")
    reviews_path = f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    run = (await client.post(reviews_path)).json()
    finding_id = run["findings"][0]["id"]

    wrong_paths = [
        f"/api/v1/projects/{other_project_id}/sessions/{other_session_id}/reviews/{run['id']}",
        f"/api/v1/projects/{project_id}/sessions/{other_session_id}/reviews/{run['id']}",
        (
            f"/api/v1/projects/{other_project_id}/sessions/{other_session_id}"
            f"/reviews/{run['id']}/findings/{finding_id}"
        ),
    ]
    for path in wrong_paths:
        response = await client.get(path)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "review_run_not_found"


@pytest.mark.anyio
async def test_database_enforces_same_session_evidence_and_rolls_back_rejection(
    client: AsyncClient, clean_database: None
) -> None:
    project_id, session_id = await context(client, "evidence-primary")
    other_session_id = await session_in_project(client, project_id, "evidence-other")
    reviews_path = f"/api/v1/projects/{project_id}/sessions/{session_id}/reviews"
    run = (await client.post(reviews_path)).json()
    original = run["findings"][0]
    table = ReviewFindingModel.__table__

    other_events = (
        await client.get(
            f"/api/v1/projects/{project_id}/sessions/{other_session_id}/events",
            params={"limit": 100, "offset": 0},
        )
    ).json()
    other_claim_id = UUID(
        next(event["event_id"] for event in other_events if event["event_type"] == "agent.claim")
    )
    other_test_id = UUID(
        next(
            event["event_id"]
            for event in other_events
            if event["event_type"] == "test.run.completed"
        )
    )

    with get_engine().begin() as connection:
        source = dict(
            connection.execute(select(table).where(table.c.id == UUID(original["id"])))
            .mappings()
            .one()
        )
        valid_id = uuid4()
        connection.execute(
            insert(table).values(
                **_clone(
                    source,
                    finding_id=valid_id,
                    fingerprint_seed="valid-same-session-evidence",
                )
            )
        )
        assert connection.scalar(select(func.count()).select_from(table)) == 2

    before_rejection = 2
    with pytest.raises(IntegrityError), get_engine().begin() as connection:
        connection.execute(
            insert(table).values(
                **_clone(
                    source,
                    finding_id=uuid4(),
                    fingerprint_seed="invalid-cross-session-evidence",
                    claim_event_id=other_claim_id,
                    test_event_id=other_test_id,
                )
            )
        )

    with get_engine().connect() as connection:
        assert connection.scalar(select(func.count()).select_from(table)) == before_rejection
        assert (
            connection.scalar(select(func.count()).select_from(table).where(table.c.id == valid_id))
            == 1
        )
