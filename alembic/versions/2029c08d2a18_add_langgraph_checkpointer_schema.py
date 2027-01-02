"""add_langgraph_checkpointer_schema

Revision ID: 2029c08d2a18
Revises:
Create Date: 2026-12-31 05:15:01.352745

"""

from collections.abc import Sequence

from alembic import op
from app.core.config import settings

# revision identifiers, used by Alembic.
revision: str = "2029c08d2a18"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {settings.langgraph_schema};")


def downgrade() -> None:
    op.execute(f"DROP SCHEMA IF EXISTS {settings.langgraph_schema} CASCADE;")
