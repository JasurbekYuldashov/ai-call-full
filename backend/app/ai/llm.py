"""Gemini text chat — oddiy LLM (Live emas), conversation history bilan.

Streaming javob: Gemini bir vaqtda generate qilayotgan matnni chunk-chunk qilib
qaytaradi → biz jumla-jumla Yandex TTS'ga yuborishimiz mumkin.
"""
import logging
import os
import time
from typing import Iterator

from google import genai
from google.genai import types

log = logging.getLogger('sip')

GEMINI_KEY   = os.environ.get('GEMINI_API_KEY', '')
# Live bo'lmagan oddiy text model — Flash tez va arzon
GEMINI_MODEL = os.environ.get('GEMINI_LLM_MODEL', 'gemini-flash-lite-latest')
# Audio + LLM birgalikda model (3.1 audio'ni qabul qiladi, alohida STT shart emas)
GEMINI_AUDIO_MODEL = os.environ.get('GEMINI_AUDIO_MODEL', 'gemini-2.5-flash')


class Conversation:
    """LLM bilan state-ful suhbat. Har 'send' natijasi history'ga qo'shiladi.

    Gemini'ga system_instruction bir marta (constructor'da) beriladi —
    har request'da qayta yuborilmaydi (cache ishlaydi).
    """

    def __init__(self, system_prompt: str, tools: list | None = None):
        if not GEMINI_KEY:
            raise RuntimeError("GEMINI_API_KEY .env da yo'q")
        self.client = genai.Client(api_key=GEMINI_KEY)
        self.system_prompt = system_prompt
        self.history: list[types.Content] = []
        self.tools = tools or []

    def _config(self) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=self.system_prompt,
            tools=self.tools or None,
            temperature=0.7,
            # Tezroq javob uchun output qisqaroq (telefon suhbati: 1-3 jumla yetar)
            max_output_tokens=200,
            # thinking budget=0 — Flash-Lite'da thinking yoq, lekin xavfsizlik uchun
            thinking_config=types.ThinkingConfig(thinking_budget=0),
        )

    def send(self, user_text: str) -> str:
        """Sinxron — user text → bot text (to'liq kelguncha kutadi)."""
        self.history.append(types.Content(
            role='user', parts=[types.Part(text=user_text)],
        ))
        t0 = time.perf_counter()
        response = self.client.models.generate_content(
            model=GEMINI_MODEL,
            contents=self.history,
            config=self._config(),
        )
        dt = (time.perf_counter() - t0) * 1000
        text = (response.text or '').strip()
        log.info(f"LLM: {dt:.0f}ms, {len(text)} char → {text[:80]!r}")

        self.history.append(types.Content(
            role='model', parts=[types.Part(text=text)],
        ))
        return text

    def send_stream(self, user_text: str) -> Iterator[str]:
        """Streaming — text chunk-chunk yield qilinadi (jumla-jumla TTS uchun).

        Oxirida butun javob history'ga qo'shiladi.
        """
        self.history.append(types.Content(
            role='user', parts=[types.Part(text=user_text)],
        ))
        t0 = time.perf_counter()
        ttfb = None
        full = []
        stream = self.client.models.generate_content_stream(
            model=GEMINI_MODEL,
            contents=self.history,
            config=self._config(),
        )
        for chunk in stream:
            piece = (chunk.text or '')
            if not piece:
                continue
            if ttfb is None:
                ttfb = (time.perf_counter() - t0) * 1000
                log.debug(f"LLM TTFB: {ttfb:.0f}ms")
            full.append(piece)
            yield piece
        text = ''.join(full).strip()
        total = (time.perf_counter() - t0) * 1000
        log.debug(f"LLM stream: {total:.0f}ms, {len(text)} char")
        self.history.append(types.Content(
            role='model', parts=[types.Part(text=text)],
        ))

    def reset(self) -> None:
        self.history.clear()

    # ─── Audio input → bot text (alohida STT shart emas) ──────
    def send_audio_stream(self, pcm_wav_bytes: bytes, mime: str = 'audio/wav') -> Iterator[str]:
        """User audiosini to'g'ridan-to'g'ri Gemini'ga yuboradi → bot text streaming.

        history'ga audio o'rniga model'ning ASR transcripti qo'shilmaydi —
        biz oddiy '[user audio]' placeholder ishlatamiz, javob esa tekstli.
        Bu turn boundary aniq bo'lganda eng oddiy yondashuv.
        """
        # User turn ni history'ga audio sifatida qo'shamiz
        self.history.append(types.Content(
            role='user',
            parts=[types.Part(inline_data=types.Blob(data=pcm_wav_bytes, mime_type=mime))],
        ))

        t0 = time.perf_counter()
        ttfb = None
        full = []
        stream = self.client.models.generate_content_stream(
            model=GEMINI_AUDIO_MODEL,
            contents=self.history,
            config=self._config(),
        )
        for chunk in stream:
            piece = (chunk.text or '')
            if not piece:
                continue
            if ttfb is None:
                ttfb = (time.perf_counter() - t0) * 1000
                log.debug(f"LLM(audio) TTFB: {ttfb:.0f}ms")
            full.append(piece)
            yield piece
        text = ''.join(full).strip()
        total = (time.perf_counter() - t0) * 1000
        log.debug(f"LLM(audio) stream: {total:.0f}ms, {len(text)} char")
        self.history.append(types.Content(
            role='model', parts=[types.Part(text=text)],
        ))
