"""RC-1 Stabilization · security tests (admin auth + rate limiting)."""
from __future__ import annotations

import os
import time

import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

from backend.v3.security import (
    require_admin,
    rate_limit,
    reset_rate_limits,
)
from backend.v3.env_validator import (
    EnvValidationError,
    validate_or_die,
)


def _app_with_admin():
    app = FastAPI()

    @app.get("/protected", dependencies=[Depends(require_admin)])
    async def _p():
        return {"ok": True}

    return app


class TestAdminAuth:
    def test_sealed_when_token_unset(self, monkeypatch):
        monkeypatch.delenv("V3_ADMIN_TOKEN", raising=False)
        c = TestClient(_app_with_admin())
        r = c.get("/protected")
        assert r.status_code == 503
        assert r.json()["detail"]["code"] == "admin_sealed"

    def test_401_without_header(self, monkeypatch):
        monkeypatch.setenv("V3_ADMIN_TOKEN", "secret_token_abcdef123456")
        c = TestClient(_app_with_admin())
        r = c.get("/protected")
        assert r.status_code == 401
        assert r.json()["detail"]["code"] == "admin_auth_required"
        assert r.headers.get("www-authenticate", "").lower().startswith("bearer")

    def test_401_with_wrong_scheme(self, monkeypatch):
        monkeypatch.setenv("V3_ADMIN_TOKEN", "secret_token_abcdef123456")
        c = TestClient(_app_with_admin())
        r = c.get("/protected", headers={"Authorization": "Basic dGVzdA=="})
        assert r.status_code == 401

    def test_401_with_wrong_token(self, monkeypatch):
        monkeypatch.setenv("V3_ADMIN_TOKEN", "secret_token_abcdef123456")
        c = TestClient(_app_with_admin())
        r = c.get("/protected", headers={"Authorization": "Bearer wrong_token"})
        assert r.status_code == 401
        assert r.json()["detail"]["code"] == "admin_auth_invalid"

    def test_200_with_correct_token(self, monkeypatch):
        monkeypatch.setenv("V3_ADMIN_TOKEN", "secret_token_abcdef123456")
        c = TestClient(_app_with_admin())
        r = c.get("/protected", headers={"Authorization": "Bearer secret_token_abcdef123456"})
        assert r.status_code == 200
        assert r.json() == {"ok": True}

    def test_constant_time_compare(self, monkeypatch):
        """Wrong-length tokens must still return 401 (not error), and the
        compare uses hmac.compare_digest."""
        monkeypatch.setenv("V3_ADMIN_TOKEN", "abc")
        c = TestClient(_app_with_admin())
        r = c.get("/protected", headers={"Authorization": "Bearer abcdef"})
        assert r.status_code == 401

    def test_whitespace_in_token_stripped(self, monkeypatch):
        monkeypatch.setenv("V3_ADMIN_TOKEN", "  spaced_token  ")
        c = TestClient(_app_with_admin())
        r = c.get("/protected", headers={"Authorization": "Bearer spaced_token"})
        assert r.status_code == 200


class TestRateLimit:
    def setup_method(self):
        reset_rate_limits()

    def test_allows_up_to_limit(self):
        app = FastAPI()

        @app.post("/x", dependencies=[Depends(rate_limit(key="test_x", limit=3, window_s=60))])
        async def _p():
            return {"ok": True}

        c = TestClient(app)
        for _ in range(3):
            assert c.post("/x").status_code == 200

    def test_blocks_after_limit(self):
        app = FastAPI()

        @app.post("/y", dependencies=[Depends(rate_limit(key="test_y", limit=2, window_s=60))])
        async def _p():
            return {"ok": True}

        c = TestClient(app)
        assert c.post("/y").status_code == 200
        assert c.post("/y").status_code == 200
        r = c.post("/y")
        assert r.status_code == 429
        assert r.json()["detail"]["code"] == "rate_limited"
        assert r.headers.get("Retry-After")

    def test_window_expiry_replenishes(self):
        app = FastAPI()

        @app.post("/z", dependencies=[Depends(rate_limit(key="test_z", limit=1, window_s=0.05))])
        async def _p():
            return {"ok": True}

        c = TestClient(app)
        assert c.post("/z").status_code == 200
        assert c.post("/z").status_code == 429
        time.sleep(0.08)
        assert c.post("/z").status_code == 200

    def test_different_keys_are_independent(self):
        app = FastAPI()

        @app.post("/a", dependencies=[Depends(rate_limit(key="ka", limit=1, window_s=60))])
        async def _pa():
            return {"ok": True}

        @app.post("/b", dependencies=[Depends(rate_limit(key="kb", limit=1, window_s=60))])
        async def _pb():
            return {"ok": True}

        c = TestClient(app)
        assert c.post("/a").status_code == 200
        assert c.post("/b").status_code == 200

    def test_bypass_env_disables_limits(self, monkeypatch):
        monkeypatch.setenv("V3_RATELIMIT_BYPASS", "bypass_secret_xyz")
        app = FastAPI()

        @app.post("/b", dependencies=[Depends(rate_limit(key="bypass_x", limit=1, window_s=60))])
        async def _p():
            return {"ok": True}

        c = TestClient(app)
        for _ in range(5):
            r = c.post("/b", headers={"X-Rate-Limit-Bypass": "bypass_secret_xyz"})
            assert r.status_code == 200

    def test_bypass_env_without_header_still_limits(self, monkeypatch):
        monkeypatch.setenv("V3_RATELIMIT_BYPASS", "bypass_secret_xyz")
        app = FastAPI()

        @app.post("/b2", dependencies=[Depends(rate_limit(key="bypass_y", limit=1, window_s=60))])
        async def _p():
            return {"ok": True}

        c = TestClient(app)
        assert c.post("/b2").status_code == 200
        assert c.post("/b2").status_code == 429


