"""Contact + ContactList schemalari."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ContactBase(BaseModel):
    full_name: str | None = None
    phone: str = Field(min_length=4, max_length=32)
    email: str | None = None
    notes: str | None = None
    custom_data: dict[str, Any] = {}
    tags: list[str] = []


class ContactCreate(ContactBase):
    pass


class ContactUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    notes: str | None = None
    custom_data: dict[str, Any] | None = None
    tags: list[str] | None = None


class ContactRead(ContactBase):
    id: int
    created_at: datetime
    model_config = {"from_attributes": True}


class ContactListCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    contact_ids: list[int] = []


class ContactListRead(BaseModel):
    id: int
    name: str
    description: str | None
    contact_count: int
    created_at: datetime
    model_config = {"from_attributes": True}
