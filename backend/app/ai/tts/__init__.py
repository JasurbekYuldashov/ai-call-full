"""TTS (Yandex SpeechKit) — public API.

  stream_pcm_8k(text)       → Iterator[bytes]   PCM 16-bit 8kHz chunks
  get_greeting_ulaw()       → bytes              µ-law audiosi (rtp_out uchun)
  warmup()                  → None               TCP/cache pre-warm

Cache mexanizmi:
  - Voice/role/speed key — model o'zgarsa avtomatik fresh sintez
  - SQLite indeks + sharded fayllar (16M+ entry uchun)
  - LRU eviction MAX_BYTES dan oshganda
  - Statistika: get_cache_stats()
"""
import audioop
import logging
import os
import threading
from typing import Iterator

from . import _yandex
from ._cache import get_cache

log = logging.getLogger('sip')

# Public re-exports — boshqa modullar hech narsa o'zgartirmasin
VOICE = _yandex.VOICE
ROLE  = _yandex.ROLE
SPEED = _yandex.SPEED

# rtp_out queue uchun chunk hajmi (~64ms @ 8kHz/16-bit)
OUT_CHUNK = 1024


# ══════════════════════════════════════════════════════════════
# Sintez (cached)
# ══════════════════════════════════════════════════════════════
def stream_pcm_8k(
    text: str,
    voice: str | None = None,
    *,
    agent_tts: dict | None = None,
) -> Iterator[bytes]:
    """text → PCM 16-bit 8kHz chunklar. Cache hit yoki Yandex synth.

    Prioritet: agent.tts_config (per-agent override) → DB global settings → env.
    """
    pcm = _get_or_synth(text, voice, agent_tts=agent_tts)
    for i in range(0, len(pcm), OUT_CHUNK):
        yield pcm[i:i + OUT_CHUNK]


def _resolve_settings(agent_tts: dict | None) -> tuple[str, str, float]:
    """Per-agent override → DB → env."""
    try:
        from app.core.app_settings import get_yandex_tts_settings
        s = get_yandex_tts_settings()
        voice, role, speed = s.voice, s.role, s.speed
    except Exception:
        voice, role, speed = _yandex.VOICE, _yandex.ROLE, _yandex.SPEED
    if agent_tts:
        if agent_tts.get("voice"):
            voice = agent_tts["voice"]
        if agent_tts.get("role"):
            role = agent_tts["role"]
        if agent_tts.get("speed") is not None:
            try:
                speed = float(agent_tts["speed"])
            except (TypeError, ValueError):
                pass
    return voice, role, speed


def _get_or_synth(text: str, voice: str | None = None, *, agent_tts: dict | None = None) -> bytes:
    db_voice, role, speed = _resolve_settings(agent_tts)
    voice = voice or db_voice
    cache = get_cache()
    pcm = cache.get(text, voice, role, speed)
    if pcm is not None:
        log.debug(f"TTS cache HIT  ({len(pcm)}B, '{text[:40]}...')")
        return pcm
    pcm = _yandex.synthesize(text, voice=voice, role=role, speed=speed)
    if pcm:
        cache.put(text, voice, role, speed, pcm)
        log.debug(f"TTS cache MISS → synth + saved ({len(pcm)}B voice={voice} speed={speed})")
    return pcm


# ══════════════════════════════════════════════════════════════
# Greeting — call boshida darhol o'ynatiladigan µ-law audio
# ══════════════════════════════════════════════════════════════
GREETING_TEXT = os.environ.get(
    'GREETING_TEXT',
    "Assalomu alaykum! Men Nigora, inter neyshin o'quv markazi administratoriman, "
    "sizga qo'ng'iroq qildim.",
)

_greeting_ulaw: bytes | None = None
_greeting_lock = threading.Lock()


def get_greeting_ulaw() -> bytes:
    """Greeting'ning µ-law 8kHz audiosi (rtp_out uchun)."""
    global _greeting_ulaw
    if _greeting_ulaw is not None:
        return _greeting_ulaw
    with _greeting_lock:
        if _greeting_ulaw is not None:
            return _greeting_ulaw
        pcm = _get_or_synth(GREETING_TEXT, _yandex.VOICE)
        if not pcm:
            return b''
        _greeting_ulaw = audioop.lin2ulaw(pcm, 2)
        log.info(
            f"Greeting ready: {len(_greeting_ulaw)}B "
            f"({len(_greeting_ulaw)/8000:.1f}s)"
        )
        return _greeting_ulaw


# ══════════════════════════════════════════════════════════════
# Warmup — startupda chaqiriladi
# ══════════════════════════════════════════════════════════════
def warmup() -> None:
    """Greeting cache + Yandex TCP/TLS connection ni oldindan ochadi."""
    if not _yandex.API_KEY:
        log.warning("YANDEX_API_KEY yo'q — TTS warmup o'tkazib yuborildi")
        return
    try:
        get_greeting_ulaw()  # cache hit yoki synthesize + save
        _ = _get_or_synth('a', _yandex.VOICE)  # TCP keep-alive ochish
        log.info(f"TTS warmup OK — {get_cache().stats()}")
    except Exception as e:
        log.warning(f"TTS warmup xato: {e}")


def get_cache_stats() -> dict:
    """Monitoring uchun: {entries, bytes, hits, misses, hit_rate, version, max_bytes}."""
    return get_cache().stats()
