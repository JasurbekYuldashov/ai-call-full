"""Uzbek STT client.

STT_PROVIDER env bilan tanlanadi:
  - 'custom' (default) — Gearnode/qwen3-asr-uzbek-v2 (sizning serveringiz)
  - 'gemini' — Gemini 3.1 Flash-Lite Preview audio input

Ikkala variant ham bir xil interfeys: transcribe_pcm8k(pcm) / transcribe_file(path)
"""
import io
import logging
import os
import time
import wave

import requests
import urllib3

# Self-signed cert ogohlantirishi (Koyiljon endpoint) bostiriladi
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

log = logging.getLogger('sip')

# Provider tanlash: 'custom' | 'gemini' | 'koyiljon'
STT_PROVIDER = os.environ.get('STT_PROVIDER', 'custom').lower()

# Custom STT (Gearnode/qwen3-asr-uzbek-v2)
STT_URL = os.environ.get('STT_URL', 'https://99.213.88.59:41855/transcribe')
STT_KEY = os.environ.get('STT_API_KEY', '_397ecDS_laljYFOch1I4nMoK7kSVzGx16DcN_3Gs64')

# Koyiljon STT — https endpoint, self-signed cert
KOYILJON_URL = os.environ.get(
    'KOYILJON_URL', 'https://99.213.88.59:41855/koyiljon/transcribe',
)
KOYILJON_KEY = os.environ.get(
    'KOYILJON_API_KEY', '_397ecDS_laljYFOch1I4nMoK7kSVzGx16DcN_3Gs64',
)

# Gemini ASR
GEMINI_KEY       = os.environ.get('GEMINI_API_KEY', '')
GEMINI_STT_MODEL = os.environ.get('GEMINI_STT_MODEL', 'gemini-2.5-flash')
GEMINI_STT_PROMPT = (
    "Quyidagi audioni o'zbek tilida transcribe qiling. "
    "Faqat aytilgan matnni qaytaring (boshqa tushuntirish yo'q). "
    "Agar audio bo'sh yoki tushunarsiz bo'lsa, bo'sh string qaytaring."
)

_session = requests.Session()
_gemini_client = None


def _pcm8k_to_wav_bytes(pcm8k: bytes) -> bytes:
    """PCM 16-bit 8kHz mono → WAV container (in-memory)."""
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(pcm8k)
    return buf.getvalue()


def transcribe_pcm8k(pcm8k: bytes, sr: int = 8000) -> dict:
    """PCM 16-bit ni WAV qilib STT ga yuboradi, {text, latency_sec, ...} qaytaradi."""
    if sr != 8000:
        raise ValueError("hozircha faqat 8kHz qo'llab-quvvatlanadi")

    wav = _pcm8k_to_wav_bytes(pcm8k)
    if STT_PROVIDER == 'gemini':
        return _gemini_transcribe(wav, 'audio/wav')
    if STT_PROVIDER == 'koyiljon':
        return _koyiljon_transcribe(wav, 'audio.wav', 'audio/wav')

    if not STT_KEY:
        raise RuntimeError("STT_API_KEY .env da yo'q")
    return _post_wav(wav, 'audio.wav', 'audio/wav')


def transcribe_file(path: str) -> dict:
    with open(path, 'rb') as f:
        data = f.read()
    ext = os.path.splitext(path)[1].lower().lstrip('.')
    mime = {
        'wav': 'audio/wav', 'ogg': 'audio/ogg', 'mp3': 'audio/mpeg',
        'flac': 'audio/flac', 'm4a': 'audio/mp4', 'opus': 'audio/opus',
    }.get(ext, 'application/octet-stream')

    if STT_PROVIDER == 'gemini':
        return _gemini_transcribe(data, mime)
    if STT_PROVIDER == 'koyiljon':
        return _koyiljon_transcribe(data, os.path.basename(path), mime)

    if not STT_KEY:
        raise RuntimeError("STT_API_KEY .env da yo'q")
    return _post_wav(data, os.path.basename(path), mime)


