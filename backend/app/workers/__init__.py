"""ARQ async worker — call queue + webhook delivery."""
import logging

from arq.connections import RedisSettings

from app.core.config import get_settings
from app.core.logging import configure_logging

from .call_worker import dial_call
from .webhook_worker import deliver_webhook

settings = get_settings()


async def startup(ctx: dict) -> None:
    configure_logging()
    # Bridge_v2 va eski AI modullari logger'i 'sip' nomida — INFO darajada chiqsin
    logging.getLogger("sip").setLevel(logging.INFO)
    logging.getLogger("ai.runner").setLevel(logging.INFO)
    # SQLAlchemy spamni kamaytiramiz
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    # Live API audio frame DEBUG spam (50fps) — o'chiramiz
    for noisy in ("websockets", "websockets.client", "websockets.server"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


async def shutdown(ctx: dict) -> None:
    pass


class WorkerSettings:
    """`arq app.workers.WorkerSettings` orqali ishga tushiriladi."""
    redis_settings = RedisSettings(
        host=settings.redis_host,
        port=settings.redis_port,
        password=settings.redis_password or None,
    )
    functions = [dial_call, deliver_webhook]
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 20
    job_timeout = 1800   # 30 daqiqa max
