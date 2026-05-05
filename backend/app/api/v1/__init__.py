"""v1 API router — barcha endpoint-larni jamlaydi."""
from fastapi import APIRouter

from . import (
    admin,
    agents,
    api_keys,
    auth,
    calls,
    campaigns,
    contacts,
    flows,
    health,
    knowledge,
    leads,
    organizations,
    providers,
    sip_trunks,
    webhooks,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health.router,        tags=["health"])
api_router.include_router(auth.router,          prefix="/auth",          tags=["auth"])
api_router.include_router(leads.router,         prefix="/leads",         tags=["leads"])
api_router.include_router(organizations.router, prefix="/organizations", tags=["organizations"])
api_router.include_router(sip_trunks.router,    prefix="/sip-trunks",    tags=["sip-trunks"])
api_router.include_router(agents.router,        prefix="/agents",        tags=["agents"])
api_router.include_router(flows.router,         prefix="/flows",         tags=["flows"])
api_router.include_router(contacts.router,      prefix="/contacts",      tags=["contacts"])
api_router.include_router(campaigns.router,     prefix="/campaigns",     tags=["campaigns"])
api_router.include_router(calls.router,         prefix="/calls",         tags=["calls"])
api_router.include_router(webhooks.router,      prefix="/webhooks",      tags=["webhooks"])
api_router.include_router(providers.router,     prefix="/providers",     tags=["providers"])
api_router.include_router(knowledge.router,     prefix="/knowledge",     tags=["knowledge"])
api_router.include_router(api_keys.router,      prefix="/api-keys",      tags=["api-keys"])
api_router.include_router(admin.router,         prefix="/admin",         tags=["admin"])
