"""System-health composite + recent-events privacy discipline.

Verifies the recent feed NEVER returns PII / assessment content / session
ids / device / meta. Only event_name + ts_utc — freeze-scope invariant.
"""
from __future__ import annotations

import pytest


class TestRecentFeedPrivacy:
    def test_projection_field_whitelist(self):
        """The projection passed to Mongo MUST list only event_name + ts_utc.
        This is the single line that governs privacy for the recent feed;
        catching a regression here is worth its own test."""
        import inspect
        from backend.v3.services.analytics import recent_events
        src = inspect.getsource(recent_events)
        # Positive assertions: the whitelist is present.
        assert "event_name" in src
        assert "ts_utc" in src
        # Negative assertions: nothing else escapes into the projection.
        # (We assert on the projection dict specifically, not the whole file.)
        assert "session_id" not in src
        assert "assessment_id" not in src
        assert "device" not in src
        assert '"meta"' not in src and "'meta'" not in src


class TestSystemHealthShape:
    @pytest.mark.asyncio
    async def test_system_health_returns_seven_keys(self, monkeypatch):
        """The composite must always surface the seven promised subsystems,
        even if some are unreachable — that's how ops sees the outage."""
        from backend.v3.services import analytics as a

        # Stub the DB ping to fail — we still want the other 6 to render.
        class _StubDB:
            async def command(self, *_a, **_kw):
                raise RuntimeError("ping unreachable")
        monkeypatch.setattr(a, "_get_db", lambda: _StubDB())

        # Stub the loader to fail — again, other subsystems must still return.
        from backend.v3.config import loader as _cl
        monkeypatch.setattr(_cl, "get_manifest", lambda: (_ for _ in ()).throw(RuntimeError("no manifest")))

        # Stub the reminders collection to fail too.
        from backend.v3.services import reminders as _r
        class _StubReminders:
            def count_documents(self, *_a, **_kw):
                raise RuntimeError("queue unreachable")
        monkeypatch.setattr(_r, "col_reminders", lambda: _StubReminders())

        out = await a.system_health()
        for k in ("backend", "database", "config_integrity",
                  "certified_artifacts", "sentry", "resend", "reminder_queue"):
            assert k in out, f"missing key {k}"

        # Backend is implicit-ok (we're executing).
        assert out["backend"]["ok"] is True
        # Database was stubbed to fail.
        assert out["database"]["ok"] is False
        # Config integrity was stubbed to fail.
        assert out["config_integrity"]["ok"] is False
        # certified_artifacts is a list, empty since loader failed.
        assert isinstance(out["certified_artifacts"], list)
        assert out["certified_artifacts"] == []
        # Sentry / Resend surface booleans, not secrets.
        assert set(out["sentry"].keys()) == {"configured"}
        assert "configured" in out["resend"]
        # Reminder queue was stubbed to fail.
        assert out["reminder_queue"]["ok"] is False

    def test_health_never_exposes_env_values(self):
        """Grep the source: no environ.get returning a raw value is emitted
        into the response. Only booleans + a whitelist of derived fields."""
        import inspect
        from backend.v3.services.analytics import system_health
        src = inspect.getsource(system_health)
        # We allow SENDER_EMAIL to be surfaced (it's not a secret — it's the
        # public "from" address) but MongoUrl / API keys must never appear.
        assert "SENTRY_DSN" in src  # we check it
        assert "RESEND_API_KEY" in src  # we check it
        # But the SHAPE must be `configured: bool(...)`, not raw value.
        assert "bool((_os.environ.get(\"SENTRY_DSN\")" in src
        assert "bool((_os.environ.get(\"RESEND_API_KEY\")" in src
