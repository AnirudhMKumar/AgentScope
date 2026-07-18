"""PostgreSQL connection and session convention tests."""

import pytest
from sqlalchemy.orm import Session

from app.db.session import get_engine, verify_database_connection


@pytest.mark.integration
def test_database_connection_executes_select_one() -> None:
    with Session(get_engine()) as session:
        assert verify_database_connection(session) == 1
