"""WebSocket connection manager — Redis pub/sub bilan jonli call eventlari.

Frontend `ws://.../ws/calls` ga ulanadi → har yangi event JSON sifatida push.

Event formatlari:
  {"type": "call.queued",      "call_id": 123, "agent_id": 5, "phone": "..."}
  {"type": "call.dialing",     "call_id": 123}
  {"type": "call.answered",    "call_id": 123}
  {"type": "call.transcript",  "call_id": 123, "role": "user|bot", "text": "..."}
  {"type": "call.tool",        "call_id": 123, "tool": "http_get", "args": {...}}
  {"type": "call.ended",       "call_id": 123, "status": "completed", "duration": 45.2}
"""
import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket
from redis.asyncio import Redis

from app.core.config import get_settings

log = logging.getLogger(__name__)
settings = get_settings()

CHANNEL = "ws:call_events"


class WSManager:
    """Connection registry + Redis-backed event broadcasting."""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()
        self._redis: Redis | None = None
        self._listen_task: asyncio.Task | None = None

    async def startup(self) -> None:
        self._redis = Redis.from_url(settings.redis_url, decode_responses=True)
        self._listen_task = asyncio.create_task(self._listen_loop(), name="ws_listen")

    async def shutdown(self) -> None:
        if self._listen_task:
            self._listen_task.cancel()
        if self._redis:
            await self._redis.aclose()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections.add(ws)
        log.info("WS client connected (total=%d)", len(self._connections))

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(ws)

    async def publish(self, event: dict[str, Any]) -> None:
        """Backend logikadan chaqiriladi — Redis kanaliga push."""
        if not self._redis:
            return
        await self._redis.publish(CHANNEL, json.dumps(event, default=str))

    async def _listen_loop(self) -> None:
        if not self._redis:
            return
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(CHANNEL)
        try:
            async for msg in pubsub.listen():
                if msg.get("type") != "message":
                    continue
                await self._broadcast(msg["data"])
        except asyncio.CancelledError:
            await pubsub.unsubscribe(CHANNEL)
            raise

    async def _broadcast(self, raw: str) -> None:
        async with self._lock:
            dead: list[WebSocket] = []
            for ws in self._connections:
                try:
                    await ws.send_text(raw)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self._connections.discard(ws)


manager = WSManager()
