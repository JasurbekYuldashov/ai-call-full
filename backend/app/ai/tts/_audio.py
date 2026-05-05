"""Telephony audio post-processing.

Yandex 48kHz PCM → 8kHz PCM bilan:
  1) Polyphase FIR downsample 48k→8k (anti-aliased, sifatli)
  2) Bandpass 300-3400Hz (telefon bandi — past gurillash + yuqori aliasing kesiladi)
  3) Makeup gain (filter darajani tushiradi → +6dB tiklash)
  4) Peak limiter (0.85 × full scale — µ-law clipping oldini olish)
"""
import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

# 6-tartibli Butterworth bandpass — Gemini Live audiosi ham shu bandda
_BP_SOS = butter(6, [300, 3400], btype='bandpass', fs=8000, output='sos')

_MAKEUP_GAIN = 2.0     # +6dB
_LIMIT       = 27800   # 0.85 × 32768


def downsample_48k_to_8k(pcm48k: bytes) -> bytes:
    """48kHz PCM 16-bit → 8kHz PCM 16-bit, telephony-tuned."""
    samples = np.frombuffer(pcm48k, dtype=np.int16).astype(np.float32)
    out = resample_poly(samples, up=1, down=6)
    out = sosfilt(_BP_SOS, out)
    out = out * _MAKEUP_GAIN
    return np.clip(out, -_LIMIT, _LIMIT).astype(np.int16).tobytes()
