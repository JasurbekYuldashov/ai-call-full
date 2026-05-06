"""Gemini Live bridge — STT+LLM birlashtirilgan (websocket realtime).

Eski bridge.py asosida — `models/gemini-3.1-flash-live-preview` faqat AUDIO modality
qabul qiladi. Hybrid-da audio chiqishi e'tiborsiz, output_audio_transcription text
Yandex TTS-ga uzatiladi (mukammal o'zbek talaffuz). Full-da Gemini ovozi to'g'ridan
RTP-ga (24kHz → 8kHz μ-law).
"""
import asyncio
import audioop
import logging
import os
import re

from google import genai
from google.genai import types

from .audio import FRAME_BYTES, NoiseGate, decode_g711, upsample_8k_to_16k
from .phonetics import normalize_for_tts
from .sip import SIPAgent
from .speaker_verify import SpeakerGate
from .tts import stream_pcm_8k

log = logging.getLogger('sip')

GEMINI_KEY = os.environ.get('GEMINI_API_KEY', '')
GEMINI_LIVE_MODEL = os.environ.get('GEMINI_LIVE_MODEL', 'models/gemini-3.1-flash-live-preview')

REFRESH_INTERVAL   = 25.0
END_CALL_DRAIN_MAX = 30.0
RTP_OUT_QUEUE_MAX  = 200
TTS_TEXT_QUEUE_MAX = 16
FRAME_INTERVAL     = 0.020

# Mikrofon signali past kelganda gain (audioop.mul). 1.0 = no boost.
# Default 3.0 — 6x baland fon ovozlarni ham VAD threshold-dan o'tkazib yuborardi.
LIVE_INPUT_GAIN = float(os.environ.get('LIVE_INPUT_GAIN', '3.0'))

_SENT_RE  = re.compile(r'[^.!?…\n]*[.!?…\n]+')
_MIN_SENT = 8

_TOOL_NARRATION_RE = re.compile(
    r"(?i)(\bend[_ ]?call\b|\btool[_ ]?call\b|\bfunction[_ ]?call\b"
    r"|yakunlash\s+logic|qo['`']ng['`']iroqni\s+yakunlash"
    r"|\bsabab:|\breason:|\blogic:)"
)

_GOODBYE_RE = re.compile(
    r"(?i)(\bxayr\b|ko['`']rishguncha|yaxshi\s+qoli[mnk]"
    r"|sog['`']?\s*bo['`']ling|salomat\s+bo['`']|hozircha\s+xayr|omon\s+bo['`'])"
)

END_CALL_TOOL = types.Tool(function_declarations=[types.FunctionDeclaration(
    name='end_call',
    description=(
        "Qongiroqni yakunlash. JIM holda chaqiring (parametr nomini ovoz qilmang). "
        "Xayrlash gapingizdan keyin darhol shu funksiyani chaqiring."
    ),
    parameters={
        'type': 'OBJECT',
        'properties': {
            'reason': {'type': 'STRING', 'description': "Yakunlash sababi"},
        },
        'required': ['reason'],
    },
)])


def _split_sentences(buf: str) -> tuple[list[str], str]:
    out: list[str] = []
    pos = 0
    for m in _SENT_RE.finditer(buf):
        chunk = buf[pos:m.end()].strip()
        if len(chunk) >= _MIN_SENT:
            out.append(chunk)
            pos = m.end()
    return out, buf[pos:]


def _pcm24k_to_8k(pcm24k: bytes) -> bytes:
    """24kHz PCM 16-bit → 8kHz PCM 16-bit (audioop.ratecv)."""
    if not pcm24k:
        return b''
    out, _ = audioop.ratecv(pcm24k, 2, 1, 24000, 8000, None)
    return out


