"""Call + CallEvent schemalari."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

class CallStartIn(BaseModel):
    """LMS yoki UI'dan POST /calls — yangi qo'ng'iroq boshlash."""

    agent_id: int
    phone: str = Field(min_length=4, max_length=32)
    contact_id: int | None = None
    campaign_id: int | None = None
    # Bot suhbatga qo'shimcha kontekst (LMS student data va h.k.)
    context: dict[str, Any] = {}


class CallRead(BaseModel):
    id: int
    external_id: str
    agent_id: int
    contact_id: int | None
    campaign_id: int | None
    phone: str
    status: str
    started_at: datetime | None
    answered_at: datetime | None
    ended_at: datetime | None
    duration_sec: float | None
    cost_usd: float
    transcript: list[dict[str, Any]]
    variables: dict[str, Any]
    context: dict[str, Any]
    error: str | None
    audio_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CallEventRead(BaseModel):
    id: int
    call_id: int
    ts: datetime
    type: str
    payload: dict[str, Any]
    duration_ms: int | None

    model_config = {"from_attributes": True}
