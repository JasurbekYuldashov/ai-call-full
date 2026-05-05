"""Sharded file + SQLite cache for synthesized PCM audio.

Storage:
  <CACHE_DIR>/<hash[:2]>/<hash[2:4]>/<hash>.pcm     ← raw PCM 16-bit 8kHz mono
  <CACHE_DIR>/index.db                              ← SQLite (hash, size, last_used)

Sharding 256 × 256 dir = ~65K dirs → bir dirda max ~200 fayl 10M entry uchun.

LRU eviction: total > MAX_BYTES bo'lsa eskilarini batchlab o'chiradi.

Cache key: md5(text|voice|role|speed|version)[:16]
  → voice/role/speed/version o'zgarsa avtomatik fresh synthesis.
"""
import hashlib
import logging
import os
import sqlite3
import threading
import time

log = logging.getLogger('sip')

CACHE_DIR = os.environ.get(
    'TTS_CACHE_DIR',
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.tts_cache'),
)
MAX_BYTES   = int(os.environ.get('TTS_CACHE_MAX_BYTES', str(50 * 1024 ** 3)))  # 50 GB
EVICT_BATCH = 1000

# Cache invalidation: bumpni o'zgartirsangiz, hamma eski entrylar e'tiborsiz qoladi
CACHE_VERSION = os.environ.get('TTS_CACHE_VERSION', 'v1')


class TTSCache:
    """Thread-safe text → PCM 8k cache."""

    def __init__(self) -> None:
        os.makedirs(CACHE_DIR, exist_ok=True)
        self._db_path = os.path.join(CACHE_DIR, 'index.db')
        self._lock = threading.Lock()
        # check_same_thread=False — bizda lock bor, executor'lardan ham chaqiriladi
        self._conn = sqlite3.connect(
            self._db_path, check_same_thread=False, isolation_level=None,
        )
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS cache ("
            "  hash TEXT PRIMARY KEY,"
            "  size INTEGER NOT NULL,"
            "  last_used REAL NOT NULL"
            ")"
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_last_used ON cache(last_used)"
        )
        self._hits = 0
        self._misses = 0

    @staticmethod
    def _key(text: str, voice: str, role: str, speed: float) -> str:
        s = f"{CACHE_VERSION}|{voice}|{role}|{speed:.2f}|{text}"
        return hashlib.md5(s.encode('utf-8')).hexdigest()[:16]

    def _path(self, hash_: str) -> str:
        return os.path.join(CACHE_DIR, hash_[:2], hash_[2:4], f"{hash_}.pcm")

    def get(self, text: str, voice: str, role: str, speed: float) -> bytes | None:
        h = self._key(text, voice, role, speed)
        path = self._path(h)
        with self._lock:
            row = self._conn.execute(
                "SELECT 1 FROM cache WHERE hash = ?", (h,)
            ).fetchone()
            if not row:
                self._misses += 1
                return None
            if not os.path.exists(path):
                # orphan row (fayl o'chirilgan)
                self._conn.execute("DELETE FROM cache WHERE hash = ?", (h,))
                self._misses += 1
                return None
            try:
                with open(path, 'rb') as f:
                    data = f.read()
            except OSError:
                self._misses += 1
                return None
            self._conn.execute(
                "UPDATE cache SET last_used = ? WHERE hash = ?", (time.time(), h),
            )
            self._hits += 1
            return data

    def put(self, text: str, voice: str, role: str, speed: float, data: bytes) -> None:
        if not data:
            return
        h = self._key(text, voice, role, speed)
        path = self._path(h)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as f:
                f.write(data)
        except OSError as e:
            log.warning(f"TTS cache yoza olmadi: {e}")
            return
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO cache(hash, size, last_used) "
                "VALUES (?, ?, ?)",
                (h, len(data), time.time()),
            )
            self._maybe_evict_locked()

    def _maybe_evict_locked(self) -> None:
        """LRU evict: total bytes > MAX_BYTES bo'lsa, eski batchni o'chiradi."""
        total = self._conn.execute(
            "SELECT COALESCE(SUM(size), 0) FROM cache"
        ).fetchone()[0]
        if total <= MAX_BYTES:
            return
        log.info(f"TTS cache evict: {total/1e9:.2f} GB > {MAX_BYTES/1e9:.0f} GB")
        rows = self._conn.execute(
            "SELECT hash FROM cache ORDER BY last_used LIMIT ?", (EVICT_BATCH,),
        ).fetchall()
        for (h,) in rows:
            try:
                os.remove(self._path(h))
            except OSError:
                pass
        self._conn.executemany(
            "DELETE FROM cache WHERE hash = ?", rows,
        )

    def stats(self) -> dict:
        with self._lock:
            n, total = self._conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(size), 0) FROM cache"
            ).fetchone()
            attempts = self._hits + self._misses
            hr = self._hits / attempts if attempts else 0.0
        return {
            'entries': n,
            'bytes': total,
            'hits': self._hits,
            'misses': self._misses,
            'hit_rate': hr,
            'version': CACHE_VERSION,
            'max_bytes': MAX_BYTES,
        }


# ─── Singleton ────────────────────────────────────────────────
_instance: TTSCache | None = None
_init_lock = threading.Lock()


def get_cache() -> TTSCache:
    global _instance
    if _instance is None:
        with _init_lock:
            if _instance is None:
                _instance = TTSCache()
    return _instance
