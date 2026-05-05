"""Campaign — agent + contact_list → bot batchli qo'ng'iroq qiladi."""
import enum
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

from .base import TimestampMixin


class CampaignStatus(str, enum.Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Campaign(Base, TimestampMixin):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    agent_id: Mapped[int] = mapped_column(
        ForeignKey("agents.id", ondelete="RESTRICT"), nullable=False,
    )
    contact_list_id: Mapped[int] = mapped_column(
        ForeignKey("contact_lists.id", ondelete="RESTRICT"), nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(32), default=CampaignStatus.DRAFT.value, nullable=False,
    )
    parallel_limit: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    retry_max: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    retry_delay_min: Mapped[int] = mapped_column(Integer, default=30, nullable=False)

    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    schedule_window: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
