"""Seed: super_admin user yaratish (env-dan). Demo data hozircha yoq — toza SaaS."""
import asyncio

from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import User, UserRole


async def main() -> None:
    settings = get_settings()
    async with SessionLocal() as db:
        existing = (
            await db.execute(select(User).where(User.email == settings.super_admin_email))
        ).scalar_one_or_none()
        if existing:
            print(f"✓ Super admin allaqachon bor: {settings.super_admin_email}")
            return

        db.add(User(
            organization_id=None,
            email=settings.super_admin_email,
            password_hash=hash_password(settings.super_admin_password.get_secret_value()),
            full_name=settings.super_admin_full_name,
            role=UserRole.SUPER_ADMIN.value,
            is_email_verified=True,
            is_active=True,
        ))
        await db.commit()
        print(f"✓ Super admin yaratildi: {settings.super_admin_email}")


if __name__ == "__main__":
    asyncio.run(main())
