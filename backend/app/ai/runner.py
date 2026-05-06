"""Call runner — DB Call rowiga BridgeV2'ni ulaydi.

Vazifalari:
  1) Call DB rowini yangilash (status, started_at, ended_at, transcript, duration)
  2) CallEvent rowlari yozish (audit)
  3) WS pub: ws_manager.publish() har voqea uchun
  4) Webhook trigger: webhook_worker.deliver_webhook() ARQ orqali

call_worker.dial_call() shu modulga ulanadi.
"""
import asyncio
import logging
import time
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt_secret
from app.core.db import SessionLocal
from app.models import Agent, Call, CallEvent, CallStatus
from app.models.sip_trunk import SipTrunk
from app.services.webhook_service import emit_event
from app.ws.manager import manager as ws_manager

from .bridge_live import BridgeLive
from .bridge_v2 import BridgeV2 as Bridge
from .sip import SIPAgent, TrunkConfig

log = logging.getLogger("ai.runner")


class CallRunner:
    """Bitta Call DB rowini boshidan oxirigacha yuritadi."""

    def __init__(self, call_id: int) -> None:
        self.call_id = call_id

    async def run(self) -> None:
        async with SessionLocal() as db:
            call = await db.get(Call, self.call_id)
            if not call:
                log.error("Call %d topilmadi", self.call_id)
                return
            agent = await db.get(Agent, call.agent_id)
            if not agent:
                await self._fail(db, call, "Agent topilmadi")
                return

            trunk_row = (
                await db.execute(
                    select(SipTrunk)
                    .where(SipTrunk.organization_id == call.organization_id)
                    .where(SipTrunk.is_active.is_(True))
                    .order_by(SipTrunk.id.desc())
                    .limit(1),
                )
            ).scalar_one_or_none()
            if not trunk_row:
                await self._fail(db, call, "SIP trunk konfig topilmadi (org)")
                return
            trunk_cfg = TrunkConfig(
                host=trunk_row.host,
                port=trunk_row.port,
                username=trunk_row.username,
                password=decrypt_secret(trunk_row.password_enc),
                caller_id=trunk_row.caller_id,
            )

            await self._publish(call, "call.dialing", {"phone": call.phone})
            call.status = CallStatus.DIALING.value
            call.started_at = datetime.now(UTC)
            await self._event(db, call, "call.dialing", {"phone": call.phone})
            await db.commit()

            sip_agent: SIPAgent | None = None
            try:
                sip_agent = await asyncio.to_thread(self._setup_sip, call.phone, trunk_cfg)

                call.status = CallStatus.IN_PROGRESS.value
                call.answered_at = datetime.now(UTC)
                await db.commit()
                await self._publish(call, "call.answered", {"phone": call.phone})

                # Pipeline mode tanlash
                mode = (agent.pipeline_mode or "classic").lower()
                tts_cfg = agent.tts_config or {}
                if mode == "live_hybrid":
                    bridge = BridgeLive(
                        sip_agent,
                        mode="hybrid",
                        student_context=call.context or {},
                        call_id=call.external_id,
                        system_prompt=agent.system_prompt or None,
                        live_model=agent.live_model,
                        live_voice=agent.live_voice,
                        tts_config=tts_cfg,
                    )
                elif mode == "live_full_audio":
                    bridge = BridgeLive(
                        sip_agent,
                        mode="full",
                        student_context=call.context or {},
                        call_id=call.external_id,
                        system_prompt=agent.system_prompt or None,
                        live_model=agent.live_model,
                        live_voice=agent.live_voice,
                        tts_config=tts_cfg,
                    )
                else:
                    bridge = Bridge(
                        sip_agent,
                        student_context=call.context or {},
                        call_id=call.external_id,
                        system_prompt=agent.system_prompt or None,
                        tts_config=tts_cfg,
                    )
                log.info("Call %d pipeline=%s", self.call_id, mode)
                await bridge.run()

                # Tugash
                call.status = CallStatus.COMPLETED.value
                call.ended_at = datetime.now(UTC)
                call.duration_sec = (call.ended_at - call.started_at).total_seconds()
                await db.commit()
                await self._publish(
                    call, "call.ended",
                    {"status": "completed", "duration": call.duration_sec},
                )
            except Exception as e:
                log.exception("Call %d xato", self.call_id)
                await self._fail(db, call, str(e))
            finally:
                if sip_agent:
                    try:
                        sip_agent.bye()
                    except Exception:
                        pass
                    sip_agent.close()

    def _setup_sip(self, phone: str, trunk_cfg: TrunkConfig) -> SIPAgent:
        agent = SIPAgent(phone, trunk=trunk_cfg)
        agent.register()
        agent.invite()
        agent.ack()
        agent.rtp.nat_hole_punch(5)
        return agent

    async def _fail(self, db: AsyncSession, call: Call, error: str) -> None:
        call.status = CallStatus.FAILED.value
        call.ended_at = datetime.now(UTC)
        if call.started_at:
            call.duration_sec = (call.ended_at - call.started_at).total_seconds()
        call.error = error
        await self._event(db, call, "call.failed", {"error": error})
        await db.commit()
        await self._publish(call, "call.failed", {"error": error})

    async def _event(
        self, db: AsyncSession, call: Call, type_: str, payload: dict[str, Any],
    ) -> None:
        db.add(CallEvent(call_id=call.id, type=type_, payload=payload))

    async def _publish(self, call: Call, type_: str, payload: dict[str, Any]) -> None:
        body = {
            "type": type_,
            "call_id": call.id,
            "external_id": call.external_id,
            "phone": call.phone,
            "agent_id": call.agent_id,
            **payload,
        }
        await ws_manager.publish(body)
        # Webhook eventlar (final holatlar)
        if type_ in ("call.ended", "call.failed", "call.answered", "call.dialing"):
            await emit_event(type_, body)


async def run_call(call_id: int) -> None:
    """Public entrypoint — workerlar shu yerga chaqirishadi."""
    await CallRunner(call_id).run()
