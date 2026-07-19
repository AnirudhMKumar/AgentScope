"""Database-level ownership and lifecycle invariant tests."""

from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.observability.infrastructure.models import AgentModel, ProjectModel, SessionModel

pytestmark = pytest.mark.integration


def test_terminal_session_requires_ended_at(clean_database: None) -> None:
    with Session(get_engine()) as session:
        project = ProjectModel(name="Project", slug="constraint-project", description="")
        session.add(project)
        session.flush()
        agent = AgentModel(
            project_id=project.id,
            name="Agent",
            kind="simulated",
            adapter_name="test",
            adapter_version="1",
            configuration_snapshot={},
        )
        session.add(agent)
        session.flush()
        session.add(
            SessionModel(
                project_id=project.id,
                agent_id=agent.id,
                external_session_id="terminal",
                status="succeeded",
                task_name="task",
                seed=1,
                ended_at=None,
            )
        )
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()


def test_session_agent_project_ownership_is_database_enforced(clean_database: None) -> None:
    with Session(get_engine()) as session:
        first = ProjectModel(name="First", slug="first-project", description="")
        second = ProjectModel(name="Second", slug="second-project", description="")
        session.add_all([first, second])
        session.flush()
        agent = AgentModel(
            project_id=first.id,
            name="Agent",
            kind="simulated",
            adapter_name="test",
            adapter_version="1",
            configuration_snapshot={},
        )
        session.add(agent)
        session.flush()
        session.add(
            SessionModel(
                id=uuid4(),
                project_id=second.id,
                agent_id=agent.id,
                external_session_id="wrong-project",
                status="created",
                task_name="task",
                seed=1,
            )
        )
        with pytest.raises(IntegrityError):
            session.flush()
        session.rollback()
