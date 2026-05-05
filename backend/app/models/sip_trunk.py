"""SipTrunk — har org ozini SIP provider konfigi. Parol Fernet bilan shifrlangan."""
import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

from .base import TimestampMixin


class TrunkTransport(str, enum.Enum):
    UDP = "udp"
    TCP = "tcp"
    TLS = "tls"


class TrunkTestStatus(str, enum.Enum):
    UNKNOWN = "unknown"
    OK = "ok"
    FAILED = "failed"


class SipTrunk(Base, TimestampMixin):
    __tablename__ = "sip_trunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, default=5060, nullable=False)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    password_enc: Mapped[str] = mapped_column(Text, nullable=False)
    transport: Mapped[str] = mapped_column(
        String(8), default=TrunkTransport.UDP.value, nullable=False,
    )
    codec: Mapped[str] = mapped_column(String(32), default="PCMA,PCMU", nullable=False)
    register_interval: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    caller_id: Mapped[str | None] = mapped_column(String(64))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    last_test_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_test_status: Mapped[str] = mapped_column(
        String(16), default=TrunkTestStatus.UNKNOWN.value, nullable=False,
    )
    last_test_error: Mapped[str | None] = mapped_column(Text)
