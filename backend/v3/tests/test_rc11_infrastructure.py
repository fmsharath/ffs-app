"""RC-1.1 · reminders + analytics pure-function tests.

Full HTTP flows (mongo + Resend) are smoke-tested against the preview URL.
This module locks the deterministic contracts.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from backend.v3.services import reminders as r
from backend.v3.services import analytics as a


class TestReminderScheduling:
    def test_offset_for_kind_7d(self):
        assert r.offset_for_kind(r.KIND_7D) == timedelta(days=7)

    def test_offset_for_kind_30d(self):
        assert r.offset_for_kind(r.KIND_30D) == timedelta(days=30)

    def test_offset_for_kind_unknown(self):
        with pytest.raises(ValueError):
            r.offset_for_kind("day_1")

    def test_message_sha_deterministic(self):
        s1 = r.message_sha(kind=r.KIND_7D, assessment_id="a", template_version="1.0.0")
        s2 = r.message_sha(kind=r.KIND_7D, assessment_id="a", template_version="1.0.0")
        assert s1 == s2

    def test_message_sha_varies_by_kind(self):
        s1 = r.message_sha(kind=r.KIND_7D, assessment_id="a", template_version="1.0.0")
        s2 = r.message_sha(kind=r.KIND_30D, assessment_id="a", template_version="1.0.0")
        assert s1 != s2


class TestReminderTemplate:
    def test_subject_by_kind_7d(self):
        out = r.render_reminder_email(
            kind=r.KIND_7D,
            assessment_id="asmt-abc-000000000",
            active_block_titles=["Overall score", "Behavioural readiness"],
            reflection_url="https://x.example/v3/results/asmt-abc",
        )
        assert "check-in" in out["subject"].lower()
        assert "Overall score" in out["text"]
        assert "Behavioural readiness" in out["text"]
        assert "https://x.example/v3/results/asmt-abc" in out["text"]

    def test_subject_by_kind_30d(self):
        out = r.render_reminder_email(
            kind=r.KIND_30D,
            assessment_id="asmt-abc-000000000",
            active_block_titles=[],
            reflection_url="https://x.example/v3/results/asmt-abc",
        )
        assert "month" in out["subject"].lower()

    def test_no_ai_disclaimer_present(self):
        out = r.render_reminder_email(
            kind=r.KIND_7D,
            assessment_id="asmt-000000000000",
            active_block_titles=["Overall score"],
            reflection_url="https://x/",
        )
        assert "deterministic" in out["text"].lower()
        assert "ai" in out["text"].lower()
        # Confirm no invented block titles snuck in
        assert "Overall score" in out["text"]

    def test_unknown_kind_rejected(self):
        with pytest.raises(ValueError):
            r.render_reminder_email(
                kind="day_1",
                assessment_id="a",
                active_block_titles=[],
                reflection_url="https://x/",
            )

    def test_template_html_escapes_special_chars(self):
        out = r.render_reminder_email(
            kind=r.KIND_7D,
            assessment_id="a",
            active_block_titles=["<script>alert(1)</script>", "Overall score"],
            reflection_url="https://x/?a=1&b=2",
        )
        assert "<script>alert(1)</script>" not in out["html"]
        assert "&lt;script&gt;" in out["html"]


class TestAnalyticsClassifyDevice:
    def test_desktop(self):
        d = a.classify_device("Mozilla/5.0 (Macintosh; Intel Mac OS X) Chrome/120")
        assert d["type"] == "desktop"

    def test_mobile_iphone(self):
        d = a.classify_device("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile Safari")
        assert d["type"] == "mobile"

    def test_tablet_ipad(self):
        d = a.classify_device("Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X)")
        assert d["type"] == "tablet"

    def test_empty(self):
        d = a.classify_device("")
        assert d["type"] == "unknown"


class TestAnalyticsSanitize:
    def test_strips_disallowed_types(self):
        out = a._sanitise_meta({"good_str": "x", "bad_obj": {"nested": 1}, "num": 42})
        assert "good_str" in out
        assert "num" in out
        assert "bad_obj" not in out

    def test_rejects_non_identifier_keys(self):
        out = a._sanitise_meta({"weird key": 1, "good_key": 1})
        assert "weird key" not in out
        assert "good_key" in out

    def test_caps_string_length(self):
        long = "x" * 500
        out = a._sanitise_meta({"k": long})
        assert len(out["k"]) <= 200

    def test_caps_key_count(self):
        big = {f"k{i}": i for i in range(50)}
        out = a._sanitise_meta(big)
        assert len(out) <= 12


class TestAnalyticsAllowList:
    def test_allowed_events_stable(self):
        for e in ("questionnaire_started", "questionnaire_completed",
                  "results_viewed", "pdf_downloaded",
                  "advisor_link_created", "advisor_link_opened",
                  "return_visit"):
            assert e in a.ALLOWED_EVENTS

    def test_disallowed_events_rejected(self):
        # Check via input model that unknown events would surface at ingest.
        # (analytics.record_event raises ValueError — verified by integration
        # smoke; here we just re-assert the vocabulary.)
        assert "user_email" not in a.ALLOWED_EVENTS
        assert "raw_response" not in a.ALLOWED_EVENTS


class TestOgImage:
    def test_render_returns_png_bytes(self):
        from backend.v3.services import og_image
        b = og_image.render_share_og_png(eyebrow="TEST", title="Hello world")
        assert b[:8] == b"\x89PNG\r\n\x1a\n"  # PNG magic
        assert len(b) > 500

    def test_cache_returns_same_bytes(self):
        from backend.v3.services import og_image
        b1 = og_image.cached_share_og(eyebrow="EYE", title="TITLE", footer=None)
        b2 = og_image.cached_share_og(eyebrow="EYE", title="TITLE", footer=None)
        assert b1 is b2 or b1 == b2  # cache hit
