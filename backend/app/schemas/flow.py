"""Flow schemalari (React Flow JSON)."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FlowBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    variables: dict[str, Any] = {}


class FlowCreate(FlowBase):
    pass


class FlowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    nodes: list[dict[str, Any]] | None = None
    edges: list[dict[str, Any]] | None = None
    variables: dict[str, Any] | None = None


class FlowRead(FlowBase):
    id: int
    version: int
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}
