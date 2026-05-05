"""Global exception handler — runtime xatolarni DB-ga ErrorLog sifatida yozadi."""
import logging
import traceback
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from .db import SessionLocal

log = logging.getLogger("error_mw")


async def _log_error(
    request: Request,
    exc: Exception,
    request_id: str,
) -> None:
    from app.models import ErrorLevel, ErrorLog

    user_id = None
    org_id = None
    try:
        user = getattr(request.state, "user", None)
        if user is not None:
            user_id = getattr(user, "id", None)
            org_id = getattr(user, "organization_id", None)
    except Exception:  # noqa: BLE001
        pass

    try:
        async with SessionLocal() as db:
            db.add(ErrorLog(
                organization_id=org_id,
                user_id=user_id,
                level=ErrorLevel.ERROR.value,
                source=f"http:{request.method}:{request.url.path}",
                message=str(exc)[:8000],
                stack_trace=traceback.format_exc()[:32000],
                request_id=request_id,
                request_path=str(request.url.path)[:1024],
                request_method=request.method,
                extra={"query": dict(request.query_params)},
            ))
            await db.commit()
    except Exception:  # noqa: BLE001
        log.exception("Failed to persist error log")


class ErrorLoggingMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = request_id
        try:
            response = await call_next(request)
            response.headers["X-Request-Id"] = request_id
            return response
        except Exception as exc:  # noqa: BLE001
            log.exception("Unhandled error path=%s rid=%s", request.url.path, request_id)
            await _log_error(request, exc, request_id)
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error", "request_id": request_id},
                headers={"X-Request-Id": request_id},
            )
