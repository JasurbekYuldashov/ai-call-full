"""Campaigns CRUD + start/pause. Tenant-scoped."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.core.deps import DbSession, require_org
from app.models.agent import Agent
from app.models.campaign import Campaign, CampaignStatus
from app.models.contact import ContactList

router = APIRouter()


class CampaignCreate(BaseModel):
    name: str
    description: str | None = None
    agent_id: int
    contact_list_id: int
    parallel_limit: int = 3
    retry_max: int = 2


class CampaignRead(BaseModel):
    id: int
    name: str
    description: str | None
    agent_id: int
    contact_list_id: int
    status: str
    parallel_limit: int
    total: int
    completed: int
    failed: int
    started_at: datetime | None
    finished_at: datetime | None
    model_config = {"from_attributes": True}


@router.get("", response_model=list[CampaignRead])
async def list_campaigns(db: DbSession, org=Depends(require_org)) -> list[CampaignRead]:
    rows = (
        await db.execute(
            select(Campaign).where(Campaign.organization_id == org.id).order_by(Campaign.id.desc()),
        )
    ).scalars().all()
    return [CampaignRead.model_validate(c) for c in rows]


@router.post("", response_model=CampaignRead, status_code=201)
async def create_campaign(
    payload: CampaignCreate, db: DbSession, org=Depends(require_org),
) -> CampaignRead:
    agent = await db.get(Agent, payload.agent_id)
    if not agent or agent.organization_id != org.id:
        raise HTTPException(404, "Agent not found")
    lst = await db.get(ContactList, payload.contact_list_id)
    if not lst or lst.organization_id != org.id:
        raise HTTPException(404, "Contact list not found")

    c = Campaign(**payload.model_dump(), organization_id=org.id)
    db.add(c)
    await db.flush()
    await db.refresh(c)
    return CampaignRead.model_validate(c)


@router.post("/{campaign_id}/start", response_model=CampaignRead)
async def start_campaign(campaign_id: int, db: DbSession, org=Depends(require_org)) -> CampaignRead:
    c = await db.get(Campaign, campaign_id)
    if not c or c.organization_id != org.id:
        raise HTTPException(404, "Campaign not found")
    c.status = CampaignStatus.RUNNING.value
    c.started_at = datetime.utcnow()
    await db.flush()
    return CampaignRead.model_validate(c)


@router.post("/{campaign_id}/pause", response_model=CampaignRead)
async def pause_campaign(campaign_id: int, db: DbSession, org=Depends(require_org)) -> CampaignRead:
    c = await db.get(Campaign, campaign_id)
    if not c or c.organization_id != org.id:
        raise HTTPException(404, "Campaign not found")
    c.status = CampaignStatus.PAUSED.value
    await db.flush()
    await db.refresh(c)
    return CampaignRead.model_validate(c)
