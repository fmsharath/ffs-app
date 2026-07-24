"""RC-1 uptime probe — response-body privacy + auth contract.

Full path integration (Mongo ping etc.) is smoke-tested against the live
preview URL. This module locks the deterministic contract: the response
body NEVER leaks internal state.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.v3.routes.health import router as health_router


def _app():
    app = FastAPI()
    app.include_router(health_router, prefix="/api/v3")
    return app


class TestProbeBodyPrivacy:
    def test_probe_body_only_ever_holds_status_key(self, monkeypatch):
        """No matter the outcome, the response body has exactly one key:
        'status'. Never leak subsystem details."""
        monkeypatch.delenv("V3_HEALTHPROBE_TOKEN", raising=False)
        c = TestClient(_app())
        # We don't care about status code here — we care about body shape.
        r = c.get("/api/v3/health/probe")
        body = r.json()
        assert isinstance(body, dict)
        assert set(body.keys()) == {"status"}
        # And the value is a single word from the allow-list.
        assert body["status"] in {"ok", "unavailable", "unauthorized"}

    def test_probe_no_diagnostic_fields(self, monkeypatch):
        monkeypatch.delenv("V3_HEALTHPROBE_TOKEN", raising=False)
        c = TestClient(_app())
        r = c.get("/api/v3/health/probe")
        body = r.json()
        # Grep for forbidden keys in the JSON.
        forbidden = ("reason", "detail", "error", "message", "traceback",
                     "config", "database", "mongo", "sentry", "resend")
        for f in forbidden:
            assert f not in body, f"probe body must NOT contain {f!r}"

    def test_probe_no_cache(self, monkeypatch):
        monkeypatch.delenv("V3_HEALTHPROBE_TOKEN", raising=False)
        c = TestClient(_app())
        r = c.get("/api/v3/health/probe")
        assert r.headers.get("cache-control", "").lower() == "no-store"


class TestProbeAuth:
    def test_public_when_token_env_unset(self, monkeypatch):
        monkeypatch.delenv("V3_HEALTHPROBE_TOKEN", raising=False)
        c = TestClient(_app())
        r = c.get("/api/v3/health/probe")
        # In this pure-unit test the loader isn't booted → 503 unavailable,
        # but the auth gate MUST have let us through (not 401).
        assert r.status_code in (200, 503)
        assert r.json()["status"] != "unauthorized"

    def test_401_when_token_required_and_absent(self, monkeypatch):
        monkeypatch.setenv("V3_HEALTHPROBE_TOKEN", "probe-secret-abc123")
        c = TestClient(_app())
        r = c.get("/api/v3/health/probe")
        assert r.status_code == 401
        assert r.json() == {"status": "unauthorized"}

    def test_401_when_wrong_token(self, monkeypatch):
        monkeypatch.setenv("V3_HEALTHPROBE_TOKEN", "probe-secret-abc123")
        c = TestClient(_app())
        r = c.get("/api/v3/health/probe?token=WRONG")
        assert r.status_code == 401

    def test_passes_gate_with_query_token(self, monkeypatch):
        monkeypatch.setenv("V3_HEALTHPROBE_TOKEN", "probe-secret-abc123")
        c = TestClient(_app())
        r = c.get("/api/v3/health/probe?token=probe-secret-abc123")
        # Gate passes; the config-not-booted check will still return 503 in
        # this unit context, but not 401.
        assert r.status_code in (200, 503)

    def test_passes_gate_with_bearer_header(self, monkeypatch):
        monkeypatch.setenv("V3_HEALTHPROBE_TOKEN", "probe-secret-abc123")
        c = TestClient(_app())
        r = c.get(
            "/api/v3/health/probe",
            headers={"Authorization": "Bearer probe-secret-abc123"},
        )
        assert r.status_code in (200, 503)


class TestProbeIndependenceFromAdminToken:
    def test_admin_token_does_not_unlock_probe(self, monkeypatch):
        """The probe token is INDEPENDENT of V3_ADMIN_TOKEN. Ops can rotate
        the admin token without breaking the uptime monitor, and vice versa."""
        monkeypatch.setenv("V3_HEALTHPROBE_TOKEN", "probe-only")
        monkeypatch.setenv("V3_ADMIN_TOKEN", "admin-only")
        c = TestClient(_app())
        r = c.get(
            "/api/v3/health/probe",
            headers={"Authorization": "Bearer admin-only"},
        )
        assert r.status_code == 401  # admin token is NOT a probe token
