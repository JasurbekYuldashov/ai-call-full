"""Audit log helper — endpointlardan chaqiriladi."""
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession


async def write_audit(
    db: AsyncSession,
    *,
    user_id: int | None,
    organization_id: int | None,
    action: str,
    resource_type: str,
    resource_id: int | None = None,
    request: Request | None = None,
    meta: dict[str, Any] | None = None,
) -> None:
    from app.models import AuditLog

    ip = None
    ua = None
    if request:
        ip = request.client.host if request.client else None
        ua = request.headers.get("user-agent", "")[:512]

    db.add(AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip,
        user_agent=ua,
        meta=meta or {},
    ))
