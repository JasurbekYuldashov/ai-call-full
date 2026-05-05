"""Organization — tenant root. Har user/resurs shu org-ga tegishli."""
import enum

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from app.core.db import Base

from .base import TimestampMixin


class OrgStatus(str, enum.Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    PENDING = "pending"


class Organization(Base, TimestampMixin):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    locale: Mapped[str] = mapped_column(String(8), default="uz", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=OrgStatus.PENDING.value, nullable=False, index=True,
    )
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suspended_reason: Mapped[str | None] = mapped_column(String(512))
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
