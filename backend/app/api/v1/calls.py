"""Calls — boshlash, royxat, status, transcript. Tenant-scoped."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select

from app.core.deps import DbSession, require_org
from app.models.agent import Agent
from app.models.call import Call, CallEvent, CallStatus
from app.schemas.call import CallEventRead, CallRead, CallStartIn
from app.schemas.common import Page
from app.services import emit_event, enqueue_call

router = APIRouter()


@router.post("", response_model=CallRead, status_code=202)
async def start_call(payload: CallStartIn, db: DbSession, org=Depends(require_org)) -> CallRead:
    """Yangi qongiroq queue-ga qoshish."""
    agent = await db.get(Agent, payload.agent_id)
    if not agent or agent.organization_id != org.id:
        raise HTTPException(404, "Agent not found")

    call = Call(
        organization_id=org.id,
        external_id=uuid.uuid4().hex[:16],
        agent_id=payload.agent_id,
        contact_id=payload.contact_id,
        campaign_id=payload.campaign_id,
        phone=payload.phone,
        status=CallStatus.QUEUED.value,
        context=payload.context,
    )
    db.add(call)
    await db.flush()
    await db.commit()
    await enqueue_call(call.id)
    await emit_event("call.queued", {
        "call_id": call.id, "external_id": call.external_id, "phone": call.phone,
        "agent_id": call.agent_id, "campaign_id": call.campaign_id,
        "organization_id": org.id,
    })
    return CallRead.model_validate(call)


@router.get("", response_model=Page[CallRead])
async def list_calls(
    db: DbSession,
    org=Depends(require_org),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    agent_id: int | None = None,
    campaign_id: int | None = None,
    status: str | None = None,
) -> Page[CallRead]:
    stmt = select(Call).where(Call.organization_id == org.id).order_by(Call.id.desc())
    if agent_id:
        stmt = stmt.where(Call.agent_id == agent_id)
    if campaign_id:
        stmt = stmt.where(Call.campaign_id == campaign_id)
    if status:
        stmt = stmt.where(Call.status == status)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    return Page(
        items=[CallRead.model_validate(c) for c in rows],
        total=total, page=page, page_size=page_size,
    )


@router.get("/{call_id}", response_model=CallRead)
async def get_call(call_id: int, db: DbSession, org=Depends(require_org)) -> CallRead:
    call = await db.get(Call, call_id)
    if not call or call.organization_id != org.id:
        raise HTTPException(404, "Call not found")
    return CallRead.model_validate(call)


@router.get("/{call_id}/events", response_model=list[CallEventRead])
async def call_events(call_id: int, db: DbSession, org=Depends(require_org)) -> list[CallEventRead]:
    call = await db.get(Call, call_id)
    if not call or call.organization_id != org.id:
        raise HTTPException(404, "Call not found")
    rows = (
        await db.execute(
            select(CallEvent).where(CallEvent.call_id == call_id).order_by(CallEvent.id),
        )
    ).scalars().all()
    return [CallEventRead.model_validate(e) for e in rows]
