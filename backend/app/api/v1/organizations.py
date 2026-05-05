"""Organization self-management — owner/admin uchun."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.deps import DbSession, require_org, require_role
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.schemas.auth import OrganizationOut

router = APIRouter()


class OrgUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    locale: str | None = Field(default=None, pattern=r"^(uz|ru|en)$")


class TeamMemberRead(BaseModel):
    id: int
    email: str
    full_name: str | None
    role: str
    is_active: bool
    is_email_verified: bool
    model_config = {"from_attributes": True}


class TeamInvite(BaseModel):
    email: str
    role: str = Field(pattern=r"^(admin|operator|viewer)$")


@router.get("/me", response_model=OrganizationOut)
async def get_my_org(org=Depends(require_org)) -> OrganizationOut:
    return OrganizationOut.model_validate(org)


@router.patch(
    "/me", response_model=OrganizationOut,
    dependencies=[Depends(require_role(UserRole.OWNER.value, UserRole.ADMIN.value))],
)
async def update_my_org(
    payload: OrgUpdate, db: DbSession, org=Depends(require_org),
) -> OrganizationOut:
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(org, k, v)
    await db.flush()
    return OrganizationOut.model_validate(org)


@router.get("/me/members", response_model=list[TeamMemberRead])
async def list_members(db: DbSession, org=Depends(require_org)) -> list[TeamMemberRead]:
    rows = (
        await db.execute(
            select(User).where(User.organization_id == org.id).order_by(User.id),
        )
    ).scalars().all()
    return [TeamMemberRead.model_validate(u) for u in rows]


@router.delete(
    "/me/members/{user_id}", status_code=204,
    dependencies=[Depends(require_role(UserRole.OWNER.value, UserRole.ADMIN.value))],
)
async def remove_member(
    user_id: int, db: DbSession, org=Depends(require_org),
) -> None:
    u = await db.get(User, user_id)
    if not u or u.organization_id != org.id:
        raise HTTPException(404, "User not found")
    if u.role == UserRole.OWNER.value:
        raise HTTPException(400, "Cannot remove owner")
    await db.delete(u)
