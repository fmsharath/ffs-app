"""Post-RC-1 — Advisor Handoff Mode (shareable link).

Grants read-only access to an assessment's reflection via an opaque token,
so a client can hand off to an advisor (or vice versa) without exposing
their raw `assessment_id`.

GOVERNANCE (identical to /assessments/{id}/share-card + /narrative):
- Every rendering call still goes through `verify_pipeline_run_or_fail`.
- Fail-closed on: unknown token, revoked token, expired token, missing
  pipeline_run row.
- Token creation is NOT authoritative for behavioural truth — it only
  aliases an assessment_id.
- Token responses REUSE the same shape as the assessment-based endpoints
  (`ShareCardResponse`, `NarrativeResponse`) so the renderer is unchanged.

Endpoints:
  POST /api/v3/assessments/{assessment_id}/share-links
       → mint a new share-link for this assessment
  GET  /api/v3/share/{share_token}/share-card
       → render share-card by token (identical shape to the assessment path)
  GET  /api/v3/share/{share_token}/narrative
       → render narrative by token (identical shape to the assessment path)
  POST /api/v3/share/{share_token}/revoke
       → revoke a token (idempotent)
  GET  /api/v3/assessments/{assessment_id}/share-links
       → list share-links for this assessment
"""
from __future__ import annotations

import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, field_validator

from ..models.base import utcnow_iso
from ..services import observability
from ..services.integrity_verifier import verify_pipeline_run_or_fail
from .share_card import _build_share_card, ShareCardResponse
from .ainc import _build_narrative, NarrativeResponse

_log = logging.getLogger("ffq.v3.share")

router = APIRouter(tags=["v3-share"])

_db = None


def _get_db():
    global _db
    if _db is None:
        client = AsyncIOMotorClient(os.environ["MONGO_URL"])
        _db = client[os.environ["DB_NAME"]]
    return _db


def _col_pipeline_runs():
    return _get_db()["v3_pipeline_runs"]


def _col_share_links():
    return _get_db()["v3_share_links"]


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
ALLOWED_MODES: set[str] = {"advisor", "client"}
DEFAULT_EXPIRY_DAYS: int = 30
MAX_EXPIRY_DAYS: int = 365
TOKEN_BYTES: int = 24  # → 32 URL-safe chars


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class CreateShareLinkRequest(BaseModel):
    """Client-provided options for share-link creation.

    `mode` = "advisor": client is sharing WITH an advisor (advisor consumes).
    `mode` = "client":  advisor is (re-)sharing WITH a client.
    """
    mode: str = Field(default="advisor")
    expiry_days: Optional[int] = Field(default=DEFAULT_EXPIRY_DAYS)

    @field_validator("mode")
    @classmethod
    def _validate_mode(cls, v: str) -> str:
        if v not in ALLOWED_MODES:
            raise ValueError(f"mode must be one of {sorted(ALLOWED_MODES)}")
        return v

    @field_validator("expiry_days")
    @classmethod
    def _validate_expiry(cls, v: Optional[int]) -> Optional[int]:
        if v is None:
            return None
        if v < 1 or v > MAX_EXPIRY_DAYS:
            raise ValueError(f"expiry_days must be between 1 and {MAX_EXPIRY_DAYS}")
        return v


class ShareLink(BaseModel):
    share_token: str
    assessment_id: str
    mode: str
    created_at: str
    expires_at: Optional[str]
    revoked: bool
    revoked_at: Optional[str] = None


class CreateShareLinkResponse(BaseModel):
    share_token: str
    assessment_id: str
    mode: str
    created_at: str
    expires_at: Optional[str]
    share_path: str  # frontend-relative path: /v3/share/{share_token}


class ListShareLinksResponse(BaseModel):
    assessment_id: str
    links: list[ShareLink]


class RevokeShareLinkResponse(BaseModel):
    share_token: str
    revoked: bool
    revoked_at: Optional[str]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _mint_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


async def _load_link(share_token: str) -> dict[str, Any]:
    """Load a share-link row; fail-closed on unknown/revoked/expired."""
    row = await _col_share_links().find_one({"share_token": share_token})
    if not row:
        raise HTTPException(status_code=404, detail={"code": "share_link_not_found"})
    if row.get("revoked"):
        raise HTTPException(status_code=410, detail={"code": "share_link_revoked"})
    expires_at = row.get("expires_at")
    if expires_at:
        try:
            exp_dt = datetime.fromisoformat(expires_at)
        except ValueError:
            raise HTTPException(status_code=500, detail={"code": "share_link_expiry_malformed"})
        if _now_utc() >= exp_dt:
            raise HTTPException(status_code=410, detail={"code": "share_link_expired"})
    return row


