"""Auth API: signup, login, refresh, verify, forgot/reset, me."""
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from slugify import slugify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import write_audit
from app.core.config import get_settings
from app.core.deps import DbSession, get_current_user
from app.core.email import send_email
from app.core.security import (
    JWTError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.organization import Organization, OrgStatus
from app.models.user import User, UserRole
from app.schemas.auth import (
    ForgotIn,
    LoginIn,
    OrganizationOut,
    RefreshIn,
    ResendVerifyIn,
    ResetIn,
    SignupIn,
    SignupOut,
    TokenPair,
    UserMe,
    VerifyIn,
)

router = APIRouter()
settings = get_settings()


def _utcnow():
    return datetime.now(timezone.utc)


async def _unique_slug(db: AsyncSession, base: str) -> str:
    base_slug = slugify(base) or "org"
    candidate = base_slug
    n = 1
    while True:
        exists = (
            await db.execute(select(Organization).where(Organization.slug == candidate))
        ).scalar_one_or_none()
        if not exists:
            return candidate
        n += 1
        candidate = f"{base_slug}-{n}"


async def _send_verify_email(user: User, org: Organization) -> bool:
    verify_url = f"{settings.frontend_url}/verify?token={user.email_verify_token}"
    try:
        await send_email(
            to=user.email,
            subject="Email tasdiqlash — AI Call",
            template="verify",
            context={
                "full_name": user.full_name,
                "org_name": org.name,
                "verify_url": verify_url,
            },
        )
        return True
    except Exception:  # noqa: BLE001
        return False


@router.post("/signup", response_model=SignupOut, status_code=201)
async def signup(payload: SignupIn, bg: BackgroundTasks, request: Request, db: DbSession) -> SignupOut:
    existing = (
        await db.execute(select(User).where(User.email == payload.email))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    slug = await _unique_slug(db, payload.organization_name)
    org = Organization(
        name=payload.organization_name,
        slug=slug,
        locale=payload.locale,
        status=OrgStatus.PENDING.value,
    )
    db.add(org)
    await db.flush()

    token = secrets.token_urlsafe(32)
    user = User(
        organization_id=org.id,
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=UserRole.OWNER.value,
        locale=payload.locale,
        email_verify_token=token,
        email_verify_expires=_utcnow() + timedelta(hours=24),
    )
    db.add(user)
    await db.flush()

    await write_audit(
        db, user_id=user.id, organization_id=org.id,
        action="signup", resource_type="organization", resource_id=org.id,
        request=request, meta={"email": user.email},
    )

    sent = await _send_verify_email(user, org)
    return SignupOut(
        user_id=user.id,
        organization_id=org.id,
        email_sent=sent,
        message="Tasdiqlash xati yuborildi" if sent else "Email yuborilmadi, qaytadan urinib koring",
    )


@router.post("/verify", response_model=TokenPair)
async def verify_email(payload: VerifyIn, db: DbSession) -> TokenPair:
    user = (
        await db.execute(select(User).where(User.email_verify_token == payload.token))
    ).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid token")
    if user.email_verify_expires and user.email_verify_expires < _utcnow():
        raise HTTPException(status_code=400, detail="Token expired")

    user.is_email_verified = True
    user.email_verify_token = None
    user.email_verify_expires = None
    user.last_login_at = _utcnow()

    if user.organization_id:
        org = (
            await db.execute(select(Organization).where(Organization.id == user.organization_id))
        ).scalar_one_or_none()
        if org and org.status == OrgStatus.PENDING.value:
            org.status = OrgStatus.ACTIVE.value
            org.is_email_verified = True

    return TokenPair(
        access_token=create_access_token(user.id, extra={"role": user.role}),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.app_access_token_expire_min * 60,
    )


@router.post("/resend-verify", status_code=204)
async def resend_verify(payload: ResendVerifyIn, db: DbSession) -> None:
    user = (
        await db.execute(select(User).where(User.email == payload.email))
    ).scalar_one_or_none()
    if not user or user.is_email_verified:
        return
    user.email_verify_token = secrets.token_urlsafe(32)
    user.email_verify_expires = _utcnow() + timedelta(hours=24)
    org = (
        await db.execute(select(Organization).where(Organization.id == user.organization_id))
    ).scalar_one_or_none()
    if org:
        await _send_verify_email(user, org)


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginIn, request: Request, db: DbSession) -> TokenPair:
    user = (
        await db.execute(select(User).where(User.email == payload.email))
    ).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bad credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User disabled")
    if not user.is_email_verified and user.role != UserRole.SUPER_ADMIN.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email not verified")

    if user.organization_id:
        org = (
            await db.execute(select(Organization).where(Organization.id == user.organization_id))
        ).scalar_one_or_none()
        if org and org.status == OrgStatus.SUSPENDED.value:
            raise HTTPException(status_code=403, detail="Organization suspended")

    user.last_login_at = _utcnow()
    await write_audit(
        db, user_id=user.id, organization_id=user.organization_id,
        action="login", resource_type="user", resource_id=user.id, request=request,
    )

    return TokenPair(
        access_token=create_access_token(user.id, extra={"role": user.role}),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.app_access_token_expire_min * 60,
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshIn, db: DbSession) -> TokenPair:
    try:
        data = decode_token(payload.refresh_token)
        if data.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Wrong token type")
        user_id = int(data["sub"])
    except (JWTError, KeyError, ValueError) as e:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from e

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found")

    return TokenPair(
        access_token=create_access_token(user.id, extra={"role": user.role}),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.app_access_token_expire_min * 60,
    )


@router.post("/forgot", status_code=204)
async def forgot_password(payload: ForgotIn, db: DbSession) -> None:
    user = (
        await db.execute(select(User).where(User.email == payload.email))
    ).scalar_one_or_none()
    if not user:
        return
    user.password_reset_token = secrets.token_urlsafe(32)
    user.password_reset_expires = _utcnow() + timedelta(hours=1)
    reset_url = f"{settings.frontend_url}/reset?token={user.password_reset_token}"
    try:
        await send_email(
            to=user.email,
            subject="Parolni tiklash — AI Call",
            template="reset",
            context={"reset_url": reset_url},
        )
    except Exception:  # noqa: BLE001
        pass


@router.post("/reset", status_code=204)
async def reset_password(payload: ResetIn, db: DbSession) -> None:
    user = (
        await db.execute(select(User).where(User.password_reset_token == payload.token))
    ).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid token")
    if user.password_reset_expires and user.password_reset_expires < _utcnow():
        raise HTTPException(status_code=400, detail="Token expired")
    user.password_hash = hash_password(payload.password)
    user.password_reset_token = None
    user.password_reset_expires = None


@router.get("/me", response_model=UserMe)
async def me(user: User = Depends(get_current_user), db: DbSession = None) -> UserMe:  # type: ignore[assignment]
    org_out = None
    if user.organization_id:
        org = (
            await db.execute(select(Organization).where(Organization.id == user.organization_id))
        ).scalar_one_or_none()
        if org:
            org_out = OrganizationOut.model_validate(org)
    data = UserMe.model_validate(user)
    data.organization = org_out
    return data
