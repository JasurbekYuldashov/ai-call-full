"""AI integration layer.

Eski standalone projektdan ko'chirilgan modullar:
  sip.py, rtp.py, audio.py, phonetics.py, llm.py, prompts.py, stt.py, bridge_v2.py
  tts/  (paket — _audio, _yandex, _cache + public API)

Adminda foydalanish:
  from app.ai.bridge_v2 import BridgeV2
  from app.ai.sip import SIPAgent
  from app.ai.tts import warmup as tts_warmup, stream_pcm_8k

Konfiguratsiya app.core.config.Settings'dan kelishi kerak — modullar env'dan
to'g'ridan-to'g'ri o'qiydi (yoki bridge_runner.py'da inject qilamiz).
"""
from . import audio, llm, phonetics, prompts, rtp, sip, stt
from .bridge_v2 import BridgeV2
from .tts import get_greeting_ulaw, stream_pcm_8k, warmup

__all__ = [
    "BridgeV2",
    "audio", "llm", "phonetics", "prompts", "rtp", "sip", "stt",
    "get_greeting_ulaw", "stream_pcm_8k", "warmup",
]
