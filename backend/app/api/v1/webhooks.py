"""Webhooks CRUD. Tenant-scoped."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.core.deps import DbSession, require_org
from app.models.webhook import Webhook
from app.schemas.webhook import WebhookCreate, WebhookRead, WebhookUpdate

router = APIRouter()


@router.get("", response_model=list[WebhookRead])
async def list_webhooks(db: DbSession, org=Depends(require_org)) -> list[WebhookRead]:
    rows = (
        await db.execute(
            select(Webhook).where(Webhook.organization_id == org.id).order_by(Webhook.id.desc()),
        )
    ).scalars().all()
    return [WebhookRead.model_validate(w) for w in rows]


@router.post("", response_model=WebhookRead, status_code=201)
async def create_webhook(
    payload: WebhookCreate, db: DbSession, org=Depends(require_org),
) -> WebhookRead:
    w = Webhook(**payload.model_dump(mode="json"), organization_id=org.id)
    db.add(w)
    await db.flush()
    await db.refresh(w)
    return WebhookRead.model_validate(w)


@router.patch("/{webhook_id}", response_model=WebhookRead)
async def update_webhook(
    webhook_id: int, payload: WebhookUpdate, db: DbSession, org=Depends(require_org),
) -> WebhookRead:
    w = await db.get(Webhook, webhook_id)
    if not w or w.organization_id != org.id:
        raise HTTPException(404, "Webhook not found")
    for k, v in payload.model_dump(mode="json", exclude_unset=True).items():
        setattr(w, k, v)
    await db.flush()
    await db.refresh(w)
    return WebhookRead.model_validate(w)


@router.delete("/{webhook_id}", status_code=204)
async def delete_webhook(webhook_id: int, db: DbSession, org=Depends(require_org)) -> None:
    w = await db.get(Webhook, webhook_id)
    if not w or w.organization_id != org.id:
        raise HTTPException(404, "Webhook not found")
    await db.delete(w)
