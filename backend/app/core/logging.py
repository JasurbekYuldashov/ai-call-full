"""Structured logging — structlog + stdlib bridge."""
import logging
import sys

import structlog

from .config import get_settings


def configure_logging() -> None:
    settings = get_settings()
    level = logging.DEBUG if settings.app_debug else logging.INFO

    # stdlib logging — uvicorn/sqlalchemy va h.k.
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stdout,
    )

    # 3rd-party shovqinni o'chirish
    for noisy in (
        "httpcore", "httpx", "urllib3", "google_genai",
        "sqlalchemy.engine", "sqlalchemy.engine.Engine",
        "sqlalchemy.pool", "asyncio",
        "websockets", "websockets.client", "websockets.server",
    ):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.dev.ConsoleRenderer() if settings.app_debug
            else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )


log = structlog.get_logger()
