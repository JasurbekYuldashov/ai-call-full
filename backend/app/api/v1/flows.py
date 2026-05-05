"""Flows CRUD. Tenant-scoped."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.core.deps import DbSession, require_org
from app.models.flow import Flow
from app.schemas.flow import FlowCreate, FlowRead, FlowUpdate

router = APIRouter()


@router.get("", response_model=list[FlowRead])
async def list_flows(db: DbSession, org=Depends(require_org)) -> list[FlowRead]:
    rows = (
        await db.execute(
            select(Flow).where(Flow.organization_id == org.id).order_by(Flow.id.desc()),
        )
    ).scalars().all()
    return [FlowRead.model_validate(f) for f in rows]


@router.post("", response_model=FlowRead, status_code=201)
async def create_flow(payload: FlowCreate, db: DbSession, org=Depends(require_org)) -> FlowRead:
    flow = Flow(**payload.model_dump(), organization_id=org.id)
    db.add(flow)
    await db.flush()
    await db.refresh(flow)
    return FlowRead.model_validate(flow)


@router.get("/{flow_id}", response_model=FlowRead)
async def get_flow(flow_id: int, db: DbSession, org=Depends(require_org)) -> FlowRead:
    flow = await db.get(Flow, flow_id)
    if not flow or flow.organization_id != org.id:
        raise HTTPException(404, "Flow not found")
    return FlowRead.model_validate(flow)


@router.patch("/{flow_id}", response_model=FlowRead)
async def update_flow(
    flow_id: int, payload: FlowUpdate, db: DbSession, org=Depends(require_org),
) -> FlowRead:
    flow = await db.get(Flow, flow_id)
    if not flow or flow.organization_id != org.id:
        raise HTTPException(404, "Flow not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(flow, k, v)
    flow.version += 1
    await db.flush()
    await db.refresh(flow)
    return FlowRead.model_validate(flow)


@router.delete("/{flow_id}", status_code=204)
async def delete_flow(flow_id: int, db: DbSession, org=Depends(require_org)) -> None:
    flow = await db.get(Flow, flow_id)
    if not flow or flow.organization_id != org.id:
        raise HTTPException(404, "Flow not found")
    await db.delete(flow)
