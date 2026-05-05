"""Agent schemalari."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


PIPELINE_MODES = ("classic", "live_hybrid", "live_full_audio")


class AgentBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    system_prompt: str = ""
    greeting_text: str | None = None
    stt_config: dict[str, Any] = {}
    llm_config: dict[str, Any] = {}
    tts_config: dict[str, Any] = {}
    goodbye_keywords: list[str] = Field(
        default_factory=lambda: ["xayr", "yaxshi qoling", "salomat bo'ling"],
    )
    flow_id: int | None = None
    knowledge_base_id: int | None = None
    is_active: bool = True
    max_call_duration_sec: int = 600
    pipeline_mode: str = Field(default="classic", pattern=r"^(classic|live_hybrid|live_full_audio)$")
    live_model: str | None = None
    live_voice: str | None = None


class AgentCreate(AgentBase):
    pass


class AgentUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    system_prompt: str | None = None
    greeting_text: str | None = None
    stt_config: dict[str, Any] | None = None
    llm_config: dict[str, Any] | None = None
    tts_config: dict[str, Any] | None = None
    goodbye_keywords: list[str] | None = None
    flow_id: int | None = None
    knowledge_base_id: int | None = None
    is_active: bool | None = None
    max_call_duration_sec: int | None = None
    pipeline_mode: str | None = Field(default=None, pattern=r"^(classic|live_hybrid|live_full_audio)$")
    live_model: str | None = None
    live_voice: str | None = None


class AgentRead(AgentBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
