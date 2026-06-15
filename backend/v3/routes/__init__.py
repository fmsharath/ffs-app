"""V3 FastAPI routes. Mounted at /api/v3 in server.py."""
from fastapi import APIRouter

from .assessments import router as assessments_router
from .trace import router as trace_router
from .health import router as health_router

v3_router = APIRouter(prefix="/api/v3", tags=["v3"])
v3_router.include_router(assessments_router)
v3_router.include_router(trace_router)
v3_router.include_router(health_router)

__all__ = ["v3_router"]
