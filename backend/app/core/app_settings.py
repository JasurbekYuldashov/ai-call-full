"""Global app settings runtime cache.

DB-dan o'qiydi va in-process cache-da saqlaydi (15s TTL). Admin panel-dan
o'zgartirilganda darhol invalidate qilinadi (`reload_settings()`).
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from threading import Lock

from sqlalchemy import create_engine, text

from .config import get_settings


@dataclass
class YandexTtsSettings:
    voice: str = "yulduz"
    role: str = "friendly"
    speed: float = 1.3


_lock = Lock()
_cached: YandexTtsSettings | None = None
_cached_at: float = 0.0
_TTL_SEC = 15.0


def _build_sync_dsn() -> str:
    s = get_settings()
    # Sync engine — TTS modulida event loop yo'q (worker thread).
    # psycopg3 sync driver — pyproject.toml-da `psycopg[binary]` mavjud
    return (
        f"postgresql+psycopg://{s.postgres_user}:{s.postgres_password}"
        f"@{s.postgres_host}:{s.postgres_port}/{s.postgres_db}"
    )


def _read_from_db() -> YandexTtsSettings:
    try:
        engine = create_engine(_build_sync_dsn(), pool_pre_ping=True)
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT yandex_tts_voice, yandex_tts_role, yandex_tts_speed "
                    "FROM app_settings WHERE id=1",
                ),
            ).first()
        engine.dispose()
        if row:
            return YandexTtsSettings(voice=row[0], role=row[1], speed=float(row[2]))
    except Exception:
        pass
    return YandexTtsSettings()


def get_yandex_tts_settings() -> YandexTtsSettings:
    """TTS modul tomonidan har sintezdan oldin chaqiriladi (15s cache)."""
    global _cached, _cached_at
    now = time.time()
    if _cached is not None and (now - _cached_at) < _TTL_SEC:
        return _cached
    with _lock:
        if _cached is not None and (now - _cached_at) < _TTL_SEC:
            return _cached
        _cached = _read_from_db()
        _cached_at = now
        return _cached


def reload_settings() -> None:
    """Admin panel update qilganda darhol cache-ni tozalaydi."""
    global _cached, _cached_at
    with _lock:
        _cached = None
        _cached_at = 0.0
