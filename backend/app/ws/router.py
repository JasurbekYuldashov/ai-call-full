"""WebSocket route — `/ws/calls`."""
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.security import JWTError, decode_token

from .manager import manager

router = APIRouter()


@router.websocket("/ws/calls")
async def calls_ws(ws: WebSocket, token: str = Query(...)) -> None:
    """JWT (query param) bilan auth, keyin barcha event'lar pushlanadi."""
    try:
        data = decode_token(token)
        if data.get("type") != "access":
            await ws.close(code=4401)
            return
    except JWTError:
        await ws.close(code=4401)
        return

    await manager.connect(ws)
    try:
        while True:
            # Klient ping/heartbeat yuborishi mumkin — javob berib turamiz
            msg = await ws.receive_text()
            if msg == "ping":
                await ws.send_text("pong")
    except WebSocketDisconnect:
        await manager.disconnect(ws)
