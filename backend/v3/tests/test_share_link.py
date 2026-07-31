"""Advisor Handoff Mode — share-link route unit tests.

Pure logic only (models, validators, expiry checks). Full end-to-end
(request → mongo → response) is exercised via `curl` against the live
preview environment in the deployment log; those results are the ground
truth for the async DB path.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from backend.v3.routes import share as share_route
from backend.v3.routes.share import (
    ALLOWED_MODES,
    DEFAULT_EXPIRY_DAYS,
    MAX_EXPIRY_DAYS,
    CreateShareLinkRequest,
    _iso,
    _mint_token,
)


class TestCreateShareLinkRequest:
    def test_defaults(self):
        r = CreateShareLinkRequest()
        assert r.mode == "advisor"
        assert r.expiry_days == DEFAULT_EXPIRY_DAYS

    def test_allowed_modes(self):
        for m in ALLOWED_MODES:
            r = CreateShareLinkRequest(mode=m)
            assert r.mode == m

    def test_bad_mode_rejected(self):
        with pytest.raises(ValueError):
            CreateShareLinkRequest(mode="stranger")

    def test_expiry_zero_rejected(self):
        with pytest.raises(ValueError):
            CreateShareLinkRequest(expiry_days=0)

    def test_expiry_too_large_rejected(self):
        with pytest.raises(ValueError):
            CreateShareLinkRequest(expiry_days=MAX_EXPIRY_DAYS + 1)

    def test_expiry_none_allowed(self):
        """None = never-expire share-link; must be accepted."""
        r = CreateShareLinkRequest(expiry_days=None)
        assert r.expiry_days is None

    def test_expiry_boundaries(self):
        assert CreateShareLinkRequest(expiry_days=1).expiry_days == 1
        assert CreateShareLinkRequest(expiry_days=MAX_EXPIRY_DAYS).expiry_days == MAX_EXPIRY_DAYS


class TestTokenMint:
    def test_token_is_url_safe(self):
        t = _mint_token()
        # URL-safe base64 alphabet
        for ch in t:
            assert ch.isalnum() or ch in ("-", "_"), f"non-URL-safe char: {ch}"

    def test_token_length_reasonable(self):
        # 24 bytes → 32 chars in URL-safe b64 (no padding)
        assert len(_mint_token()) >= 30

    def test_tokens_are_unique(self):
        seen = {_mint_token() for _ in range(200)}
        assert len(seen) == 200


class TestLoadLinkExpiry:
    """Exercise the expiry / revocation branches of `_load_link` by driving
    a stubbed collection through a monkey-patched `_col_share_links`.
    """

    @pytest.mark.asyncio
    async def test_unknown_token_404(self, monkeypatch):
        class _EmptyCol:
            async def find_one(self, *_a, **_kw):
                return None
        monkeypatch.setattr(share_route, "_col_share_links", lambda: _EmptyCol())
        with pytest.raises(HTTPException) as exc:
            await share_route._load_link("nope")
        assert exc.value.status_code == 404
        assert exc.value.detail["code"] == "share_link_not_found"

    @pytest.mark.asyncio
    async def test_revoked_token_410(self, monkeypatch):
        row = {
            "share_token": "t",
            "assessment_id": "a",
            "mode": "advisor",
            "created_at": _iso(datetime.now(timezone.utc)),
            "expires_at": None,
            "revoked": True,
            "revoked_at": _iso(datetime.now(timezone.utc)),
        }
        class _Col:
            async def find_one(self, *_a, **_kw):
                return row
        monkeypatch.setattr(share_route, "_col_share_links", lambda: _Col())
        with pytest.raises(HTTPException) as exc:
            await share_route._load_link("t")
        assert exc.value.status_code == 410
        assert exc.value.detail["code"] == "share_link_revoked"

    @pytest.mark.asyncio
    async def test_expired_token_410(self, monkeypatch):
        past = datetime.now(timezone.utc) - timedelta(days=1)
        row = {
            "share_token": "t",
            "assessment_id": "a",
            "mode": "advisor",
            "created_at": _iso(past - timedelta(days=1)),
            "expires_at": _iso(past),
            "revoked": False,
        }
        class _Col:
            async def find_one(self, *_a, **_kw):
                return row
        monkeypatch.setattr(share_route, "_col_share_links", lambda: _Col())
        with pytest.raises(HTTPException) as exc:
            await share_route._load_link("t")
        assert exc.value.status_code == 410
        assert exc.value.detail["code"] == "share_link_expired"

    @pytest.mark.asyncio
    async def test_valid_token_returns_row(self, monkeypatch):
        future = datetime.now(timezone.utc) + timedelta(days=7)
        row = {
            "share_token": "t",
            "assessment_id": "a",
            "mode": "client",
            "created_at": _iso(datetime.now(timezone.utc)),
            "expires_at": _iso(future),
            "revoked": False,
        }
        class _Col:
            async def find_one(self, *_a, **_kw):
                return row
        monkeypatch.setattr(share_route, "_col_share_links", lambda: _Col())
        out = await share_route._load_link("t")
        assert out["assessment_id"] == "a"
        assert out["mode"] == "client"

    @pytest.mark.asyncio
    async def test_no_expiry_never_expires(self, monkeypatch):
        row = {
            "share_token": "t",
            "assessment_id": "a",
            "mode": "advisor",
            "created_at": _iso(datetime.now(timezone.utc)),
            "expires_at": None,
            "revoked": False,
        }
        class _Col:
            async def find_one(self, *_a, **_kw):
                return row
        monkeypatch.setattr(share_route, "_col_share_links", lambda: _Col())
        out = await share_route._load_link("t")
        assert out["expires_at"] is None
