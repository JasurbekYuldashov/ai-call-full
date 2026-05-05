"""Providers CRUD (STT/LLM/TTS sozlamalari). Tenant-scoped."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.core.deps import DbSession, require_org
from app.models.provider import Provider
from app.schemas.provider import ProviderCreate, ProviderRead, ProviderUpdate

router = APIRouter()


@router.get("", response_model=list[ProviderRead])
async def list_providers(
    db: DbSession,
    org=Depends(require_org),
    type: str | None = None,
) -> list[ProviderRead]:
    stmt = select(Provider).where(Provider.organization_id == org.id).order_by(Provider.type, Provider.id)
    if type:
        stmt = stmt.where(Provider.type == type)
    rows = (await db.execute(stmt)).scalars().all()
    return [ProviderRead.model_validate(p) for p in rows]


@router.post("", response_model=ProviderRead, status_code=201)
async def create_provider(
    payload: ProviderCreate, db: DbSession, org=Depends(require_org),
) -> ProviderRead:
    p = Provider(**payload.model_dump(), organization_id=org.id)
    db.add(p)
    await db.flush()
    await db.refresh(p)
    return ProviderRead.model_validate(p)


@router.patch("/{provider_id}", response_model=ProviderRead)
async def update_provider(
    provider_id: int, payload: ProviderUpdate, db: DbSession, org=Depends(require_org),
) -> ProviderRead:
    p = await db.get(Provider, provider_id)
    if not p or p.organization_id != org.id:
        raise HTTPException(404, "Provider not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    await db.flush()
    await db.refresh(p)
    return ProviderRead.model_validate(p)


@router.delete("/{provider_id}", status_code=204)
async def delete_provider(provider_id: int, db: DbSession, org=Depends(require_org)) -> None:
    p = await db.get(Provider, provider_id)
    if not p or p.organization_id != org.id:
        raise HTTPException(404, "Provider not found")
    await db.delete(p)
