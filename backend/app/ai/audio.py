"""Audio processing: G.711 codec, stationary noise reduction (VAD — ixtiyoriy)."""
import audioop
import os

import numpy as np
from scipy.signal import resample_poly

# webrtcvad va noisereduce — ixtiyoriy (default holatda bridge.py ishlatmaydi).
# Setuptools 80+'da pkg_resources olib tashlangan → eski paketlar import xatosi beradi.
try:
    import webrtcvad  # type: ignore
    _HAS_VAD = True
except ImportError:
    _HAS_VAD = False

try:
    import noisereduce as nr  # type: ignore
    _HAS_NR = True
except ImportError:
    _HAS_NR = False


# ─── G.711 ────────────────────────────────────────────────────
PT_PCMU = 0
PT_PCMA = 8

# 20ms @ 8kHz, 1 bayt/sample (G.711)
FRAME_BYTES = 160


def decode_g711(payload: bytes, pt: int) -> bytes | None:
    """G.711 codec → PCM 16-bit 8kHz. Qo'llab-quvvatlanmaydigan PT uchun None."""
    if pt == PT_PCMU:
        return audioop.ulaw2lin(payload, 2)
    if pt == PT_PCMA:
        return audioop.alaw2lin(payload, 2)
    return None


def downsample_24k_to_8k(pcm16_bytes: bytes) -> bytes:
    """24kHz → 8kHz PCM 16-bit — scipy polyphase FIR (anti-aliased).

    audioop.ratecv ga qaraganda sifati yuqoriroq: aliasing artifactlari yo'q,
    natijada toza audio (shivirlash/tirraliklar kamayadi).
    """
    samples = np.frombuffer(pcm16_bytes, dtype=np.int16).astype(np.float32)
    out = resample_poly(samples, up=1, down=3)
    return np.clip(out, -32768, 32767).astype(np.int16).tobytes()


def upsample_8k_to_16k(pcm16_bytes: bytes) -> bytes:
    """8kHz → 16kHz PCM 16-bit — scipy polyphase FIR (anti-aliased).

    Telefon audio (G.711 8kHz) ni Gemini 16kHz formatiga toza o'tkazadi.
    audioop.ratecv linear interpolation beradi; polyphase FIR esa aliasing
    artifactlarisiz sifatli upsampling qiladi → Gemini kiruvchi audio sifati
    yaxshi → natijada chiquvchi audio ham tiniqroq.
    """
    samples = np.frombuffer(pcm16_bytes, dtype=np.int16).astype(np.float32)
    out = resample_poly(samples, up=2, down=1)
    return np.clip(out, -32768, 32767).astype(np.int16).tobytes()


# ─── VAD (Voice Activity Detection) — ixtiyoriy ──────────────────────────────
VAD_MODE = int(os.environ.get('VAD_MODE', 1))
_vad = webrtcvad.Vad(VAD_MODE) if _HAS_VAD else None


def is_speech(pcm8_20ms: bytes) -> bool:
    """20ms PCM 8kHz frame da nutq bormi? (agar webrtcvad o'rnatilmagan bo'lsa True)"""
    if _vad is None:
        return True
    try:
        return _vad.is_speech(pcm8_20ms, 8000)
    except Exception:
        return True


# ─── Noise gate — energy-based, bog'liqliksiz ─────────────────────────────────
# Shovqin fon darajasi odatda -50 dBFS, gap -20..-30 dBFS.
# Threshold -38 dBFS — ushbu darajadan past signallar silenceshud bo'ladi.
NOISE_GATE_DBFS = float(os.environ.get('NOISE_GATE_DBFS', '-38'))
_GATE_THRESHOLD = 32768.0 * (10 ** (NOISE_GATE_DBFS / 20.0))
_HANGOVER_FRAMES = int(os.environ.get('NOISE_GATE_HANGOVER', '8'))  # 20ms × 8 = 160ms

_SILENCE_20MS = bytes(FRAME_BYTES * 2)  # PCM 16-bit silence, 320 bayt (160 samples)


class NoiseGate:
    """Per-frame energy-based noise gate with hangover.

    Qo'ng'iroq boshida "closed" holatda. RMS threshold'dan katta bo'lsa "open"
    bo'ladi va _HANGOVER_FRAMES gacha ochiq qoladi (gap oxirini kesmaslik uchun).
    Closed holatda silence qaytaradi.
    """

    def __init__(self) -> None:
        self.hangover = 0

    def process(self, pcm8_20ms: bytes) -> bytes:
        """20ms PCM 16-bit 8kHz frame → gate natijasi (original yoki silence)."""
        if _GATE_THRESHOLD <= 0:  # disable
            return pcm8_20ms
        if len(pcm8_20ms) < FRAME_BYTES * 2:
            return pcm8_20ms
        samples = np.frombuffer(pcm8_20ms, dtype=np.int16).astype(np.float32)
        rms = float(np.sqrt(np.mean(samples * samples)))
        if rms >= _GATE_THRESHOLD:
            self.hangover = _HANGOVER_FRAMES
            return pcm8_20ms
        if self.hangover > 0:
            self.hangover -= 1
            return pcm8_20ms
        return _SILENCE_20MS


# ─── Noise reduction ──────────────────────────────────────────
# Default OFF (qisqa 20ms frame da agressiv). Yoqish: NR_ENABLED=1
NR_ENABLED = os.environ.get('NR_ENABLED', '0') == '1'


def denoise(pcm8_bytes: bytes) -> bytes:
    """Bir 20ms frame ustida stationary noise reduction (sync — executor uchun)."""
    if not _HAS_NR:
        return pcm8_bytes
    try:
        samples = np.frombuffer(pcm8_bytes, dtype=np.int16).astype(np.float32)
        cleaned = nr.reduce_noise(
            y=samples, sr=8000,
            stationary=True,
            n_fft=160,
            prop_decrease=0.8,
        )
        return np.clip(cleaned, -32768, 32767).astype(np.int16).tobytes()
    except Exception:
        return pcm8_bytes
