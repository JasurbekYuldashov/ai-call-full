"""Speaker verification gate — only forward caller's voice to Gemini Live.

Resemblyzer-based: enrolls caller's voice from first ~3s of sustained loud speech,
then on each ~500ms hop verifies trailing 1s window against enrolled embedding.
Non-caller frames replaced with silence so Gemini Live VAD doesn't trigger
interrupts from background speakers.
"""
import asyncio
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

log = logging.getLogger('sip')

_ENABLED = os.environ.get('SPEAKER_VERIFY_ENABLED', '1') == '1'
_THRESHOLD = float(os.environ.get('SPEAKER_VERIFY_THRESHOLD', '0.65'))
_ENROLL_SEC = float(os.environ.get('SPEAKER_VERIFY_ENROLL_SEC', '3.0'))
_WINDOW_SEC = float(os.environ.get('SPEAKER_VERIFY_WINDOW_SEC', '1.0'))
_HOP_MS = int(os.environ.get('SPEAKER_VERIFY_HOP_MS', '500'))
_ENROLL_RMS_THRESHOLD = float(os.environ.get('SPEAKER_VERIFY_ENROLL_RMS', '600'))
_DEBUG = os.environ.get('SPEAKER_VERIFY_DEBUG', '0') == '1'

SR = 16000  # 16kHz pcm16

try:
    from resemblyzer import VoiceEncoder
    _HAS_RESEMBLYZER = True
except ImportError:
    _HAS_RESEMBLYZER = False
    log.warning("resemblyzer paket o'rnatilmagan — speaker verification o'chiq")

_shared_encoder = None
_warmed_up = False
# Asosiy event loop default executor-iga aralashmasin (rtp.recv blok bo'lmasin)
_embed_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix='spkverify')


def _get_encoder():
    global _shared_encoder, _warmed_up
    if _shared_encoder is None and _HAS_RESEMBLYZER:
        t0 = time.perf_counter()
        _shared_encoder = VoiceEncoder(verbose=False)
        log.info(f"Resemblyzer VoiceEncoder yuklandi ({(time.perf_counter()-t0)*1000:.0f}ms)")
        # Pre-warm: numba/librosa JIT compilation birinchi chaqiriqda 3-10s blok qiladi.
        # Modul yuklanishida warm qilamiz → call vaqtida embed_utterance tez ishlaydi.
        try:
            warm = np.zeros(SR, dtype=np.float32) + 1e-3
            t0 = time.perf_counter()
            _shared_encoder.embed_utterance(warm)
            log.info(f"Resemblyzer warm-up tugadi ({(time.perf_counter()-t0)*1000:.0f}ms)")
            _warmed_up = True
        except Exception:
            log.exception("Resemblyzer warm-up xato")
    return _shared_encoder


class SpeakerGate:
    """Per-call speaker verification gate.

    process(pcm16_16k_20ms) → same bytes (caller) yoki silence (boshqa odam).
    Enrollment davomida hamma narsa o'tadi (3s sustained speech yig'iladi).
    Keyin har 500ms da trailing 1s embedding caller bilan solishtiriladi.
    """

    def __init__(self, call_id: str = ""):
        self.call_id = call_id
        self.enabled = _ENABLED and _HAS_RESEMBLYZER
        self.encoder = _get_encoder() if self.enabled else None
        self.enrolled: np.ndarray | None = None
        self.enroll_buf = bytearray()
        self.enroll_voice_samples = 0
        self.verify_buf = bytearray()
        self.last_caller = True  # gate ochiq, enrolled bo'lguncha
        self.frames_since_check = 0
        self.target_enroll_samples = int(SR * _ENROLL_SEC)
        self.window_bytes = int(SR * _WINDOW_SEC) * 2  # int16
        self.hop_frames = max(1, _HOP_MS // 20)
        self._busy = False  # parallel embedding'ni oldini olish
        self._loop: asyncio.AbstractEventLoop | None = None

    async def process(self, pcm16_16k: bytes) -> bytes:
        if not self.enabled or self.encoder is None or not pcm16_16k:
            return pcm16_16k
        if self._loop is None:
            self._loop = asyncio.get_event_loop()

        # Enrollment
        if self.enrolled is None:
            samples = np.frombuffer(pcm16_16k, dtype=np.int16).astype(np.float32)
            rms = float(np.sqrt(np.mean(samples * samples))) if len(samples) else 0.0
            if rms >= _ENROLL_RMS_THRESHOLD:
                self.enroll_buf.extend(pcm16_16k)
                self.enroll_voice_samples += len(samples)
            if self.enroll_voice_samples >= self.target_enroll_samples and not self._busy:
                self._busy = True
                snap = bytes(self.enroll_buf)
                self.enroll_buf = bytearray()
                self._loop.create_task(self._do_enroll(snap))
            return pcm16_16k

        # Verification
        self.verify_buf.extend(pcm16_16k)
        if len(self.verify_buf) > self.window_bytes:
            del self.verify_buf[:len(self.verify_buf) - self.window_bytes]

        self.frames_since_check += 1
        if (
            self.frames_since_check >= self.hop_frames
            and len(self.verify_buf) >= self.window_bytes
            and not self._busy
        ):
            self.frames_since_check = 0
            self._busy = True
            self._loop.create_task(self._do_verify(bytes(self.verify_buf)))

        if self.last_caller:
            return pcm16_16k
        return bytes(len(pcm16_16k))  # silence

    async def _do_enroll(self, buf: bytes) -> None:
        try:
            wav = np.frombuffer(buf, dtype=np.int16).astype(np.float32) / 32768.0
            t0 = time.perf_counter()
            emb = await self._loop.run_in_executor(_embed_executor, self.encoder.embed_utterance, wav)
            dt = (time.perf_counter() - t0) * 1000
            norm = float(np.linalg.norm(emb))
            if norm > 0:
                self.enrolled = emb / norm
                log.info(f"[{self.call_id}] caller enrolled (samples={len(wav)}, emb_norm={norm:.3f}, took={dt:.0f}ms)")
            else:
                log.warning(f"[{self.call_id}] enrollment skipped (zero embedding)")
        except Exception:
            log.exception(f"[{self.call_id}] enrollment xato")
        finally:
            self._busy = False

    async def _do_verify(self, buf: bytes) -> None:
        try:
            wav = np.frombuffer(buf, dtype=np.int16).astype(np.float32) / 32768.0
            t0 = time.perf_counter()
            emb = await self._loop.run_in_executor(_embed_executor, self.encoder.embed_utterance, wav)
            dt = (time.perf_counter() - t0) * 1000
            if _DEBUG:
                log.info(f"[{self.call_id}] verify embed took={dt:.0f}ms")
            norm = float(np.linalg.norm(emb))
            if norm <= 0 or self.enrolled is None:
                return
            sim = float(np.dot(emb / norm, self.enrolled))
            new_caller = sim >= _THRESHOLD
            if new_caller != self.last_caller:
                log.info(
                    f"[{self.call_id}] speaker switch: caller={new_caller} sim={sim:.3f} thr={_THRESHOLD}"
                )
            self.last_caller = new_caller
        except Exception:
            log.exception(f"[{self.call_id}] verify xato")
        finally:
            self._busy = False