async def _load_latest_run_or_fail(assessment_id: str) -> dict[str, Any]:
    row = await _col_pipeline_runs().find_one(
        {"assessment_id": assessment_id},
        sort=[("derivation_seq", -1)],
    )
    if not row:
        raise HTTPException(status_code=404, detail={"code": "no_pipeline_run_for_assessment"})
    verify_pipeline_run_or_fail(row)
    return row


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@router.post(
    "/assessments/{assessment_id}/share-links",
    response_model=CreateShareLinkResponse,
    summary="Mint a new share-link for this assessment",
)
async def create_share_link(
    assessment_id: str,
    payload: CreateShareLinkRequest,
) -> CreateShareLinkResponse:
    """Fail-closed: the underlying pipeline_run MUST exist AND verify
    integrity BEFORE we mint a token. This prevents share-links pointing at
    non-existent or tampered runs.
    """
    with observability.time_block("v3.share.create_ms",
                                  assessment_id=assessment_id) as obs:
        await _load_latest_run_or_fail(assessment_id)
        now = _now_utc()
        expires_at: Optional[str] = None
        if payload.expiry_days:
            expires_at = _iso(now + timedelta(days=payload.expiry_days))
        share_token = _mint_token()
        doc = {
            "share_token": share_token,
            "assessment_id": assessment_id,
            "mode": payload.mode,
            "created_at": _iso(now),
            "expires_at": expires_at,
            "revoked": False,
            "revoked_at": None,
        }
        await _col_share_links().insert_one(doc)
        observability.increment("v3.share.created")
        obs["outcome"] = "created"
        return CreateShareLinkResponse(
            share_token=share_token,
            assessment_id=assessment_id,
            mode=payload.mode,
            created_at=doc["created_at"],
            expires_at=doc["expires_at"],
            share_path=f"/v3/share/{share_token}",
        )


@router.get(
    "/assessments/{assessment_id}/share-links",
    response_model=ListShareLinksResponse,
    summary="List share-links for this assessment",
)
async def list_share_links(assessment_id: str) -> ListShareLinksResponse:
    cursor = _col_share_links().find({"assessment_id": assessment_id}).sort("created_at", -1)
    links: list[ShareLink] = []
    async for row in cursor:
        links.append(ShareLink(
            share_token=row["share_token"],
            assessment_id=row["assessment_id"],
            mode=row["mode"],
            created_at=row["created_at"],
            expires_at=row.get("expires_at"),
            revoked=bool(row.get("revoked", False)),
            revoked_at=row.get("revoked_at"),
        ))
    return ListShareLinksResponse(assessment_id=assessment_id, links=links)


@router.get(
    "/share/{share_token}/share-card",
    response_model=ShareCardResponse,
    summary="Resolve a share-token → share-card payload (integrity-verified)",
)
async def share_card_by_token(share_token: str) -> ShareCardResponse:
    with observability.time_block("v3.share.share_card_ms",
                                  share_token=share_token[:8]) as obs:
        link = await _load_link(share_token)
        assessment_id = link["assessment_id"]
        row = await _load_latest_run_or_fail(assessment_id)
        observability.increment("v3.share.share_card.served")
        obs["outcome"] = "served"
        return _build_share_card(row)


@router.get(
    "/share/{share_token}/narrative",
    response_model=NarrativeResponse,
    summary="Resolve a share-token → narrative payload (integrity-verified)",
)
async def narrative_by_token(share_token: str) -> NarrativeResponse:
    with observability.time_block("v3.share.narrative_ms",
                                  share_token=share_token[:8]) as obs:
        link = await _load_link(share_token)
        assessment_id = link["assessment_id"]
        row = await _load_latest_run_or_fail(assessment_id)
        observability.increment("v3.share.narrative.served")
        obs["outcome"] = "served"
        return _build_narrative(row)


class ShareLinkMeta(BaseModel):
    share_token: str
    mode: str
    created_at: str
    expires_at: Optional[str]


@router.get(
    "/share/{share_token}/meta",
    response_model=ShareLinkMeta,
    summary="Return non-sensitive metadata for a share-token (mode, expiry)",
)
async def share_link_meta(share_token: str) -> ShareLinkMeta:
    """Consumers (advisor page chrome) use this to render the header
    ribbon / expiry note WITHOUT pulling the full share-card payload first.

    Never returns the underlying assessment_id — that stays server-side.
    """
    link = await _load_link(share_token)
    return ShareLinkMeta(
        share_token=share_token,
        mode=link["mode"],
        created_at=link["created_at"],
        expires_at=link.get("expires_at"),
    )


@router.post(
    "/share/{share_token}/revoke",
    response_model=RevokeShareLinkResponse,
    summary="Revoke a share-link (idempotent)",
)
async def revoke_share_link(share_token: str) -> RevokeShareLinkResponse:
    row = await _col_share_links().find_one({"share_token": share_token})
    if not row:
        raise HTTPException(status_code=404, detail={"code": "share_link_not_found"})
    if row.get("revoked"):
        return RevokeShareLinkResponse(
            share_token=share_token,
            revoked=True,
            revoked_at=row.get("revoked_at"),
        )
    revoked_at = utcnow_iso()
    await _col_share_links().update_one(
        {"share_token": share_token},
        {"$set": {"revoked": True, "revoked_at": revoked_at}},
    )
    observability.increment("v3.share.revoked")
    return RevokeShareLinkResponse(
        share_token=share_token,
        revoked=True,
        revoked_at=revoked_at,
    )
