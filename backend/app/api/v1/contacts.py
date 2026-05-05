"""Contacts + ContactLists CRUD + CSV import. Tenant-scoped."""
import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from sqlalchemy import func, select

from app.core.deps import DbSession, require_org
from app.models.contact import Contact, ContactList, ContactListItem
from app.schemas.common import Page
from app.schemas.contact import (
    ContactCreate,
    ContactListCreate,
    ContactListRead,
    ContactRead,
    ContactUpdate,
)

router = APIRouter()


@router.get("", response_model=Page[ContactRead])
async def list_contacts(
    db: DbSession,
    org=Depends(require_org),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    q: str | None = None,
) -> Page[ContactRead]:
    stmt = select(Contact).where(Contact.organization_id == org.id).order_by(Contact.id.desc())
    if q:
        stmt = stmt.where(Contact.full_name.ilike(f"%{q}%") | Contact.phone.ilike(f"%{q}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    return Page(
        items=[ContactRead.model_validate(c) for c in rows],
        total=total, page=page, page_size=page_size,
    )


@router.post("", response_model=ContactRead, status_code=201)
async def create_contact(payload: ContactCreate, db: DbSession, org=Depends(require_org)) -> ContactRead:
    c = Contact(**payload.model_dump(), organization_id=org.id)
    db.add(c)
    await db.flush()
    await db.refresh(c)
    return ContactRead.model_validate(c)


@router.patch("/{contact_id}", response_model=ContactRead)
async def update_contact(
    contact_id: int, payload: ContactUpdate, db: DbSession, org=Depends(require_org),
) -> ContactRead:
    c = await db.get(Contact, contact_id)
    if not c or c.organization_id != org.id:
        raise HTTPException(404, "Contact not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    await db.flush()
    await db.refresh(c)
    return ContactRead.model_validate(c)


@router.delete("/{contact_id}", status_code=204)
async def delete_contact(contact_id: int, db: DbSession, org=Depends(require_org)) -> None:
    c = await db.get(Contact, contact_id)
    if not c or c.organization_id != org.id:
        raise HTTPException(404, "Contact not found")
    await db.delete(c)


@router.post("/import-csv", response_model=dict)
async def import_csv(file: UploadFile, db: DbSession, org=Depends(require_org)) -> dict:
    raw = (await file.read()).decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    created = 0
    skipped = 0
    for row in reader:
        phone = (row.get("phone") or "").strip()
        if not phone:
            skipped += 1
            continue
        known = {"phone", "full_name", "email", "notes"}
        c = Contact(
            organization_id=org.id,
            phone=phone,
            full_name=(row.get("full_name") or None),
            email=(row.get("email") or None),
            notes=(row.get("notes") or None),
            custom_data={k: v for k, v in row.items() if k not in known and v},
        )
        db.add(c)
        created += 1
    await db.flush()
    return {"created": created, "skipped": skipped}


@router.get("/lists", response_model=list[ContactListRead])
async def list_contact_lists(db: DbSession, org=Depends(require_org)) -> list[ContactListRead]:
    rows = (
        await db.execute(
            select(
                ContactList,
                func.count(ContactListItem.contact_id).label("contact_count"),
            )
            .where(ContactList.organization_id == org.id)
            .outerjoin(ContactListItem, ContactListItem.contact_list_id == ContactList.id)
            .group_by(ContactList.id)
            .order_by(ContactList.id.desc()),
        )
    ).all()
    return [
        ContactListRead(
            id=lst.id,
            name=lst.name,
            description=lst.description,
            contact_count=cnt,
            created_at=lst.created_at,
        )
        for lst, cnt in rows
    ]


@router.post("/lists", response_model=ContactListRead, status_code=201)
async def create_contact_list(
    payload: ContactListCreate, db: DbSession, org=Depends(require_org),
) -> ContactListRead:
    lst = ContactList(name=payload.name, description=payload.description, organization_id=org.id)
    db.add(lst)
    await db.flush()
    if payload.contact_ids:
        owned_ids = (
            await db.execute(
                select(Contact.id)
                .where(Contact.id.in_(payload.contact_ids))
                .where(Contact.organization_id == org.id),
            )
        ).scalars().all()
        for cid in owned_ids:
            db.add(ContactListItem(contact_list_id=lst.id, contact_id=cid))
        await db.flush()
        contact_count = len(owned_ids)
    else:
        contact_count = 0
    return ContactListRead(
        id=lst.id, name=lst.name, description=lst.description,
        contact_count=contact_count, created_at=lst.created_at,
    )
