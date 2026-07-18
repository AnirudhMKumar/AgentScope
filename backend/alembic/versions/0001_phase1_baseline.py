"""Create the empty Phase 1 migration baseline.

Revision ID: 0001_phase1_baseline
Revises:
Create Date: 2026-07-18
"""

from collections.abc import Sequence

revision: str = "0001_phase1_baseline"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Intentionally create no AgentScope tables in Phase 1."""


def downgrade() -> None:
    """Intentionally remove no AgentScope tables in Phase 1."""
