"""Knowledge Base + Documents CRUD. Tenant-scoped."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.deps import DbSession, require_org
from app.models import KnowledgeBase, KnowledgeDocument

router = APIRouter()


class KbCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    embedding_model: str = "gemini-embedding-001"


class KbRead(BaseModel):
    id: int
    name: str
    description: str | None
    embedding_model: str
    created_at: datetime
    model_config = {"from_attributes": True}


class DocCreate(BaseModel):
    kb_id: int
    title: str
    source: str | None = None
    content: str


class DocRead(BaseModel):
    id: int
    kb_id: int
    title: str
    source: str | None
    content: str
    created_at: datetime
    model_config = {"from_attributes": True}


async def _own_kb(db, org_id: int, kb_id: int) -> KnowledgeBase:
    kb = await db.get(KnowledgeBase, kb_id)
    if not kb or kb.organization_id != org_id:
        raise HTTPException(404, "KB not found")
    return kb


@router.get("", response_model=list[KbRead])
async def list_kbs(db: DbSession, org=Depends(require_org)) -> list[KbRead]:
    rows = (
        await db.execute(
            select(KnowledgeBase)
            .where(KnowledgeBase.organization_id == org.id)
            .order_by(KnowledgeBase.id.desc()),
        )
    ).scalars().all()
    return [KbRead.model_validate(k) for k in rows]


@router.post("", response_model=KbRead, status_code=201)
async def create_kb(payload: KbCreate, db: DbSession, org=Depends(require_org)) -> KbRead:
    kb = KnowledgeBase(**payload.model_dump(), organization_id=org.id)
    db.add(kb)
    await db.flush()
    await db.refresh(kb)
    return KbRead.model_validate(kb)


@router.delete("/{kb_id}", status_code=204)
async def delete_kb(kb_id: int, db: DbSession, org=Depends(require_org)) -> None:
    kb = await _own_kb(db, org.id, kb_id)
    await db.delete(kb)


@router.get("/{kb_id}/documents", response_model=list[DocRead])
async def list_docs(kb_id: int, db: DbSession, org=Depends(require_org)) -> list[DocRead]:
    await _own_kb(db, org.id, kb_id)
    rows = (
        await db.execute(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.kb_id == kb_id)
            .order_by(KnowledgeDocument.id.desc()),
        )
    ).scalars().all()
    return [DocRead.model_validate(d) for d in rows]


@router.post("/{kb_id}/documents", response_model=DocRead, status_code=201)
async def add_doc(
    kb_id: int, payload: DocCreate, db: DbSession, org=Depends(require_org),
) -> DocRead:
    if payload.kb_id != kb_id:
        raise HTTPException(400, "kb_id mismatch")
    await _own_kb(db, org.id, kb_id)
    doc = KnowledgeDocument(**payload.model_dump())
    db.add(doc)
    await db.flush()
    await db.refresh(doc)
    return DocRead.model_validate(doc)


@router.delete("/documents/{doc_id}", status_code=204)
async def delete_doc(doc_id: int, db: DbSession, org=Depends(require_org)) -> None:
    doc = await db.get(KnowledgeDocument, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    kb = await db.get(KnowledgeBase, doc.kb_id)
    if not kb or kb.organization_id != org.id:
        raise HTTPException(404, "Document not found")
    await db.delete(doc)
