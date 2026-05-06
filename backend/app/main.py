"""FastAPI entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.error_middleware import ErrorLoggingMiddleware
from app.core.logging import configure_logging
from app.ws.manager import manager as ws_manager
from app.ws.router import router as ws_router

settings = get_settings()
configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ws_manager.startup()
    # Resemblyzer encoder + JIT warm-up — birinchi qo'ng'iroqdagi 5-10s lag-ni oldini oladi
    try:
        import asyncio
        from app.ai.speaker_verify import _get_encoder
        await asyncio.get_event_loop().run_in_executor(None, _get_encoder)
    except Exception:
        pass
    try:
        yield
    finally:
        await ws_manager.shutdown()


app = FastAPI(
    title="AI Call Admin Panel",
    version="0.1.0",
    description="Voice agent platform — agents, flows, campaigns, live monitoring",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(ErrorLoggingMiddleware)

app.include_router(api_router)
app.include_router(ws_router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"app": "AI Call Admin Panel", "version": app.version, "docs": "/docs"}
