"""Call orchestratsiya — ARQ orqali queue'ga qo'yish."""
import logging

from arq import create_pool
from arq.connections import RedisSettings

from app.core.config import get_settings

log = logging.getLogger(__name__)
settings = get_settings()

_redis_settings = RedisSettings(
    host=settings.redis_host,
    port=settings.redis_port,
    password=settings.redis_password or None,
)


async def enqueue_call(call_id: int) -> None:
    """Yangi qo'ng'iroqni ARQ worker queue'siga qo'shish."""
    pool = await create_pool(_redis_settings)
    try:
        await pool.enqueue_job("dial_call", call_id)
        log.info("Call %d queued", call_id)
    finally:
        await pool.close()
