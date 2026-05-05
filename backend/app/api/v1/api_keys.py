"""API Keys CRUD — tashqi tizimlar. Tenant-scoped."""
import secrets
from datetime import datetime
from hashlib import sha256

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.deps import DbSession, require_org
from app.models import ApiKey

router = APIRouter()


class KeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    scopes: list[str] = Field(default_factory=list)


class KeyRead(BaseModel):
    id: int
    name: str
    key_prefix: str
    scopes: list[str]
    is_active: bool
    last_used_at: datetime | None
    created_at: datetime
    model_config = {"from_attributes": True}


class KeyCreated(KeyRead):
    plaintext: str


def _generate() -> tuple[str, str, str]:
    raw = "aic_" + secrets.token_urlsafe(32)
    h = sha256(raw.encode()).hexdigest()
    return raw, h, raw[:12]


@router.get("", response_model=list[KeyRead])
async def list_keys(db: DbSession, org=Depends(require_org)) -> list[KeyRead]:
    rows = (
        await db.execute(
            select(ApiKey).where(ApiKey.organization_id == org.id).order_by(ApiKey.id.desc()),
        )
    ).scalars().all()
    return [KeyRead.model_validate(k) for k in rows]


@router.post("", response_model=KeyCreated, status_code=201)
async def create_key(payload: KeyCreate, db: DbSession, org=Depends(require_org)) -> KeyCreated:
    raw, h, prefix = _generate()
    k = ApiKey(
        name=payload.name, key_hash=h, key_prefix=prefix, scopes=payload.scopes,
        organization_id=org.id,
    )
    db.add(k)
    await db.flush()
    await db.refresh(k)
    return KeyCreated(**KeyRead.model_validate(k).model_dump(), plaintext=raw)


@router.delete("/{key_id}", status_code=204)
async def delete_key(key_id: int, db: DbSession, org=Depends(require_org)) -> None:
    k = await db.get(ApiKey, key_id)
    if not k or k.organization_id != org.id:
        raise HTTPException(404, "API key not found")
    await db.delete(k)
