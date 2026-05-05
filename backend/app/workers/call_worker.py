"""ARQ task — DB Call rowini olib BridgeV2 orqali real qo'ng'iroq qiladi."""
from typing import Any

from app.ai.runner import run_call


async def dial_call(ctx: dict, call_id: int) -> dict[str, Any]:
    """Bitta qo'ng'iroqni boshidan oxirigacha bajaradi."""
    await run_call(call_id)
    return {"call_id": call_id, "status": "done"}
