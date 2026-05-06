"""Super admin endpoints — global users/orgs/errors/audit/stats."""
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from app.core.app_settings import reload_settings
from app.core.deps import DbSession, require_super_admin
from app.models import (
    AppSetting,
    AuditLog,
    Call,
    ErrorLog,
    Organization,
    OrgStatus,
    User,
    UserRole,
)
from app.schemas.common import Page

router = APIRouter(dependencies=[Depends(require_super_admin)])


class AdminUserRead(BaseModel):
    id: int
    email: str
    full_name: str | None
    role: str
    is_active: bool
    is_email_verified: bool
    organization_id: int | None
    organization_name: str | None
    created_at: datetime
    last_login_at: datetime | None
    model_config = {"from_attributes": True}


class AdminOrgRead(BaseModel):
    id: int
    name: str
    slug: str
    locale: str
    status: str
    is_email_verified: bool
    suspended_at: datetime | None
    suspended_reason: str | None
    user_count: int
    call_count: int
    created_at: datetime


class ErrorLogRead(BaseModel):
    id: int
    organization_id: int | None
    user_id: int | None
    level: str
    source: str
    message: str
    stack_trace: str | None
    request_id: str | None
    request_path: str | None
    request_method: str | None
    extra: dict[str, Any]
    created_at: datetime
    model_config = {"from_attributes": True}


class AuditLogRead(BaseModel):
    id: int
    organization_id: int | None
    user_id: int | None
    action: str
    resource_type: str
    resource_id: int | None
    ip_address: str | None
    meta: dict[str, Any]
    created_at: datetime
    model_config = {"from_attributes": True}


class AdminStats(BaseModel):
    organizations_total: int
    organizations_active: int
    users_total: int
    calls_total: int
    errors_24h: int


class OrgStatusUpdate(BaseModel):
    status: str
    reason: str | None = None


class UserStatusUpdate(BaseModel):
    is_active: bool


class AppSettingsRead(BaseModel):
    yandex_tts_voice: str
    yandex_tts_role: str
    yandex_tts_speed: float


class AppSettingsUpdate(BaseModel):
    yandex_tts_voice: str | None = None
    yandex_tts_role: str | None = None
    yandex_tts_speed: float | None = None


@router.get("/stats", response_model=AdminStats)
async def stats(db: DbSession) -> AdminStats:
    org_total = (await db.execute(select(func.count(Organization.id)))).scalar_one()
    org_active = (
        await db.execute(
            select(func.count(Organization.id)).where(Organization.status == OrgStatus.ACTIVE.value),
        )
    ).scalar_one()
    user_total = (await db.execute(select(func.count(User.id)))).scalar_one()
    call_total = (await db.execute(select(func.count(Call.id)))).scalar_one()
    from datetime import timedelta, timezone
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    err_24h = (
        await db.execute(
            select(func.count(ErrorLog.id))
            .where(ErrorLog.created_at >= cutoff)
            .where(ErrorLog.level.in_(["error", "critical"])),
        )
    ).scalar_one()
    return AdminStats(
        organizations_total=org_total,
        organizations_active=org_active,
        users_total=user_total,
        calls_total=call_total,
        errors_24h=err_24h,
    )


@router.get("/users", response_model=Page[AdminUserRead])
async def list_users(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    q: str | None = None,
    role: str | None = None,
) -> Page[AdminUserRead]:
    stmt = select(User, Organization.name).outerjoin(
        Organization, Organization.id == User.organization_id,
    ).order_by(User.id.desc())
    if q:
        stmt = stmt.where(User.email.ilike(f"%{q}%"))
    if role:
        stmt = stmt.where(User.role == role)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    ).all()
    items = [
        AdminUserRead(
            id=u.id, email=u.email, full_name=u.full_name, role=u.role,
            is_active=u.is_active, is_email_verified=u.is_email_verified,
            organization_id=u.organization_id, organization_name=org_name,
            created_at=u.created_at, last_login_at=u.last_login_at,
        )
        for u, org_name in rows
    ]
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.patch("/users/{user_id}", response_model=AdminUserRead)
async def update_user_status(
    user_id: int, payload: UserStatusUpdate, db: DbSession,
) -> AdminUserRead:
    u = await db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")
    u.is_active = payload.is_active
    await db.flush()
    org_name = None
    if u.organization_id:
        org = await db.get(Organization, u.organization_id)
        if org:
            org_name = org.name
    return AdminUserRead(
        id=u.id, email=u.email, full_name=u.full_name, role=u.role,
        is_active=u.is_active, is_email_verified=u.is_email_verified,
        organization_id=u.organization_id, organization_name=org_name,
        created_at=u.created_at, last_login_at=u.last_login_at,
    )


