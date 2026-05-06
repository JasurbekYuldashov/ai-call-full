"""Bridge v2 — STT → LLM (text) → TTS arxitekturasi (Gemini Live o'rnida).

Oqim:
  Telefon RTP → G.711 decode → PCM 8k → NoiseGate+TurnDetector →
  User turn (audio buf) → STT → user_text → LLM stream → jumla chunklar →
  Phonetics normalize → Yandex TTS → PCM 8k → µ-law → rtp_out

Asosiy komponentlar:
  - TurnDetector: energy-based VAD + hangover, silence N ms dan keyin turn tugaydi
  - Interrupt: user gapirsa, bot audiosi (rtp_out + tts_text_queue) tozalanadi
  - Greeting: cached "Assalomu alaykum!" call boshida darhol chiqadi
  - end_call: bot textda "end_call" yoki 2 xayrlash → majburiy BYE
"""
import asyncio
import audioop
import logging
import os
import re
import time
from dataclasses import dataclass

import numpy as np

from .audio import (
    FRAME_BYTES, NoiseGate, decode_g711, upsample_8k_to_16k,
)
import io
import wave

from .llm import Conversation
from .phonetics import normalize_for_tts
from .prompts import build_call_prompt
from .sip import SIPAgent
from .stt import transcribe_pcm8k
from .tts import get_greeting_ulaw, stream_pcm_8k

log = logging.getLogger('sip')


# ─── Turn detection sozlamalari ───────────────────────────────
# User turn tugadi deb hisoblaymiz: N ta frame silence (20ms/frame).
TURN_SILENCE_MS   = int(os.environ.get('TURN_SILENCE_MS', '800'))
TURN_MIN_MS       = int(os.environ.get('TURN_MIN_MS', '500'))    # qisqa noise/kashka turnlarni tashlaymiz
TURN_MAX_MS       = int(os.environ.get('TURN_MAX_MS', '30000'))  # max 30s bir turn

FRAME_MS          = 20
SILENCE_FRAMES    = TURN_SILENCE_MS // FRAME_MS
MIN_TURN_FRAMES   = TURN_MIN_MS // FRAME_MS

# Interrupt sensitivity — user gapirgani haqida qarorga qanchadan keyin ishonamiz
INTERRUPT_FRAMES  = int(os.environ.get('INTERRUPT_FRAMES', '4'))  # 80ms (bot jim)
# Bot gapirayotganda echo-loop oldini olish uchun:
INTERRUPT_FRAMES_WHILE_BOT = int(os.environ.get('INTERRUPT_FRAMES_WHILE_BOT', '40'))  # 800ms
# Bot gapirayotganda interrupt threshold-ni shuncha barobarga oshirish (echo amplitudasi past)
BARGE_IN_RMS_MULT = float(os.environ.get('BARGE_IN_RMS_MULT', '2.5'))

# Pre-buffer (speech tasdiqlangungacha) — boshini saqlash uchun.
# 25 frame × 20ms = 500ms. User gap'ining birinchi yarim sekundini qoplaydi.
PRE_BUF_FRAMES    = int(os.environ.get('PRE_BUF_FRAMES', '25'))
# Hangover (speech tugagandan keyin shuncha frame buferda silence ushlaydi —
# oxirgi tovush tugashini kutadi). 15 frame × 20ms = 300ms.
TAIL_PAD_FRAMES   = int(os.environ.get('TAIL_PAD_FRAMES', '15'))

# Bridge sozlamalari
RTP_OUT_QUEUE_MAX = 400
FRAME_INTERVAL    = 0.020
REFRESH_INTERVAL  = 25.0
END_CALL_DRAIN_MAX = 30.0

# Jumla chegarasi
_SENT_RE  = re.compile(r'[^.!?…\n]*[.!?…\n]+')
_MIN_SENT = 8