class TestEnvValidator:
    def test_missing_mongo_url_raises(self, monkeypatch):
        monkeypatch.delenv("MONGO_URL", raising=False)
        monkeypatch.setenv("DB_NAME", "x")
        with pytest.raises(EnvValidationError) as exc:
            validate_or_die()
        assert "MONGO_URL" in str(exc.value)

    def test_missing_db_name_raises(self, monkeypatch):
        monkeypatch.setenv("MONGO_URL", "mongodb://localhost")
        monkeypatch.delenv("DB_NAME", raising=False)
        with pytest.raises(EnvValidationError) as exc:
            validate_or_die()
        assert "DB_NAME" in str(exc.value)

    def test_preview_env_allows_missing_prod_vars(self, monkeypatch):
        monkeypatch.setenv("MONGO_URL", "mongodb://localhost")
        monkeypatch.setenv("DB_NAME", "test")
        monkeypatch.delenv("APP_ENV", raising=False)
        monkeypatch.delenv("V3_STRICT_ENV", raising=False)
        monkeypatch.delenv("V3_ADMIN_TOKEN", raising=False)
        # Should NOT raise
        validate_or_die()

    def test_production_env_requires_admin_token(self, monkeypatch):
        monkeypatch.setenv("MONGO_URL", "mongodb://localhost")
        monkeypatch.setenv("DB_NAME", "test")
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.delenv("V3_ADMIN_TOKEN", raising=False)
        monkeypatch.setenv("PUBLIC_APP_URL", "https://x")
        monkeypatch.setenv("SENDER_EMAIL", "a@b.com")
        monkeypatch.setenv("RESEND_API_KEY", "re_x")
        monkeypatch.setenv("CORS_ORIGINS", "https://x")
        with pytest.raises(EnvValidationError) as exc:
            validate_or_die()
        assert "V3_ADMIN_TOKEN" in str(exc.value)

    def test_production_rejects_wildcard_cors(self, monkeypatch):
        for k, v in [("MONGO_URL", "mongodb://x"), ("DB_NAME", "x"),
                     ("APP_ENV", "production"),
                     ("V3_ADMIN_TOKEN", "tok"), ("PUBLIC_APP_URL", "https://x"),
                     ("SENDER_EMAIL", "a@b"), ("RESEND_API_KEY", "re_x"),
                     ("CORS_ORIGINS", "*")]:
            monkeypatch.setenv(k, v)
        with pytest.raises(EnvValidationError) as exc:
            validate_or_die()
        assert "CORS_ORIGINS" in str(exc.value)

    def test_strict_env_mimics_production(self, monkeypatch):
        monkeypatch.setenv("MONGO_URL", "mongodb://x")
        monkeypatch.setenv("DB_NAME", "x")
        monkeypatch.setenv("V3_STRICT_ENV", "1")
        monkeypatch.delenv("APP_ENV", raising=False)
        monkeypatch.delenv("V3_ADMIN_TOKEN", raising=False)
        with pytest.raises(EnvValidationError):
            validate_or_die()

    def test_production_happy_path(self, monkeypatch):
        for k, v in [("MONGO_URL", "mongodb://x"), ("DB_NAME", "x"),
                     ("APP_ENV", "production"),
                     ("V3_ADMIN_TOKEN", "tok"), ("PUBLIC_APP_URL", "https://x"),
                     ("SENDER_EMAIL", "a@b"), ("RESEND_API_KEY", "re_x"),
                     ("CORS_ORIGINS", "https://x.com,https://y.com")]:
            monkeypatch.setenv(k, v)
        validate_or_die()  # must not raise
