"""SIP Trunks CRUD + test connection. Tenant-scoped."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.core.crypto import decrypt_secret, encrypt_secret
from app.core.deps import DbSession, require_org
from app.models.sip_trunk import SipTrunk, TrunkTestStatus
from app.schemas.sip_trunk import (
    SipTrunkCreate,
    SipTrunkRead,
    SipTrunkTestResult,
    SipTrunkUpdate,
)
from app.services.sip_test import test_sip_register

router = APIRouter()


@router.get("", response_model=list[SipTrunkRead])
async def list_trunks(db: DbSession, org=Depends(require_org)) -> list[SipTrunkRead]:
    rows = (
        await db.execute(
            select(SipTrunk).where(SipTrunk.organization_id == org.id).order_by(SipTrunk.id.desc()),
        )
    ).scalars().all()
    return [SipTrunkRead.model_validate(t) for t in rows]


@router.post("", response_model=SipTrunkRead, status_code=201)
async def create_trunk(
    payload: SipTrunkCreate, db: DbSession, org=Depends(require_org),
) -> SipTrunkRead:
    data = payload.model_dump()
    data["password_enc"] = encrypt_secret(data.pop("password"))
    trunk = SipTrunk(**data, organization_id=org.id)
    db.add(trunk)
    await db.flush()
    await db.refresh(trunk)
    return SipTrunkRead.model_validate(trunk)


async def _own(db, org_id: int, trunk_id: int) -> SipTrunk:
    t = await db.get(SipTrunk, trunk_id)
    if not t or t.organization_id != org_id:
        raise HTTPException(404, "SIP trunk not found")
    return t


@router.get("/{trunk_id}", response_model=SipTrunkRead)
async def get_trunk(trunk_id: int, db: DbSession, org=Depends(require_org)) -> SipTrunkRead:
    t = await _own(db, org.id, trunk_id)
    return SipTrunkRead.model_validate(t)


@router.patch("/{trunk_id}", response_model=SipTrunkRead)
async def update_trunk(
    trunk_id: int, payload: SipTrunkUpdate, db: DbSession, org=Depends(require_org),
) -> SipTrunkRead:
    t = await _own(db, org.id, trunk_id)
    updates = payload.model_dump(exclude_unset=True)
    if "password" in updates:
        t.password_enc = encrypt_secret(updates.pop("password"))
    for k, v in updates.items():
        setattr(t, k, v)
    await db.flush()
    await db.refresh(t)
    return SipTrunkRead.model_validate(t)


@router.delete("/{trunk_id}", status_code=204)
async def delete_trunk(trunk_id: int, db: DbSession, org=Depends(require_org)) -> None:
    t = await _own(db, org.id, trunk_id)
    await db.delete(t)


@router.post("/{trunk_id}/test", response_model=SipTrunkTestResult)
async def test_trunk(
    trunk_id: int, db: DbSession, org=Depends(require_org),
) -> SipTrunkTestResult:
    t = await _own(db, org.id, trunk_id)
    pwd = decrypt_secret(t.password_enc)
    ok, msg, code = await test_sip_register(t.host, t.port, t.username, pwd)
    t.last_test_at = datetime.now(timezone.utc)
    t.last_test_status = TrunkTestStatus.OK.value if ok else TrunkTestStatus.FAILED.value
    t.last_test_error = None if ok else msg
    await db.flush()
    return SipTrunkTestResult(ok=ok, message=msg, register_status=code)
