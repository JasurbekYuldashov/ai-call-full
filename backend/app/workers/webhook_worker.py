"""Webhook delivery worker — POST event'ni tashqi URL'ga, retry bilan + DB log."""
import hmac
import json
import logging
from hashlib import sha256
from typing import Any

import httpx
from arq.worker import Retry

from app.core.db import SessionLocal
from app.models import WebhookDelivery

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
BACKOFF_SEC = [10, 30, 120, 600]   # 10s, 30s, 2min, 10min


async def deliver_webhook(
    ctx: dict,
    webhook_id: int,
    url: str,
    event: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    secret: str | None = None,
) -> dict[str, Any]:
    """Bitta webhook yuboradi. Xato bo'lsa ARQ retry orqali qayta urinadi."""
    attempt = ctx.get("job_try", 1)
    body = json.dumps(payload, default=str).encode()
    hdrs = dict(headers or {})
    hdrs.setdefault("Content-Type", "application/json")
    hdrs["X-Event"] = event
    hdrs["X-Attempt"] = str(attempt)
    if secret:
        sig = hmac.new(secret.encode(), body, sha256).hexdigest()
        hdrs["X-Signature"] = f"sha256={sig}"

    status_code = 0
    response_text = ""
    success = False

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(url, content=body, headers=hdrs)
        status_code = r.status_code
        response_text = r.text[:4096]
        success = 200 <= status_code < 300
    except Exception as e:
        response_text = f"{type(e).__name__}: {e}"
        log.warning("Webhook delivery xato: %s", response_text)

    # DB log
    async with SessionLocal() as db:
        db.add(WebhookDelivery(
            webhook_id=webhook_id,
            event=event,
            payload=payload,
            status_code=status_code or None,
            response_body=response_text,
            attempt=attempt,
            success=success,
        ))
        await db.commit()

    if not success and attempt < MAX_ATTEMPTS:
        delay = BACKOFF_SEC[min(attempt - 1, len(BACKOFF_SEC) - 1)]
        raise Retry(defer=delay)

    return {"status_code": status_code, "success": success, "attempt": attempt}
