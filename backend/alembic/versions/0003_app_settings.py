"""app_settings singleton table

Revision ID: 0003_app_settings
Revises: 0002_agent_pipeline_mode
Create Date: 2026-05-05
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_app_settings"
down_revision: Union[str, None] = "0002_agent_pipeline_mode"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "app_settings",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("yandex_tts_voice", sa.String(64), nullable=False, server_default="yulduz"),
        sa.Column("yandex_tts_role", sa.String(64), nullable=False, server_default="friendly"),
        sa.Column("yandex_tts_speed", sa.Float(), nullable=False, server_default="1.3"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    # Singleton row (id=1)
    op.execute(
        "INSERT INTO app_settings (id, yandex_tts_voice, yandex_tts_role, yandex_tts_speed) "
        "VALUES (1, 'yulduz', 'friendly', 1.3)",
    )


def downgrade() -> None:
    op.drop_table("app_settings")
