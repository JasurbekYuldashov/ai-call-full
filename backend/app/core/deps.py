"""FastAPI shared dependencies — current_user, db session, role + tenant guards."""
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_db
from .security import JWTError, decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

DbSession = Annotated[AsyncSession, Depends(get_db)]
Token = Annotated[str, Depends(oauth2_scheme)]


async def get_current_user(token: Token, db: DbSession):  # type: ignore[no-untyped-def]
    """Joriy foydalanuvchi (JWT'dan)."""
    from app.models import User

    creds_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise creds_exc
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError) as e:
        raise creds_exc from e

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise creds_exc
    return user


async def get_current_org(user=Depends(get_current_user), db: DbSession = None):  # type: ignore[no-untyped-def]
    """Joriy org (super_admin uchun None bolishi mumkin)."""
    from app.models import Organization, OrgStatus, UserRole

    if user.role == UserRole.SUPER_ADMIN.value:
        return None

    if user.organization_id is None:
        raise HTTPException(status_code=403, detail="No organization")

    org = (
        await db.execute(select(Organization).where(Organization.id == user.organization_id))
    ).scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=403, detail="Organization not found")
    if org.status == OrgStatus.SUSPENDED.value:
        raise HTTPException(status_code=403, detail="Organization suspended")
    return org


async def require_org(user=Depends(get_current_user), db: DbSession = None):  # type: ignore[no-untyped-def]
    """Org majburiy (super_admin uchun ham). Resurs CRUD-larida ishlatiladi."""
    from app.models import Organization, OrgStatus

    if user.organization_id is None:
        raise HTTPException(status_code=403, detail="No organization")
    org = (
        await db.execute(select(Organization).where(Organization.id == user.organization_id))
    ).scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=403, detail="Organization not found")
    if org.status == OrgStatus.SUSPENDED.value:
        raise HTTPException(status_code=403, detail="Organization suspended")
    return org


def require_role(*allowed: str):
    """`Depends(require_role('admin'))` — role guard."""
    async def _checker(user=Depends(get_current_user)):  # type: ignore[no-untyped-def]
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' not allowed",
            )
        return user
    return _checker


async def require_super_admin(user=Depends(get_current_user)):  # type: ignore[no-untyped-def]
    from app.models import UserRole
    if user.role != UserRole.SUPER_ADMIN.value:
        raise HTTPException(status_code=403, detail="Super admin only")
    return user


CurrentUser = Annotated[object, Depends(get_current_user)]
CurrentOrg = Annotated[object, Depends(require_org)]
