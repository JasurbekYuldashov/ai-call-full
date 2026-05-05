"""Webhook event emission — barcha faol webhook'larni triggerlash."""
import logging
from typing import Any

from arq import create_pool
from arq.connections import RedisSettings
from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import Webhook

log = logging.getLogger(__name__)
settings = get_settings()

_redis_settings = RedisSettings(
    host=settings.redis_host,
    port=settings.redis_port,
    password=settings.redis_password or None,
)


async def emit_event(event: str, payload: dict[str, Any]) -> None:
    """Eventga yozilgan barcha faol webhooklar uchun ARQ delivery jobi qo'shadi."""
    async with SessionLocal() as db:
        rows = (
            await db.execute(
                select(Webhook).where(Webhook.is_active.is_(True)),
            )
        ).scalars().all()
        targets = [w for w in rows if event in (w.events or []) or "*" in (w.events or [])]

    if not targets:
        return

    pool = await create_pool(_redis_settings)
    try:
        for w in targets:
            await pool.enqueue_job(
                "deliver_webhook",
                webhook_id=w.id,
                url=w.url,
                event=event,
                payload=payload,
                headers=w.headers or {},
                secret=w.secret,
            )
        log.info("Webhook event '%s' → %d targets", event, len(targets))
    finally:
        await pool.close()
