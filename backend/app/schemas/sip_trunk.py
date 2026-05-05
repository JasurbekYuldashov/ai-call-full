"""SipTrunk schemalari."""
from datetime import datetime

from pydantic import BaseModel, Field


class SipTrunkCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    host: str = Field(min_length=1, max_length=255)
    port: int = Field(default=5060, ge=1, le=65535)
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=255)
    transport: str = Field(default="udp", pattern=r"^(udp|tcp|tls)$")
    codec: str = Field(default="PCMA,PCMU", max_length=32)
    register_interval: int = Field(default=300, ge=30, le=3600)
    caller_id: str | None = Field(default=None, max_length=64)
    is_active: bool = True


class SipTrunkUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    host: str | None = Field(default=None, min_length=1, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = Field(default=None, min_length=1, max_length=255)
    transport: str | None = Field(default=None, pattern=r"^(udp|tcp|tls)$")
    codec: str | None = Field(default=None, max_length=32)
    register_interval: int | None = Field(default=None, ge=30, le=3600)
    caller_id: str | None = Field(default=None, max_length=64)
    is_active: bool | None = None


class SipTrunkRead(BaseModel):
    id: int
    organization_id: int
    name: str
    host: str
    port: int
    username: str
    transport: str
    codec: str
    register_interval: int
    caller_id: str | None
    is_active: bool
    last_test_at: datetime | None
    last_test_status: str
    last_test_error: str | None
    created_at: datetime
    model_config = {"from_attributes": True}


class SipTrunkTestResult(BaseModel):
    ok: bool
    message: str
    register_status: int | None = None