@router.get("/organizations", response_model=Page[AdminOrgRead])
async def list_orgs(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    q: str | None = None,
    status: str | None = None,
) -> Page[AdminOrgRead]:
    stmt = (
        select(
            Organization,
            func.count(User.id.distinct()).label("user_count"),
            func.count(Call.id.distinct()).label("call_count"),
        )
        .outerjoin(User, User.organization_id == Organization.id)
        .outerjoin(Call, Call.organization_id == Organization.id)
        .group_by(Organization.id)
        .order_by(Organization.id.desc())
    )
    if q:
        stmt = stmt.where(Organization.name.ilike(f"%{q}%") | Organization.slug.ilike(f"%{q}%"))
    if status:
        stmt = stmt.where(Organization.status == status)
    total = (
        await db.execute(select(func.count(Organization.id)))
    ).scalar_one()
    rows = (
        await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    ).all()
    items = [
        AdminOrgRead(
            id=o.id, name=o.name, slug=o.slug, locale=o.locale,
            status=o.status, is_email_verified=o.is_email_verified,
            suspended_at=o.suspended_at, suspended_reason=o.suspended_reason,
            user_count=uc, call_count=cc,
            created_at=o.created_at,
        )
        for o, uc, cc in rows
    ]
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.patch("/organizations/{org_id}", response_model=AdminOrgRead)
async def update_org_status(
    org_id: int, payload: OrgStatusUpdate, db: DbSession,
) -> AdminOrgRead:
    o = await db.get(Organization, org_id)
    if not o:
        raise HTTPException(404, "Org not found")
    o.status = payload.status
    if payload.status == OrgStatus.SUSPENDED.value:
        o.suspended_at = datetime.utcnow()
        o.suspended_reason = payload.reason
    else:
        o.suspended_at = None
        o.suspended_reason = None
    await db.flush()
    uc = (
        await db.execute(select(func.count(User.id)).where(User.organization_id == o.id))
    ).scalar_one()
    cc = (
        await db.execute(select(func.count(Call.id)).where(Call.organization_id == o.id))
    ).scalar_one()
    return AdminOrgRead(
        id=o.id, name=o.name, slug=o.slug, locale=o.locale,
        status=o.status, is_email_verified=o.is_email_verified,
        suspended_at=o.suspended_at, suspended_reason=o.suspended_reason,
        user_count=uc, call_count=cc, created_at=o.created_at,
    )


@router.get("/errors", response_model=Page[ErrorLogRead])
async def list_errors(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    level: str | None = None,
    source: str | None = None,
    organization_id: int | None = None,
) -> Page[ErrorLogRead]:
    stmt = select(ErrorLog).order_by(ErrorLog.id.desc())
    if level:
        stmt = stmt.where(ErrorLog.level == level)
    if source:
        stmt = stmt.where(ErrorLog.source == source)
    if organization_id:
        stmt = stmt.where(ErrorLog.organization_id == organization_id)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    return Page(
        items=[ErrorLogRead.model_validate(e) for e in rows],
        total=total, page=page, page_size=page_size,
    )


async def _get_or_create_settings(db) -> AppSetting:
    s = await db.get(AppSetting, 1)
    if not s:
        s = AppSetting(id=1, yandex_tts_voice="yulduz", yandex_tts_role="friendly", yandex_tts_speed=1.3)
        db.add(s)
        await db.flush()
    return s


@router.get("/settings", response_model=AppSettingsRead)
async def get_app_settings(db: DbSession) -> AppSettingsRead:
    s = await _get_or_create_settings(db)
    return AppSettingsRead(
        yandex_tts_voice=s.yandex_tts_voice,
        yandex_tts_role=s.yandex_tts_role,
        yandex_tts_speed=s.yandex_tts_speed,
    )


@router.patch("/settings", response_model=AppSettingsRead)
async def update_app_settings(payload: AppSettingsUpdate, db: DbSession) -> AppSettingsRead:
    s = await _get_or_create_settings(db)
    if payload.yandex_tts_voice is not None:
        s.yandex_tts_voice = payload.yandex_tts_voice
    if payload.yandex_tts_role is not None:
        s.yandex_tts_role = payload.yandex_tts_role
    if payload.yandex_tts_speed is not None:
        if not (0.1 <= payload.yandex_tts_speed <= 3.0):
            raise HTTPException(400, "speed 0.1..3.0 oraliqda bo'lsin")
        s.yandex_tts_speed = payload.yandex_tts_speed
    await db.flush()
    reload_settings()  # in-process cache-ni darhol invalidate qil
    return AppSettingsRead(
        yandex_tts_voice=s.yandex_tts_voice,
        yandex_tts_role=s.yandex_tts_role,
        yandex_tts_speed=s.yandex_tts_speed,
    )


@router.get("/audit", response_model=Page[AuditLogRead])
async def list_audit(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    organization_id: int | None = None,
    user_id: int | None = None,
    action: str | None = None,
) -> Page[AuditLogRead]:
    stmt = select(AuditLog).order_by(AuditLog.id.desc())
    if organization_id:
        stmt = stmt.where(AuditLog.organization_id == organization_id)
    if user_id:
        stmt = stmt.where(AuditLog.user_id == user_id)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    return Page(
        items=[AuditLogRead.model_validate(a) for a in rows],
        total=total, page=page, page_size=page_size,
    )
