"""agent pipeline_mode + live model fields

Revision ID: 0002_agent_pipeline_mode
Revises: 0001_initial
Create Date: 2026-05-05
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_agent_pipeline_mode"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "agents",
        sa.Column("pipeline_mode", sa.String(32), nullable=False, server_default="classic"),
    )
    op.add_column("agents", sa.Column("live_model", sa.String(128)))
    op.add_column("agents", sa.Column("live_voice", sa.String(64)))


def downgrade() -> None:
    op.drop_column("agents", "live_voice")
    op.drop_column("agents", "live_model")
    op.drop_column("agents", "pipeline_mode")
