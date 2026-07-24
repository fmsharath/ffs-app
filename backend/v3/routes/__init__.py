"""V3 FastAPI routes. Mounted at /api/v3 in server.py."""
from fastapi import APIRouter

from .assessments import router as assessments_router
from .trace import router as trace_router
from .health import router as health_router
from .replay import router as replay_router
from .admin import router as admin_router
from .share_card import router as share_card_router
from .ainc import router as ainc_router
from .share import router as share_router
from .reminders import router as reminders_router
from .analytics import router as analytics_router

v3_router = APIRouter(prefix="/api/v3", tags=["v3"])
v3_router.include_router(assessments_router)
v3_router.include_router(trace_router)
v3_router.include_router(health_router)
v3_router.include_router(replay_router)
v3_router.include_router(admin_router)
v3_router.include_router(share_card_router)
v3_router.include_router(ainc_router)
v3_router.include_router(share_router)
v3_router.include_router(reminders_router)
v3_router.include_router(analytics_router)

__all__ = ["v3_router"]
