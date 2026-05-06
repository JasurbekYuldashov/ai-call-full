"""Global app settings — singleton row, super admin tomonidan boshqariladi.

Hozircha Yandex SpeechKit (voice/role/speed) parametrlari. Kelajakda boshqa
runtime-mutable settings shu yerga qo'shiladi.
"""
from sqlalchemy import Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

from .base import TimestampMixin


class AppSetting(Base, TimestampMixin):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Yandex SpeechKit (admin panel-dan boshqariladi)
    yandex_tts_voice: Mapped[str] = mapped_column(String(64), default="yulduz", nullable=False)
    yandex_tts_role: Mapped[str] = mapped_column(String(64), default="friendly", nullable=False)
    yandex_tts_speed: Mapped[float] = mapped_column(Float, default=1.3, nullable=False)