def _split_sentences(buf: str) -> tuple[list[str], str]:
    out: list[str] = []
    pos = 0
    for m in _SENT_RE.finditer(buf):
        chunk = buf[pos:m.end()].strip()
        if len(chunk) >= _MIN_SENT:
            out.append(chunk)
            pos = m.end()
    return out, buf[pos:]


# end_call patternlari — text ichidan topib chaqiriqni yakunlash
_END_CALL_RE = re.compile(r"(?i)\bend[_ ]?call\b")
_GOODBYE_RE = re.compile(
    r"(?i)("
    r"\bxayr\b"
    r"|ko['`']rishguncha"
    r"|yaxshi\s+qoli"
    r"|sog['`']\s*bo['`']ling"
    r"|salomat\s+bo"
    r"|hozircha\s+xayr"
    r"|omon\s+bo"
    r")"
)


@dataclass
class UserTurn:
    pcm8: bytes
    duration_ms: float


def _pcm8k_to_wav(pcm8k: bytes) -> bytes:
    """PCM 16-bit 8kHz mono → WAV container (in-memory)."""
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(pcm8k)
    return buf.getvalue()


def _echo_overlap(user_text: str, bot_text: str) -> float:
    """STT natijasidagi so'zlarning qanchasi bot oxirgi gapida bor (0..1)."""
    if not user_text or not bot_text:
        return 0.0
    u = {w.strip(".,!?'\"") for w in user_text.lower().split() if len(w) >= 3}
    b = set(bot_text.lower().split())
    if not u:
        return 0.0
    return sum(1 for w in u if w in b) / len(u)


