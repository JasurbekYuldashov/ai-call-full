"""Agents CRUD — tenant-scoped."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select

from app.core.deps import DbSession, require_org
from app.models.agent import Agent
from app.schemas.agent import AgentCreate, AgentRead, AgentUpdate
from app.schemas.common import Page

router = APIRouter()


@router.get("", response_model=Page[AgentRead])
async def list_agents(
    db: DbSession,
    org=Depends(require_org),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: str | None = None,
) -> Page[AgentRead]:
    stmt = select(Agent).where(Agent.organization_id == org.id).order_by(Agent.id.desc())
    if q:
        stmt = stmt.where(Agent.name.ilike(f"%{q}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    return Page(
        items=[AgentRead.model_validate(a) for a in rows],
        total=total, page=page, page_size=page_size,
    )


@router.post("", response_model=AgentRead, status_code=201)
async def create_agent(payload: AgentCreate, db: DbSession, org=Depends(require_org)) -> AgentRead:
    agent = Agent(**payload.model_dump(), organization_id=org.id)
    db.add(agent)
    await db.flush()
    await db.refresh(agent)
    return AgentRead.model_validate(agent)


async def _get_owned(db, org_id: int, agent_id: int) -> Agent:
    agent = await db.get(Agent, agent_id)
    if not agent or agent.organization_id != org_id:
        raise HTTPException(404, "Agent not found")
    return agent


@router.get("/{agent_id}", response_model=AgentRead)
async def get_agent(agent_id: int, db: DbSession, org=Depends(require_org)) -> AgentRead:
    agent = await _get_owned(db, org.id, agent_id)
    return AgentRead.model_validate(agent)


@router.patch("/{agent_id}", response_model=AgentRead)
async def update_agent(
    agent_id: int, payload: AgentUpdate, db: DbSession, org=Depends(require_org),
) -> AgentRead:
    agent = await _get_owned(db, org.id, agent_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(agent, k, v)
    await db.flush()
    await db.refresh(agent)
    return AgentRead.model_validate(agent)


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(agent_id: int, db: DbSession, org=Depends(require_org)) -> None:
    agent = await _get_owned(db, org.id, agent_id)
    await db.delete(agent)
