"""
Iteration 6 — "No-paid-deps" pass regression suite.
Covers Cost-of-Status-Quo, Archetypes index + detail, Result Twin,
advisor_brief_downloaded event whitelist.
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://money-fit-assessment.preview.emergentagent.com").rstrip("/")
SEED_RID = "bc2a189d-f194-4762-b82b-1378ffff8a5e"
ARCHETYPE_IDS = ["visionary", "steady_builder", "cautious_saver", "bold_investor", "aspirant", "drifter"]


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json"})
    return sess


# ---------- Cost of Status Quo ----------
class TestCostOfStatusQuo:
    def test_csq_present_with_required_keys(self, s):
        r = s.get(f"{BASE_URL}/api/v1/results/{SEED_RID}")
        assert r.status_code == 200
        result = r.json().get("result") or r.json()
        csq = result.get("cost_of_status_quo")
        assert csq is not None, "cost_of_status_quo must be present for a result with non-zero gaps"
        required = {"total_lift_points", "monthly_redirect_inr", "years_horizon",
                    "wealth_foregone_inr", "wealth_foregone_lakhs", "headline",
                    "subheadline", "assumptions"}
        assert required.issubset(csq.keys()), f"missing keys: {required - set(csq.keys())}"
        assert isinstance(csq["assumptions"], list) and len(csq["assumptions"]) >= 3
        assert csq["wealth_foregone_lakhs"] > 0
        assert csq["monthly_redirect_inr"] > 0
        assert "lakh" in csq["headline"].lower() or "₹" in csq["headline"]

    def test_csq_years_horizon_is_one_of_expected_buckets(self, s):
        r = s.get(f"{BASE_URL}/api/v1/results/{SEED_RID}")
        result = r.json().get("result") or r.json()
        csq = result["cost_of_status_quo"]
        # Allowed by derive_cost_of_status_quo: 10, 20, or 25
        assert csq["years_horizon"] in (10, 20, 25)


# ---------- Archetypes ----------
class TestArchetypes:
    def test_list_returns_six(self, s):
        r = s.get(f"{BASE_URL}/api/v1/archetypes")
        assert r.status_code == 200
        body = r.json()
        arr = body.get("archetypes") if isinstance(body, dict) else body
        assert isinstance(arr, list)
        assert len(arr) == 6
        ids = [a["id"] for a in arr]
        for expected in ARCHETYPE_IDS:
            assert expected in ids
        for a in arr:
            assert {"id", "label", "tagline"}.issubset(a.keys())

    @pytest.mark.parametrize("aid", ARCHETYPE_IDS)
    def test_detail_returns_rich_profile(self, s, aid):
        r = s.get(f"{BASE_URL}/api/v1/archetypes/{aid}")
        assert r.status_code == 200, f"{aid} status {r.status_code}"
        d = r.json()
        for k in ("id", "label", "long_description", "famous_traits", "common_habits", "growth_edge", "stats"):
            assert k in d, f"{aid} missing key {k}"
        assert d["id"] == aid
        assert isinstance(d["famous_traits"], list) and len(d["famous_traits"]) >= 1
        assert isinstance(d["common_habits"], list) and len(d["common_habits"]) >= 1
        stats = d["stats"]
        for sk in ("count", "total_leads", "population_pct", "avg_score"):
            assert sk in stats, f"{aid} stats missing {sk}"

    def test_unknown_slug_404(self, s):
        r = s.get(f"{BASE_URL}/api/v1/archetypes/this_is_not_real")
        assert r.status_code == 404


# ---------- Result Twin ----------
class TestResultTwin:
    def test_twin_endpoint_returns_envelope(self, s):
        r = s.get(f"{BASE_URL}/api/v1/results/{SEED_RID}/twin")
        assert r.status_code == 200
        body = r.json()
        assert "twin" in body
        twin = body["twin"]
        if twin is not None:
            for k in ("age_bracket", "profession", "score", "archetype_label", "vector", "similarity_score"):
                assert k in twin, f"missing {k}"
            assert isinstance(twin["vector"], list) and len(twin["vector"]) == 4
            assert 0 <= twin["similarity_score"] <= 100

    def test_twin_does_not_500_for_unknown_id(self, s):
        r = s.get(f"{BASE_URL}/api/v1/results/non-existent-id-zzz/twin")
        # Should be 404 or 200 with null — never 500
        assert r.status_code != 500
        assert r.status_code in (200, 404)


# ---------- Events whitelist ----------
class TestAdvisorBriefEvent:
    def test_advisor_brief_downloaded_accepted(self, s):
        r = s.post(f"{BASE_URL}/api/v1/events",
                   json={"event_type": "advisor_brief_downloaded", "result_id": SEED_RID})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d.get("ok") is True
        assert d.get("stored") is True


# ---------- Regression: existing endpoints still up ----------
class TestRegression:
    def test_quiz_questions_public(self, s):
        r = s.get(f"{BASE_URL}/api/v1/quiz/questions")
        assert r.status_code == 200
        assert isinstance(r.json().get("questions"), list)

    def test_public_stats(self, s):
        r = s.get(f"{BASE_URL}/api/v1/stats/public")
        assert r.status_code == 200

    def test_admin_login_and_me(self, s):
        sess = requests.Session()
        r = sess.post(f"{BASE_URL}/api/auth/login",
                      json={"email": "admin@fynfit.com", "password": "FynFit@2025"})
        assert r.status_code == 200, r.text
        me = sess.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 200
        assert me.json().get("role") == "admin"

    def test_seeded_result_has_existing_viral_hooks(self, s):
        r = s.get(f"{BASE_URL}/api/v1/results/{SEED_RID}")
        result = r.json().get("result") or r.json()
        # ensures iter-5 fields are still hydrated
        assert "wealth_superpower" in result
        assert "wealth_blocker" in result
        assert "contradictions" in result
        assert "rarity" in result or "rarity" in (r.json() or {})