def _koyiljon_transcribe(audio_bytes: bytes, filename: str, mime: str,
                          max_retries: int = 3) -> dict:
    """Koyiljon/uzbek_stt_v1 — POST https multipart, self-signed cert."""
    if not KOYILJON_KEY:
        raise RuntimeError("KOYILJON_API_KEY .env da yo'q")
    headers = {'Authorization': f'Bearer {KOYILJON_KEY}'}
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        t0 = time.perf_counter()
        try:
            resp = requests.post(
                KOYILJON_URL,
                headers=headers,
                files={'file': (filename, audio_bytes, mime)},
                verify=False,  # self-signed cert
                timeout=60,
            )
            dt = (time.perf_counter() - t0) * 1000
            if resp.status_code == 200:
                result = resp.json()
                log.info(
                    f"STT (koyiljon): {dt:.0f}ms, server "
                    f"{result.get('latency_sec', '?')}s → {result.get('text','')[:60]!r}"
                )
                return result
            body = resp.text[:300]
            log.warning(f"Koyiljon HTTP {resp.status_code}: {body}")
            if 500 <= resp.status_code < 600 and attempt < max_retries - 1:
                time.sleep(0.3 * (attempt + 1))
                continue
            raise RuntimeError(f"Koyiljon STT HTTP {resp.status_code}: {body}")
        except (requests.exceptions.ConnectionError,
                requests.exceptions.Timeout) as e:
            last_exc = e
            log.warning(f"Koyiljon tarmoq xatosi (attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(0.5 * (attempt + 1))
                continue
    assert last_exc is not None
    raise RuntimeError(f"Koyiljon STT muvaffaqiyatsiz {max_retries} urinishdan keyin: {last_exc}")


def _gemini_transcribe(audio_bytes: bytes, mime: str) -> dict:
    """Gemini 3.1 Flash-Lite Preview audio → text."""
    global _gemini_client
    from google import genai
    from google.genai import types

    if not GEMINI_KEY:
        raise RuntimeError("GEMINI_API_KEY .env da yo'q")
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=GEMINI_KEY)

    t0 = time.perf_counter()
    response = _gemini_client.models.generate_content(
        model=GEMINI_STT_MODEL,
        contents=[
            types.Part(text=GEMINI_STT_PROMPT),
            types.Part(inline_data=types.Blob(data=audio_bytes, mime_type=mime)),
        ],
    )
    dt = (time.perf_counter() - t0) * 1000

    text = (response.text or '').strip()
    usage = response.usage_metadata
    log.info(
        f"STT (gemini): {dt:.0f}ms, in={usage.prompt_token_count} "
        f"out={usage.candidates_token_count} → {text[:60]!r}"
    )
    return {
        'text': text,
        'duration_sec': len(audio_bytes) / 16000,  # taxminan, WAV @ 8kHz/16-bit
        'latency_sec': dt / 1000,
        'model': GEMINI_STT_MODEL,
        'usage': {
            'input_tokens': usage.prompt_token_count,
            'output_tokens': usage.candidates_token_count,
        },
    }


def _post_wav(data: bytes, filename: str, mime: str, max_retries: int = 3) -> dict:
    """POST WAV to STT with retry on transient connection errors."""
    t0 = time.perf_counter()
    last_exc: Exception | None = None

    for attempt in range(max_retries):
        try:
            # Session keep-alive connection eskirsa — yangi client ishlatamiz
            client = _session if attempt == 0 else requests
            resp = client.post(
                STT_URL,
                headers={
                    'Authorization': f'Bearer {STT_KEY}',
                    'Connection': 'close' if attempt > 0 else 'keep-alive',
                },
                files={'file': (filename, data, mime)},
                verify=False,  # self-signed cert (yangi https endpoint)
                timeout=60,
            )
            dt = (time.perf_counter() - t0) * 1000

            if resp.status_code == 200:
                result = resp.json()
                log.info(
                    f"STT: {dt:.0f}ms total, server latency "
                    f"{result.get('latency_sec', '?')}s (attempt {attempt+1})"
                )
                return result

            body = resp.text[:300]
            log.warning(f"STT HTTP {resp.status_code} (attempt {attempt+1}): {body}")
            if 500 <= resp.status_code < 600 and attempt < max_retries - 1:
                time.sleep(0.3 * (attempt + 1))
                continue
            raise RuntimeError(f"STT xato HTTP {resp.status_code}: {body}")

        except (requests.exceptions.ConnectionError,
                requests.exceptions.Timeout) as e:
            last_exc = e
            log.warning(f"STT tarmoq xatosi (attempt {attempt+1}/{max_retries}): {e}")
            # Session'ni yopamiz (stale connection'lardan qutulamiz)
            try:
                _session.close()
            except Exception:
                pass
            if attempt < max_retries - 1:
                time.sleep(0.5 * (attempt + 1))
                continue

    assert last_exc is not None
    raise RuntimeError(f"STT muvaffaqiyatsiz {max_retries} urinishdan keyin: {last_exc}")