class BridgeLive:
    """Gemini Live bridge: hybrid (text+Yandex TTS) yoki full (audio)."""

    def __init__(
        self,
        sip: SIPAgent,
        *,
        mode: str = "hybrid",  # "hybrid" | "full"
        student_context: dict | None = None,
        call_id: str = "",
        system_prompt: str | None = None,
        live_model: str | None = None,
        live_voice: str | None = None,
        tts_config: dict | None = None,
    ):
        if not GEMINI_KEY:
            raise RuntimeError("GEMINI_API_KEY .env da yoq")
        self.sip = sip
        self.mode = mode
        self.call_id = call_id or sip.call_id
        self.system_prompt = system_prompt or "Sen ozbek tilida tabiiy gaplashuvchi yordamchisan."
        self.model = live_model or GEMINI_LIVE_MODEL
        self.voice = live_voice or "Zephyr"
        self.student_context = student_context or {}
        self.tts_config = tts_config or {}

        self.rtp_out: asyncio.Queue[bytes] = asyncio.Queue(maxsize=RTP_OUT_QUEUE_MAX)
        self.tts_text_queue: asyncio.Queue[str] = asyncio.Queue(maxsize=TTS_TEXT_QUEUE_MAX)
        self.ai_end_requested = asyncio.Event()
        self.session = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.tts_gen = 0
        self.bot_goodbye_count = 0
        self.clear_buf_requested = False
        self._stop = asyncio.Event()
        self._session_stop = asyncio.Event()  # joriy session uchun (reconnect-da reset)
        self._resume_handle: str | None = None
        self._reconnect_requested = False

    def _build_config(self) -> types.LiveConnectConfig:
        # VAD sensitivity past — orqa fondagi ovozlardan interrupt kelmasin uchun.
        # prefix_padding_ms (300) + silence_duration_ms (800): qisqa fon ovoz
        # (yo'tal, boshqa odamning bir-ikki so'zi) speech deb hisoblanmaydi.
        cfg_kwargs: dict = {
            "response_modalities": ["AUDIO"],
            "system_instruction": types.Content(
                parts=[types.Part(text=self.system_prompt)], role="user",
            ),
            "output_audio_transcription": types.AudioTranscriptionConfig(),
            "tools": [END_CALL_TOOL],
            "realtime_input_config": types.RealtimeInputConfig(
                automatic_activity_detection=types.AutomaticActivityDetection(
                    start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_LOW,
                    end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_LOW,
                    prefix_padding_ms=int(os.environ.get('LIVE_VAD_PREFIX_MS', '300')),
                    silence_duration_ms=int(os.environ.get('LIVE_VAD_SILENCE_MS', '800')),
                ),
            ),
            # Session resumption — go_away kelganda yangi session-ga handle bilan ulanamiz.
            "session_resumption": types.SessionResumptionConfig(handle=self._resume_handle),
        }
        if self.mode == "full":
            cfg_kwargs["speech_config"] = types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=self.voice),
                ),
            )
        return types.LiveConnectConfig(**cfg_kwargs)

    async def run(self) -> None:
        self.loop = asyncio.get_event_loop()
        client = genai.Client(api_key=GEMINI_KEY, http_options={"api_version": "v1beta"})
        log.info(f"[{self.call_id}] BridgeLive (mode={self.mode}, model={self.model})")

        # Long-lived sip_watch va rtp_out — session reconnect bo'lsa ham ishlaydi.
        long_tasks = [
            asyncio.create_task(self._rtp_out(),        name="live_rtp_out"),
            asyncio.create_task(self._sip_watch(),      name="live_sip_watch"),
            asyncio.create_task(self._ai_end_watcher(), name="live_ai_end"),
        ]
        if self.mode == "hybrid":
            long_tasks.append(asyncio.create_task(self._tts_worker(), name="live_tts_worker"))

        first_session = True
        try:
            while not self._stop.is_set():
                self._session_stop = asyncio.Event()
                self._reconnect_requested = False
                try:
                    async with client.aio.live.connect(model=self.model, config=self._build_config()) as session:
                        self.session = session
                        log.info(
                            f"[{self.call_id}] Gemini Live ulandi"
                            + (f" (resume={self._resume_handle[:12]}…)" if self._resume_handle else "")
                        )

                        # Greeting faqat birinchi session-da (resume bo'lsa kontekst saqlangan).
                        # Live API role="model" client-dan qabul qilmaydi (1008). Shuning uchun
                        # hybrid'da Yandex pre-greeting o'chirilgan — Gemini transcript orqali
                        # bir marta salomlashadi, Yandex sintez qiladi.
                        if first_session:
                            try:
                                await session.send_realtime_input(text="Boshlang")
                                log.info(f"[{self.call_id}] Greeting trigger yuborildi")
                            except Exception as e:
                                log.warning(f"[{self.call_id}] Greeting trigger xato: {e}")
                            first_session = False

                        sess_tasks = [
                            asyncio.create_task(self._rtp_in(),     name="live_rtp_in"),
                            asyncio.create_task(self._gemini_out(), name="live_gemini_out"),
                        ]
                        try:
                            await asyncio.wait(sess_tasks, return_when=asyncio.FIRST_COMPLETED)
                        finally:
                            for t in sess_tasks:
                                t.cancel()
                            await asyncio.gather(*sess_tasks, return_exceptions=True)
                except Exception:
                    log.exception(f"[{self.call_id}] Live session xato — reconnect")

                if self._stop.is_set():
                    break
                if self._reconnect_requested:
                    log.info(f"[{self.call_id}] Reconnecting Live session…")
                    await asyncio.sleep(0.2)
                    continue
                # session normal tugadi (sip yoqlandi yoki shunga oxshash)
                break
        finally:
            for t in long_tasks:
                t.cancel()
            await asyncio.gather(*long_tasks, return_exceptions=True)

    # ─── rtp_in: telefon → Gemini (16kHz) ────────────────────
    async def _rtp_in(self) -> None:
        # NoiseGate: energy-based shovqin gate (silence yuboradi).
        # SpeakerGate: caller ovozini enroll qiladi va boshqa odam ovozlarini
        # silence bilan almashtiradi → Gemini Live VAD interrupt-ni faqat
        # asosiy callerga reaksiya qiladi.
        loop = self.loop
        n = 0
        n_gated = 0
        n_speaker_gated = 0
        gate = NoiseGate()
        sgate = SpeakerGate(call_id=self.call_id)
        while not self._stop.is_set() and not self._session_stop.is_set():
            pt, payload = await loop.run_in_executor(None, self.sip.rtp.recv)
            if not payload or pt < 0:
                await asyncio.sleep(0.005)
                continue
            pcm8 = decode_g711(payload, pt)
            if pcm8 is None:
                continue
            n += 1
            # Mikrofon signali past kelsa, audioop.mul bilan kuchaytiramiz (clip-safe).
            if LIVE_INPUT_GAIN != 1.0:
                try:
                    pcm8 = audioop.mul(pcm8, 2, LIVE_INPUT_GAIN)
                except audioop.error:
                    pass
            # Raw RMS (gain qo'shilgan, NoiseGate-dan oldin)
            if n == 1 or n % 200 == 0:
                import numpy as np
                raw_rms = float(np.sqrt(np.mean(np.frombuffer(pcm8, dtype=np.int16).astype(np.float32) ** 2)))
            gated = gate.process(pcm8)
            if gated is not pcm8:
                n_gated += 1
            pcm8 = gated
            pcm16 = await loop.run_in_executor(None, upsample_8k_to_16k, pcm8)
            pcm16_after = await sgate.process(pcm16)
            if pcm16_after is not pcm16:
                n_speaker_gated += 1
            pcm16 = pcm16_after
            if n == 1 or n % 200 == 0:
                log.info(
                    f"[{self.call_id}] rtp_in #{n} rms={raw_rms:.0f} (gain={LIVE_INPUT_GAIN}x) "
                    f"gated={n_gated}/{n} spk_gated={n_speaker_gated}/{n} enrolled={sgate.enrolled is not None}"
                )
            try:
                await self.session.send_realtime_input(
                    audio=types.Blob(data=pcm16, mime_type="audio/pcm;rate=16000"),
                )
            except Exception:
                log.exception(f"[{self.call_id}] Live audio send xato — reconnect")
                self._reconnect_requested = True
                self._session_stop.set()
                return

    # ─── gemini_out: transcript/audio → TTS yoki RTP ─────────
    async def _gemini_out(self) -> None:
        log.info(f"[{self.call_id}] _gemini_out boshlandi")
        buf = ""
        n_resp = 0
        try:
          # MUHIM: session.receive() har turn-dan keyin async iter tugaydi.
          # Asl bridge.py pattern: outer while True bilan keyingi turn-ni kutish.
          while not self._stop.is_set() and not self._session_stop.is_set():
            async for response in self.session.receive():
                if self._stop.is_set() or self._session_stop.is_set():
                    return
                n_resp += 1

                # Server signals
                ga = getattr(response, "go_away", None)
                if ga:
                    ttl = getattr(ga, "time_left", None)
                    log.info(f"[{self.call_id}] Live go_away (ttl={ttl}) → reconnect")
                    self._reconnect_requested = True
                    self._session_stop.set()
                    return
                sru = getattr(response, "session_resumption_update", None)
                if sru:
                    new_handle = getattr(sru, "new_handle", None)
                    resumable = getattr(sru, "resumable", False)
                    if new_handle and resumable:
                        self._resume_handle = new_handle
                    continue
                if getattr(response, "setup_complete", None):
                    log.info(f"[{self.call_id}] Live setup_complete")
                    continue

                if n_resp <= 5 or n_resp % 50 == 1:
                    log.info(f"[{self.call_id}] live resp #{n_resp} data={bool(getattr(response,'data',None))} text={bool(getattr(response,'text',None))} sc={bool(getattr(response,'server_content',None))}")
                sc = getattr(response, "server_content", None)

                if sc and getattr(sc, "interrupted", False):
                    self._interrupt()
                    buf = ""
                    log.info(f"[{self.call_id}] ⚡ Live interrupt")
                    continue

                if self.ai_end_requested.is_set():
                    continue

                # Full audio mode: data → RTP
                if self.mode == "full" and getattr(response, "data", None):
                    pcm8 = _pcm24k_to_8k(response.data)
                    ulaw = audioop.lin2ulaw(pcm8, 2)
                    try:
                        self.rtp_out.put_nowait(ulaw)
                    except asyncio.QueueFull:
                        try:
                            self.rtp_out.get_nowait()
                            self.rtp_out.put_nowait(ulaw)
                        except asyncio.QueueEmpty:
                            pass

                # Hybrid: transcript → Yandex TTS
                if self.mode == "hybrid" and sc:
                    ot = getattr(sc, "output_transcription", None)
                    if ot and getattr(ot, "text", None):
                        buf += ot.text
                        sentences, buf = _split_sentences(buf)
                        for s in sentences:
                            await self._emit_sentence(s)
                    if getattr(sc, "turn_complete", False) and buf.strip():
                        tail = buf.strip()
                        buf = ""
                        await self._emit_sentence(tail, is_tail=True)

                if getattr(response, "tool_call", None):
                    if self.mode == "hybrid" and buf.strip():
                        tail = buf.strip()
                        buf = ""
                        await self._emit_sentence(tail, is_tail=True)
                    await self._handle_tool_call(response.tool_call)
        except Exception:
            log.exception(f"[{self.call_id}] Live recv xato — reconnect")
            self._reconnect_requested = True
            self._session_stop.set()
            return
        log.info(f"[{self.call_id}] _gemini_out tugadi (n_resp={n_resp})")

    async def _emit_sentence(self, text: str, is_tail: bool = False) -> None:
        if _TOOL_NARRATION_RE.search(text):
            log.info(f"[{self.call_id}] SKIP (tool narration): {text!r}")
            return
        norm = normalize_for_tts(text)
        tag = "tail" if is_tail else "Bot"
        log.info(f"[{self.call_id}] {tag}: {text!r}")
        await self.tts_text_queue.put(norm)
        if _GOODBYE_RE.search(text):
            self.bot_goodbye_count += 1
            if self.bot_goodbye_count >= 2 and not self.ai_end_requested.is_set():
                log.info(f"[{self.call_id}] ⚠ 2x xayr → majburiy yakun")
                self.ai_end_requested.set()

    async def _handle_tool_call(self, tool_call) -> None:
        for fc in tool_call.function_calls:
            log.info(f"[{self.call_id}] tool_call: {fc.name}({fc.args})")
            if fc.name == "end_call":
                try:
                    await self.session.send_tool_response(
                        function_responses=[types.FunctionResponse(
                            id=fc.id, name=fc.name, response={"status": "ending"},
                        )],
                    )
                except Exception as e:
                    log.warning(f"[{self.call_id}] tool resp xato: {e}")
                self.ai_end_requested.set()

    def _interrupt(self) -> None:
        self.tts_gen += 1
        self.bot_goodbye_count = 0
        while not self.tts_text_queue.empty():
            try:
                self.tts_text_queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        while not self.rtp_out.empty():
            try:
                self.rtp_out.get_nowait()
            except asyncio.QueueEmpty:
                break
        self.clear_buf_requested = True

    # ─── tts_worker: text → Yandex stream → ulaw → rtp_out ────
    # ─── ai_end_watcher: end_call → drain → stop ──────────────
    async def _ai_end_watcher(self) -> None:
        await self.ai_end_requested.wait()
        log.info(f"[{self.call_id}] AI end_call — drain (tts_q={self.tts_text_queue.qsize()}, rtp_q={self.rtp_out.qsize()})")
        deadline = self.loop.time() + END_CALL_DRAIN_MAX
        while self.loop.time() < deadline:
            if self.tts_text_queue.empty() and self.rtp_out.qsize() <= 1:
                break
            await asyncio.sleep(0.2)
        # Tail audio: oxirgi frame-lar telefonga yetib borishi uchun kichik pauza
        await asyncio.sleep(0.6)
        log.info(f"[{self.call_id}] AI yakunladi → BYE")
        self._stop.set()
        self._session_stop.set()

    async def _tts_worker(self) -> None:
        while not self._stop.is_set():
            text = await self.tts_text_queue.get()
            my_gen = self.tts_gen
            try:
                await self._stream_tts_to_rtp(text, my_gen)
            except Exception:
                log.exception(f"[{self.call_id}] TTS xato")

    async def _stream_tts_to_rtp(self, text: str, my_gen: int) -> None:
        import threading
        loop = self.loop
        q: asyncio.Queue = asyncio.Queue()

        agent_tts = self.tts_config
        def producer():
            try:
                for chunk in stream_pcm_8k(text, agent_tts=agent_tts):
                    loop.call_soon_threadsafe(q.put_nowait, chunk)
            except Exception as e:
                loop.call_soon_threadsafe(lambda: log.warning(f"TTS producer xato: {e}"))
            finally:
                loop.call_soon_threadsafe(q.put_nowait, None)

        threading.Thread(target=producer, daemon=True).start()

        leftover = b''
        while True:
            chunk = await q.get()
            if chunk is None:
                break
            if self.tts_gen != my_gen:
                continue
            data = leftover + chunk
            cut = len(data) - (len(data) % 2)
            leftover = data[cut:]
            aligned = data[:cut]
            if not aligned:
                continue
            ulaw = audioop.lin2ulaw(aligned, 2)
            await self.rtp_out.put(ulaw)

    # ─── rtp_out: queue → telefon (50 fps) ────────────────────
    async def _rtp_out(self) -> None:
        SILENCE = b'\xff' * FRAME_BYTES
        buf = bytearray()
        loop = self.loop
        while not self._stop.is_set():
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
            self.sip.rtp.send_frame(frame)
            elapsed = loop.time() - t0
            sleep_s = FRAME_INTERVAL - elapsed
            if sleep_s > 0:
                await asyncio.sleep(sleep_s)

    # ─── sip_watch: signaling + 25s session refresh (re-INVITE) ─
    async def _sip_watch(self) -> None:
        loop = self.loop
        agent = self.sip
        last_refresh = loop.time()
        pending_cseq: int | None = None

        while not self._stop.is_set():
            # Session refresh — PBX 30+sek jim bo'lsa call uziladi
            if pending_cseq is None and (loop.time() - last_refresh) >= REFRESH_INTERVAL:
                try:
                    agent.send_reinvite()
                    pending_cseq = agent.cseq
                except Exception as e:
                    log.warning(f"[{self.call_id}] re-INVITE yuborishda xato: {e}")
                    last_refresh = loop.time()

            msg = await loop.run_in_executor(None, agent.recv_one, 2.0)
            if not msg:
                continue

            start = msg.get("start", "")
            cseq_h = msg["headers"].get("cseq", "")

            if start.startswith("BYE"):
                log.info(f"[{self.call_id}] BYE — Live qongiroq tugadi")
                agent.respond_200(msg, with_sdp=False)
                self._stop.set()
                self.ai_end_requested.set()
                return
            if start.startswith("INVITE"):
                log.info(f"[{self.call_id}] re-INVITE (PBX) — 200 OK")
                agent.respond_200(msg, with_sdp=True)
                continue
            if start.startswith("OPTIONS"):
                agent.respond_200(msg, with_sdp=False)
                continue

            if not (start.startswith("SIP/2.0") and "INVITE" in cseq_h):
                continue
            try:
                msg_cseq = int(cseq_h.split()[0])
            except (ValueError, IndexError):
                continue

            code = start.split()[1] if len(start.split()) > 1 else ""
            is_pending = pending_cseq is not None and msg_cseq == pending_cseq

            if code in ("100", "180", "183"):
                continue
            if code == "200":
                if is_pending:
                    agent.invite_resp = msg
                    agent.ack()
                    last_refresh = loop.time()
                    pending_cseq = None
                    log.info(f"[{self.call_id}] Session refresh OK")
                else:
                    agent.ack(cseq_n=msg_cseq)
                continue
            if code == "407" and is_pending:
                agent.ack_error(msg)
                auth = agent._build_auth(
                    msg["headers"].get("proxy-authenticate", ""),
                    "INVITE", f"sip:{agent.target}@{agent.trunk.host}",
                )
                agent.send_reinvite(proxy_auth=auth)
                pending_cseq = agent.cseq
                log.info(f"[{self.call_id}] Session refresh 407 → auth bilan qayta")
                continue
            if is_pending:
                agent.ack_error(msg)
                log.warning(f"[{self.call_id}] Session refresh xato: {start.strip()}")
                pending_cseq = None
                last_refresh = loop.time()
