"""Yandex SpeechKit v3 TTS client.

text → POST /tts/v3/utteranceSynthesis (NDJSON streaming) →
LINEAR16_PCM 48kHz audio chunklar → bizning 48k→8k pipeline → PCM 16-bit 8kHz mono.

Sync, blocking — executor'da chaqirilishi tavsiya etiladi.
"""
import base64
import json
import logging
import os
import threading

import requests

from ._audio import downsample_48k_to_8k

log = logging.getLogger('sip')

API_KEY = os.environ.get('YANDEX_API_KEY', '')
VOICE   = os.environ.get('YANDEX_TTS_VOICE', 'yulduz')
ROLE    = os.environ.get('YANDEX_TTS_ROLE', 'friendly')
SPEED   = float(os.environ.get('YANDEX_TTS_SPEED', '1.3'))

URL_V3 = 'https://tts.api.cloud.yandex.net/tts/v3/utteranceSynthesis'

_session = requests.Session()
_lock    = threading.Lock()


def synthesize(text: str, voice: str = VOICE,
                role: str = ROLE, speed: float = SPEED) -> bytes:
    """text → PCM 16-bit 8kHz. Bo'sh string xato yoki bo'sh javobda."""
    if not API_KEY:
        raise RuntimeError("YANDEX_API_KEY .env da yo'q")

    hints: list[dict] = [{'voice': voice}, {'speed': speed}]
    if role:
        hints.append({'role': role})

    body = {
        'text': text,
        'hints': hints,
        'outputAudioSpec': {
            'rawAudio': {
                'audioEncoding': 'LINEAR16_PCM',
                'sampleRateHertz': 48000,
            },
        },
    }
    headers = {'Authorization': f'Api-Key {API_KEY}'}

    with _lock:
        resp = _session.post(URL_V3, json=body, headers=headers,
                              stream=True, timeout=30)

    if resp.status_code != 200:
        log.warning(f"Yandex TTS HTTP {resp.status_code}: {resp.text[:200]}")
        resp.close()
        return b''

    audio48 = bytearray()
    buf = bytearray()
    try:
        for raw in resp.iter_content(chunk_size=16384):
            if not raw:
                continue
            buf.extend(raw)
            while True:
                nl = buf.find(b'\n')
                if nl < 0:
                    break
                line = bytes(buf[:nl])
                del buf[:nl + 1]
                _consume_line(line, audio48)
        if buf:
            _consume_line(bytes(buf), audio48)
    finally:
        resp.close()

    if not audio48:
        log.warning("Yandex TTS: audio bo'sh")
        return b''

    return downsample_48k_to_8k(bytes(audio48))


def _consume_line(line: bytes, audio48: bytearray) -> None:
    if not line:
        return
    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        return
    b64 = data.get('result', {}).get('audioChunk', {}).get('data')
    if b64:
        audio48.extend(base64.b64decode(b64))