def _trim_silence(pcm8k: bytes, threshold: int = 400, pad_ms: int = 100) -> bytes:
    """Boshi va oxiridagi silence pauzalarni olib tashlaydi (Gemini token tejash).

    threshold — int16 RMS (~ -38 dBFS).
    pad_ms — gap atrofida saqlanadigan margin.
    """
    if len(pcm8k) < 320:
        return pcm8k
    samples = np.frombuffer(pcm8k, dtype=np.int16).astype(np.float32)
    # 20ms = 160 samples; har frame'ning RMS'ini hisoblaymiz
    n = len(samples) // 160
    if n < 2:
        return pcm8k
    rms = np.sqrt(np.mean(samples[:n*160].reshape(n, 160) ** 2, axis=1))
    speech = rms >= threshold
    if not speech.any():
        return pcm8k
    first = max(0, int(np.argmax(speech)) - pad_ms // 20)
    last = min(n, int(n - np.argmax(speech[::-1])) + pad_ms // 20)
    trimmed = samples[first*160:last*160].astype(np.int16).tobytes()
    return trimmed if len(trimmed) >= 320 else pcm8k


# ══════════════════════════════════════════════════════════════
# BridgeV2
# ══════════════════════════════════════════════════════════════
class BridgeV2:
    """STT → LLM → TTS pipeline bilan SIP call bridge."""

    def __init__(
        self,
        agent: SIPAgent,
        student_context: dict | None = None,
        call_id: str = '',
        system_prompt: str | None = None,
        tts_config: dict | None = None,
    ):
        self.agent = agent
        self.student_context = student_context or {}
        self.call_id = call_id
        self._custom_system_prompt = (system_prompt or '').strip() or None
        self.tts_config = tts_config or {}

        # Queues
        self.rtp_out: asyncio.Queue[bytes] = asyncio.Queue(maxsize=RTP_OUT_QUEUE_MAX)
        self.turn_queue: asyncio.Queue[UserTurn] = asyncio.Queue(maxsize=4)

        # Events / state
        self.ai_end_requested = asyncio.Event()
        self.loop: asyncio.AbstractEventLoop = None  # type: ignore[assignment]
        self.rtp_buf_size = 0
        self.clear_buf_requested = False

        # Speech state
        self._interrupt_flag = False   # user gapiryapti (bot audio to'xtasin)
        self._bot_speaking = False     # hozir TTS rtp_out ga yuborilmoqda
        self._last_bot_text = ''       # echo aniqlash uchun bot oxirgi gapi

        # Conversation
        self.convo: Conversation | None = None
        self.bot_goodbye_count = 0

    def _system_prompt(self) -> str:
        # 1) Agent.system_prompt mavjud bo'lsa — uni ishlatamiz (DB'dan)
        # 2) Aks holda — student context bilan default outbound call prompt
        if self._custom_system_prompt:
            return self._custom_system_prompt
        return build_call_prompt(self.student_context or {}, phone=self.agent.target)

    async def run(self):
        self.loop = asyncio.get_event_loop()
        log.info(f"[{self.call_id}] BridgeV2 boshlandi (STT→LLM→TTS)")

        self.convo = Conversation(self._system_prompt())

        # Greeting: cached audio + trigger first LLM response
        self._inject_cached_greeting()
        # Birinchi LLM response — user hali gapirmagan, lekin bot o'zini tanishtirishi kerak
        asyncio.create_task(self._initial_bot_turn(), name='initial_bot')

        tasks = [
            asyncio.create_task(self._rtp_in(),         name='rtp_in'),
            asyncio.create_task(self._turn_proc(),      name='turn_proc'),
            asyncio.create_task(self._rtp_out_task(),   name='rtp_out'),
            asyncio.create_task(self._sip_watch(),      name='sip_watch'),
            asyncio.create_task(self._ai_end_watcher(), name='ai_end'),
        ]
        try:
            done, pending = await asyncio.wait(
                tasks, return_when=asyncio.FIRST_COMPLETED,
            )
            for t in done:
                exc = t.exception()
                if exc:
                    log.error(
                        f"[{self.call_id}] Task '{t.get_name()}' xatosi: "
                        f"{type(exc).__name__}: {exc}",
                    )
                else:
                    log.info(
                        f"[{self.call_id}] Task '{t.get_name()}' tugadi (yakun signali)",
                    )
        finally:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    def _inject_cached_greeting(self) -> None:
        try:
            ulaw = get_greeting_ulaw()
        except Exception as e:
            log.warning(f"[{self.call_id}] Greeting xato: {e}")
            return
        if not ulaw:
            return
        CHUNK = 1024
        for i in range(0, len(ulaw), CHUNK):
            try:
                self.rtp_out.put_nowait(ulaw[i:i + CHUNK])
            except asyncio.QueueFull:
                break
        log.info(f"[{self.call_id}] Cached greeting injected: {len(ulaw)}B ({len(ulaw)/8000:.1f}s)")

    async def _initial_bot_turn(self) -> None:
        """Greeting chiqqandan keyin bot o'zini tanishtiradi (student-specific)."""
        # "Boshlang" trigger — LLM'ga birinchi gapini ayt
        await self._bot_respond("Suhbatni boshlang (greeting allaqachon aytildi).")

    # ─── RTP in: telefon → PCM → VAD → turn buf ───────────────
    async def _rtp_in(self) -> None:
        loop = self.loop
        from .audio import _GATE_THRESHOLD

        user_buf = bytearray()
        pre_buf  = bytearray()  # speech confirm bo'lmasidan oldin buferlash
        speaking = False
        silence_frames = 0
        speech_frames = 0
        n_recv = 0
        MAX_BUF_BYTES = (TURN_MAX_MS // 1000) * 8000 * 2

        while True:
            pt, payload = await loop.run_in_executor(None, self.agent.rtp.recv)
            if not payload:
                await asyncio.sleep(0.005)
                continue
            n_recv += 1

            pcm8 = decode_g711(payload, pt)
            if pcm8 is None:
                continue

            # Raw energy-based VAD (gate hangover emas, real-time)
            samples = np.frombuffer(pcm8, dtype=np.int16).astype(np.float32)
            rms = float(np.sqrt(np.mean(samples * samples))) if samples.size else 0.0
            # Bot gapirayotganda echo-loop: threshold-ni oshiramiz, kop frame talab qilamiz
            bot_active = self._bot_speaking or not self.rtp_out.empty()
            effective_threshold = _GATE_THRESHOLD * (BARGE_IN_RMS_MULT if bot_active else 1.0)
            required_frames = INTERRUPT_FRAMES_WHILE_BOT if bot_active else INTERRUPT_FRAMES
            is_speech = rms >= effective_threshold

            if is_speech:
                speech_frames += 1
                silence_frames = 0
                if not speaking:
                    # Pre-buffer: oxirgi PRE_BUF_FRAMES ta frame'ni saqlaymiz (boshini yo'qotmaslik)
                    pre_buf.extend(pcm8)
                    max_pre_bytes = PRE_BUF_FRAMES * FRAME_BYTES * 2
                    if len(pre_buf) > max_pre_bytes:
                        del pre_buf[:len(pre_buf) - max_pre_bytes]

                    if speech_frames >= required_frames:
                        # Turn boshlanishi tasdiqlandi
                        if bot_active:
                            log.info(f"[{self.call_id}] ⚡ User interrupt (rms={rms:.0f} thr={effective_threshold:.0f})")
                            self._interrupt()
                        speaking = True
                        user_buf.clear()
                        user_buf.extend(pre_buf)  # 500ms gap boshini saqlaymiz
                        pre_buf.clear()
                else:
                    user_buf.extend(pcm8)
                    if len(user_buf) >= MAX_BUF_BYTES:
                        log.warning(f"[{self.call_id}] Turn max uzunlik — finalize")
                        self._finalize_turn(bytes(user_buf))
                        speaking = False
                        user_buf.clear()
                        silence_frames = 0
            else:
                speech_frames = 0
                # Pre-buffer'ni saqlaymiz — silence ham bufer ichida bo'lsin (user pauza qilsa)
                pre_buf.extend(pcm8)
                max_pre_bytes = PRE_BUF_FRAMES * FRAME_BYTES * 2
                if len(pre_buf) > max_pre_bytes:
                    del pre_buf[:len(pre_buf) - max_pre_bytes]

                if speaking:
                    user_buf.extend(pcm8)  # speaking davomida silence ham buferda (pauza ichida)
                    silence_frames += 1
                    if silence_frames >= SILENCE_FRAMES:
                        # Tail pad: oxirgi tovushlarning quyrug'ini ham qo'shamiz
                        # (silence_frames orqali allaqachon TAIL_PAD ham saqlanadi, baribir extra)
                        self._finalize_turn(bytes(user_buf))
                        speaking = False
                        user_buf.clear()
                        silence_frames = 0

            if n_recv % 500 == 1:
                log.debug(f"[{self.call_id}] RTP ← {n_recv} frame (speaking={speaking})")

    def _finalize_turn(self, audio: bytes) -> None:
        duration_ms = len(audio) / 16.0  # 16 bayt = 1ms at PCM 16-bit 8kHz
        if duration_ms < TURN_MIN_MS:
            log.info(f"[{self.call_id}] Turn qisqa ({duration_ms:.0f}ms), tashlandi")
            return
        # Diagnostik: bot o'sha paytda gapiryaptimi?
        bot_state = "BOT GAPIRYAPTI" if self._bot_speaking else "bot jim"
        log.info(f"[{self.call_id}] User turn: {duration_ms:.0f}ms audio  [{bot_state}]")

        # Yangi turn keldi: bot hali javob ishlab chiqayotgan bo'lsa eski LLM/TTS-ni
        # darhol bekor qilamiz va eski queue-dagi pending turn-larni tashlaymiz.
        # Sabab: foydalanuvchi yangi gap aytdi, oldingi javob endi kontekstdan chiqdi.
        if self._bot_speaking or not self.turn_queue.empty():
            log.info(f"[{self.call_id}] ↻ Yangi turn keldi — eski LLM/TTS bekor")
            self._interrupt()
            # pending turn-larni queue-dan olib tashlaymiz (faqat eng so'nggisi qoladi)
            while not self.turn_queue.empty():
                try:
                    self.turn_queue.get_nowait()
                    self.turn_queue.task_done()
                except asyncio.QueueEmpty:
                    break

        try:
            self.turn_queue.put_nowait(UserTurn(audio, duration_ms))
        except asyncio.QueueFull:
            log.warning(f"[{self.call_id}] turn_queue to'la — turn tashlandi")

    # ─── Turn processor: audio → STT(Koyiljon) → LLM(text) → TTS ──
    async def _turn_proc(self) -> None:
        while True:
            turn = await self.turn_queue.get()
            if self.ai_end_requested.is_set():
                continue

            # Silence TRIM o'chirildi — STT bosh/oxirini kesib yuboryapti edi.
            # Pre-buffer (500ms) va silence_frames (800ms tail) gapni to'liq saqlaydi.
            audio = turn.pcm8

            # 1) STT
            t_turn = time.perf_counter()
            try:
                result = await self.loop.run_in_executor(
                    None, transcribe_pcm8k, audio,
                )
                user_text = (result.get('text') or '').strip()
            except Exception:
                log.exception(f"[{self.call_id}] STT xato")
                continue
            stt_ms = (time.perf_counter() - t_turn) * 1000
            if not user_text or len(user_text) < 2:
                log.info(f"[{self.call_id}] STT bo'sh ({turn.duration_ms:.0f}ms audio) — tashlandi")
                continue

            # Echo diagnostika: STT bot oxirgi gapidagi so'zlardan qanchasini topdi?
            echo_score = _echo_overlap(user_text, self._last_bot_text)
            if echo_score >= 0.5:
                log.warning(
                    f"[{self.call_id}] EHTIMOL ECHO ({echo_score:.0%}): "
                    f"STT={user_text!r}  bot oxirgi: {self._last_bot_text[-80:]!r}"
                )

            # 2) LLM (text) + TTS
            self._last_turn_t0 = t_turn
            self._last_stt_ms = stt_ms
            self._last_user_text = user_text
            await self._bot_respond(user_text)

    async def _bot_respond_from_audio(self, wav_bytes: bytes) -> None:
        """User WAV audiosini Gemini'ga to'g'ridan beradi (audio→text), keyin TTS."""
        await self._stream_response(
            stream_factory=lambda: self.convo.send_audio_stream(wav_bytes, 'audio/wav'),
            label='audio',
        )

    async def _bot_respond(self, user_text: str) -> None:
        """Text input → LLM stream → TTS (initial bot turn uchun ishlatiladi)."""
        await self._stream_response(
            stream_factory=lambda: self.convo.send_stream(user_text),
            label='text',
        )

    async def _stream_response(self, stream_factory, label: str) -> None:
        """LLM streaming javobini olib jumla-jumla TTS ga yuboradi."""
        if not self.convo:
            return
        self._bot_speaking = True
        self._interrupt_flag = False

        buf = ''
        full_text: list[str] = []
        t0 = time.perf_counter()
        sentences_sent = 0

        try:
            stream = stream_factory()

            def next_piece():
                try:
                    return next(stream)
                except StopIteration:
                    return None

            while True:
                piece = await self.loop.run_in_executor(None, next_piece)
                if piece is None:
                    break
                if self._interrupt_flag:
                    log.info(f"[{self.call_id}] LLM stream to'xtatildi (interrupt)")
                    break
                buf += piece
                full_text.append(piece)
                sentences, buf = _split_sentences(buf)
                for s in sentences:
                    if self._interrupt_flag:
                        break
                    await self._synth_and_queue(s)
                    sentences_sent += 1

            if not self._interrupt_flag and buf.strip():
                await self._synth_and_queue(buf.strip())
                sentences_sent += 1

            full_reply = ''.join(full_text).strip()
            total_ms = (time.perf_counter() - t0) * 1000
            stt_ms = getattr(self, '_last_stt_ms', None)
            user_text = getattr(self, '_last_user_text', None)
            turn_t0 = getattr(self, '_last_turn_t0', None)
            if stt_ms is not None and user_text and turn_t0 is not None:
                e2e_ms = (time.perf_counter() - turn_t0) * 1000
                log.info(
                    f"[{self.call_id}] User: {user_text!r} → Bot: {full_reply!r} "
                    f"| STT {stt_ms:.0f}ms + LLM/TTS {total_ms:.0f}ms = {e2e_ms:.0f}ms ({sentences_sent} jumla)"
                )
                self._last_turn_t0 = None
            else:
                log.info(
                    f"[{self.call_id}] Bot ({label}, {total_ms:.0f}ms, "
                    f"{sentences_sent} jumla): {full_reply!r}"
                )

            if _END_CALL_RE.search(full_reply):
                log.info(f"[{self.call_id}] 'end_call' aniqlandi")
                self.ai_end_requested.set()
            elif _GOODBYE_RE.search(full_reply):
                self.bot_goodbye_count += 1
                log.info(f"[{self.call_id}] Bot xayrlashdi ({self.bot_goodbye_count}/2)")
                if self.bot_goodbye_count >= 2:
                    self.ai_end_requested.set()
        except Exception as e:
            log.exception(f"[{self.call_id}] LLM/TTS xato")
            msg = str(e)
            if '429' in msg or 'RESOURCE_EXHAUSTED' in msg or 'quota' in msg.lower():
                try:
                    await self._synth_and_queue("Kechirasiz, biroz kutib turing.")
                except Exception:
                    pass
        finally:
            self._bot_speaking = False

    async def _synth_and_queue(self, text: str) -> None:
        """Bitta jumlani Yandex TTS orqali sintez qilib rtp_out queue'ga yozadi."""
        norm = normalize_for_tts(text)
        self._last_bot_text = (self._last_bot_text + ' ' + text).strip()[-500:]
        log.debug(f"[{self.call_id}] Bot jumla: {text!r}" + (f" → {norm!r}" if norm != text else ''))

        # _END_CALL_RE / tool-call narration matnlari — TTS'ga bermaymiz
        if _END_CALL_RE.search(norm):
            return

        agent_tts = self.tts_config
        def producer():
            try:
                for chunk in stream_pcm_8k(norm, agent_tts=agent_tts):
                    if self._interrupt_flag:
                        break
                    self.loop.call_soon_threadsafe(self._push_tts_chunk, chunk)
            except Exception as e:
                err_msg = f"[{self.call_id}] TTS producer xato: {type(e).__name__}: {e}"
                self.loop.call_soon_threadsafe(log.warning, err_msg)

        import threading
        th = threading.Thread(target=producer, daemon=True)
        th.start()
        # Wait producer (bu thread bir necha yuz ms ishlaydi)
        await self.loop.run_in_executor(None, th.join)

    def _push_tts_chunk(self, pcm8: bytes) -> None:
        """PCM 8k → µ-law → rtp_out queue."""
        if self._interrupt_flag:
            return
        # 16-bit aligned
        cut = len(pcm8) - (len(pcm8) % 2)
        if cut == 0:
            return
        ulaw = audioop.lin2ulaw(pcm8[:cut], 2)
        try:
            self.rtp_out.put_nowait(ulaw)
        except asyncio.QueueFull:
            pass

    # ─── Interrupt ────────────────────────────────────────────
    def _interrupt(self) -> None:
        self._interrupt_flag = True
        self.bot_goodbye_count = 0
        # Queue'larni tozalash
        while not self.rtp_out.empty():
            try:
                self.rtp_out.get_nowait()
            except asyncio.QueueEmpty:
                break
        self.clear_buf_requested = True

    # ─── RTP out: queue → telefon (50 fps) ────────────────────
    async def _rtp_out_task(self) -> None:
        SILENCE = b'\xff' * FRAME_BYTES
        buf     = bytearray()
        n_sent  = 0
        loop    = self.loop

        while True:
            t0 = loop.time()

            if self.clear_buf_requested:
                buf.clear()
                self.clear_buf_requested = False

            while True:
                try:
                    buf.extend(self.rtp_out.get_nowait())
                except asyncio.QueueEmpty:
                    break

            if len(buf) >= FRAME_BYTES:
                frame = bytes(buf[:FRAME_BYTES])
                del buf[:FRAME_BYTES]
            else:
                frame = SILENCE

            self.agent.rtp.send_frame(frame)
            self.rtp_buf_size = len(buf)
            n_sent += 1
            if n_sent % 500 == 1:
                log.debug(f"[{self.call_id}] RTP → {n_sent} frame (buf={len(buf)}B)")

            await asyncio.sleep(max(0.001, FRAME_INTERVAL - (loop.time() - t0)))

    # ─── SIP signaling ────────────────────────────────────────
    async def _sip_watch(self) -> None:
        loop         = self.loop
        agent        = self.agent
        last_refresh = loop.time()
        pending_cseq: int | None = None

        while True:
            if pending_cseq is None and (loop.time() - last_refresh) >= REFRESH_INTERVAL:
                agent.send_reinvite()
                pending_cseq = agent.cseq

            msg = await loop.run_in_executor(None, agent.recv_one, 2.0)
            if not msg:
                continue

            start  = msg['start']
            cseq_h = msg['headers'].get('cseq', '')

            if start.startswith('BYE'):
                log.info(f"[{self.call_id}] BYE — qo'ng'iroq tugadi")
                agent.respond_200(msg, with_sdp=False)
                return
            if start.startswith('INVITE'):
                log.info(f"[{self.call_id}] re-INVITE — 200 OK")
                agent.respond_200(msg, with_sdp=True)
                continue
            if start.startswith('OPTIONS'):
                agent.respond_200(msg, with_sdp=False)
                continue

            if not (start.startswith('SIP/2.0') and 'INVITE' in cseq_h):
                continue
            try:
                msg_cseq = int(cseq_h.split()[0])
            except (ValueError, IndexError):
                continue

            code       = start.split()[1] if len(start.split()) > 1 else ''
            is_pending = pending_cseq is not None and msg_cseq == pending_cseq

            if code in ('100', '180', '183'):
                continue
            if code == '200':
                if is_pending:
                    agent.invite_resp = msg
                    agent.ack()
                    last_refresh = loop.time()
                    pending_cseq = None
                else:
                    agent.ack(cseq_n=msg_cseq)
                continue
            if code == '407' and is_pending:
                agent.ack_error(msg)
                auth = agent._build_auth(
                    msg['headers'].get('proxy-authenticate', ''),
                    'INVITE', f'sip:{agent.target}@{agent.trunk.host}',
                )
                agent.send_reinvite(proxy_auth=auth)
                pending_cseq = agent.cseq
                continue
            if is_pending:
                agent.ack_error(msg)
                pending_cseq = None
                last_refresh = loop.time()

    # ─── ai_end watcher ───────────────────────────────────────
    async def _ai_end_watcher(self) -> None:
        await self.ai_end_requested.wait()
        log.info(f"[{self.call_id}] AI yakunlashga tayyor — buf drain kutilmoqda")
        deadline = self.loop.time() + END_CALL_DRAIN_MAX
        while self.loop.time() < deadline:
            if self.rtp_buf_size <= FRAME_BYTES:
                break
            await asyncio.sleep(0.2)
        await asyncio.sleep(0.5)
        log.info(f"[{self.call_id}] AI yakunladi")
