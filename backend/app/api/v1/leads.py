"""Public leads endpoint — landing contact form. Rate-limited per IP."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select

from app.core.deps import DbSession
from app.models.lead import Lead

router = APIRouter()

_RATE_WINDOW_MIN = 5
_RATE_LIMIT = 3


class LeadIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=64)
    company: str | None = Field(default=None, max_length=255)
    size: str | None = Field(default=None, max_length=32)
    message: str | None = Field(default=None, max_length=4000)
    source: str | None = Field(default="landing", max_length=64)


class LeadOut(BaseModel):
    id: int
    message: str = "Thanks"


@router.post("", response_model=LeadOut, status_code=201)
async def submit_lead(payload: LeadIn, request: Request, db: DbSession) -> LeadOut:
    ip = request.client.host if request.client else None
    if ip:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=_RATE_WINDOW_MIN)
        recent = (
            await db.execute(
                select(func.count(Lead.id))
                .where(Lead.ip_address == ip)
                .where(Lead.created_at >= cutoff),
            )
        ).scalar_one()
        if recent >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="Too many requests, please slow down")

    lead = Lead(**payload.model_dump(), ip_address=ip)
    db.add(lead)
    await db.flush()
    return LeadOut(id=lead.id)
