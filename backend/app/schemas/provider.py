"""Provider schemalari (STT/LLM/TTS/SIP)."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.provider import ProviderType  # noqa: F401  (frontend/UI uchun ekspozitsiya)


class ProviderBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    type: str
    vendor: str
    description: str | None = None
    config: dict[str, Any] = {}
    is_default: bool = False
    is_active: bool = True


class ProviderCreate(ProviderBase):
    pass


class ProviderUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    config: dict[str, Any] | None = None
    is_default: bool | None = None
    is_active: bool | None = None


class ProviderRead(ProviderBase):
    id: int
    created_at: datetime
    model_config = {"from_attributes": True}
