"""Health endpoints for FFQ-DESIGN-V3.

GET /api/v3/health/config — returns 200 only if the fail-closed loader booted
cleanly, with the full manifest + invariants. 503 otherwise. This is the
deployment-gate endpoint.

GET /api/v3/health/probe — lightweight uptime probe for external monitors
(Uptime Robot / BetterStack / etc.). Returns 200 or 503 ONLY. Body carries
`{"status": "ok"}` or `{"status": "unavailable"}` — no diagnostic details
that could leak internal state to an attacker.
"""
import logging
import os
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorClient

from ..config import loader as config_loader


_log = logging.getLogger("ffq.v3.health")

router = APIRouter()

_probe_db_client = None


def _get_probe_db():
    """Dedicated Motor client for the probe — avoids sharing pools with the
    hot request path so probe checks stay inexpensive under load."""
    global _probe_db_client
    if _probe_db_client is None:
        _probe_db_client = AsyncIOMotorClient(
            os.environ["MONGO_URL"],
            serverSelectionTimeoutMS=1500,
            connectTimeoutMS=1500,
        )
    return _probe_db_client[os.environ["DB_NAME"]]


def _probe_token_required() -> Optional[str]:
    tok = (os.environ.get("V3_HEALTHPROBE_TOKEN") or "").strip()
    return tok or None


def _probe_auth_ok(request: Request, query_token: Optional[str]) -> bool:
    """Return True if the probe caller is authorised. If no
    V3_HEALTHPROBE_TOKEN env var is set, all callers are authorised
    (default-open — compatible with uptime monitors that don't set headers).
    """
    required = _probe_token_required()
    if required is None:
        return True
    if query_token and query_token == required:
        return True
    header = request.headers.get("authorization") or ""
    scheme, _, presented = header.partition(" ")
    return scheme.lower() == "bearer" and presented.strip() == required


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


@router.get("/health/probe", include_in_schema=False)
async def health_probe(
    request: Request,
    token: Optional[str] = Query(default=None, description="optional shared secret if V3_HEALTHPROBE_TOKEN is set"),
) -> JSONResponse:
    """Inexpensive readiness probe for external uptime monitoring.

    Checks:
      1. Application boot (implicit — this handler is executing).
      2. Configuration validity (`config_loader.is_booted()`).
      3. Database connectivity (Mongo `ping` with 1.5s timeout).
      4. At least one CERTIFIED artifact available.

    Returns:
      200 `{"status": "ok"}`  — all four checks pass
      401 `{"status": "unauthorized"}` — probe token required but not supplied
      503 `{"status": "unavailable"}` — any check fails

    The response body is INTENTIONALLY minimal. It never leaks which
    subsystem failed. Operators diagnosing an outage should use the
    admin-gated `/api/v3/admin/system-health` endpoint on the internal
    dashboard.
    """
    if not _probe_auth_ok(request, token):
        return JSONResponse(
            {"status": "unauthorized"},
            status_code=401,
            headers={"Cache-Control": "no-store"},
        )

    # (1) Application boot — implicit
    ok = True

    # (2) Configuration validity
    try:
        if not config_loader.is_booted():
            ok = False
    except Exception:  # noqa: BLE001
        ok = False

    # (3) Database connectivity
    if ok:
        try:
            db = _get_probe_db()
            await db.command("ping")
        except Exception:  # noqa: BLE001
            ok = False

    # (4) At least one CERTIFIED artifact
    if ok:
        try:
            manifest = config_loader.get_manifest()
            certified = [
                e for e in (manifest.get("configs") or {}).values()
                if e.get("status") == "CERTIFIED"
            ]
            if not certified:
                ok = False
        except Exception:  # noqa: BLE001
            ok = False

    if ok:
        return JSONResponse(
            {"status": "ok"},
            status_code=200,
            headers={"Cache-Control": "no-store"},
        )
    return JSONResponse(
        {"status": "unavailable"},
        status_code=503,
        headers={"Cache-Control": "no-store"},
    )
