"""Agent — bot konfiguratsiyasi (prompt, voice, model, flow, pipeline mode)."""
import enum
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

from .base import TimestampMixin


class PipelineMode(str, enum.Enum):
    """Pipeline tartibi:
    - classic: STT (Koyiljon) → LLM (Gemini text) → TTS (Yandex). Past xarajat, ozbek talaffuz mukammal.
    - live_hybrid: Gemini Live (audio→text) → Yandex TTS. Realtime STT+LLM, lekin ozbek ovoz sifati Yandex.
    - live_full_audio: Gemini Live (audio→audio). Eng past latency, lekin ozbek talaffuzi nochor.
    """
    CLASSIC = "classic"
    LIVE_HYBRID = "live_hybrid"
    LIVE_FULL_AUDIO = "live_full_audio"


class Agent(Base, TimestampMixin):
    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    # Suhbat persona
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # AI provayder sozlamalari (provider modelida saqlangan presetlar yoki inline override)
    stt_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    llm_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    tts_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    # Greeting (cached audio uchun)
    greeting_text: Mapped[str | None] = mapped_column(Text)

    # end_call detection
    goodbye_keywords: Mapped[list[str]] = mapped_column(
        JSON, default=lambda: ["xayr", "yaxshi qoling", "salomat bo'ling"], nullable=False,
    )

    # Flow bog'lash (ixtiyoriy — agar bo'sh bo'lsa, plain LLM mode)
    flow_id: Mapped[int | None] = mapped_column(ForeignKey("flows.id", ondelete="SET NULL"))
    flow: Mapped["Flow | None"] = relationship(back_populates="agents", lazy="joined")  # noqa: F821

    # Knowledge base (RAG)
    knowledge_base_id: Mapped[int | None] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="SET NULL"),
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    max_call_duration_sec: Mapped[int] = mapped_column(Integer, default=600, nullable=False)

    # Pipeline tanlash (panel-dan boshqariladi)
    pipeline_mode: Mapped[str] = mapped_column(
        String(32), default=PipelineMode.CLASSIC.value, nullable=False,
    )
    live_model: Mapped[str | None] = mapped_column(String(128))  # gemini Live model
    live_voice: Mapped[str | None] = mapped_column(String(64))   # full_audio uchun voice (Aoede, Charon, ...)
