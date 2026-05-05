"""Webhook schemalari."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class WebhookBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    url: HttpUrl
    events: list[str] = []
    headers: dict[str, str] = {}
    secret: str | None = None
    is_active: bool = True


class WebhookCreate(WebhookBase):
    pass


class WebhookUpdate(BaseModel):
    name: str | None = None
    url: HttpUrl | None = None
    events: list[str] | None = None
    headers: dict[str, str] | None = None
    secret: str | None = None
    is_active: bool | None = None


class WebhookRead(BaseModel):
    id: int
    name: str
    url: str
    events: list[str]
    headers: dict[str, Any]
    is_active: bool
    created_at: datetime
    model_config = {"from_attributes": True}
