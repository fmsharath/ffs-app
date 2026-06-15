"""Health endpoints for FFQ-DESIGN-V3.

GET /api/v3/health/config — returns 200 only if the fail-closed loader booted
cleanly, with the full manifest + invariants. 503 otherwise. This is the
deployment-gate endpoint.
"""
from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from ..config import loader as config_loader


router = APIRouter()


@router.get("/health/config")
async def health_config() -> Dict[str, Any]:
    if not config_loader.is_booted():
        raise HTTPException(status_code=503, detail={
            "status": "fail_closed",
            "reason": "config_not_loaded",
        })
    manifest = config_loader.get_manifest()
    versions = config_loader.get_versions()
    return {
        "status": "ok",
        "manifest_schema_version": manifest.get("schema_version"),
        "constitution_version": manifest.get("constitution_version"),
        "configs": {k: {"version": v.get("version"), "status": v.get("status")}
                    for k, v in manifest.get("configs", {}).items()},
        "configs_awaiting_delivery": manifest.get("configs_awaiting_delivery", []),
        "routing_policy": config_loader.get_routing_policy(),
        "question_count": config_loader.get_question_count(),
        "pillars_count": len(config_loader.get_pillars()),
        "versions": versions,
    }
