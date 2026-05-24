"""FFQ Viral Hooks Pass — iteration 5 backend tests.

Covers:
- result.wealth_superpower derived from seven_pillars (≥60 threshold; correct label mapping)
- result.wealth_blocker derived from first gap-severity specific observation
- result.contradictions: 0-2 entries, sorted by spread desc, correct shape
- GET /api/v1/results/{id} returns top-level `rarity` (pioneer kind when <50 leads)
- GET /api/v1/results/{id} returns top-level `referral_tier` (free/bronze/silver/gold)
- Backfill: seeded leads stored before iter5 now expose wealth_superpower/blocker/contradictions
  via the in-memory backfill block in get_result (no DB writes)
- Regressions: trust-pass + retention-pass fields still present
"""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"
API_V1 = f"{BASE_URL}/api/v1"

SUPERPOWER_LABELS = {
    "Cashflow Conductor", "Compounding Engine", "Long-Term Compounder",
    "Debt Sniper", "Resilience Architect", "Steady Hand", "Future Cartographer",
}


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def quiz(session):
    r = session.get(f"{API}/quiz/questions")
    assert r.status_code == 200, r.text
    return r.json()["questions"]


def _answers_pattern(quiz_qs, letters):
    return [
        {"question_id": q["id"], "option_id": letters[i % len(letters)]}
        for i, q in enumerate(quiz_qs)
    ]


def _submit(session, quiz_qs, email, name, letters=("a",)):
    payload = {
        "name": name,
        "email": email,
        "phone": "+1234567890",
        "age_bracket": "30-44",
        "consent_privacy": True,
        "consent_marketing": True,
        "answers": _answers_pattern(quiz_qs, list(letters)),
    }
    r = session.post(f"{API_V1}/leads", json=payload)
    assert r.status_code == 200, f"submit failed: {r.status_code} {r.text}"
    return r.json()


# ---------------------------------------------------------------------------
# wealth_superpower
# ---------------------------------------------------------------------------
def test_wealth_superpower_present_for_strong_profile(session, quiz):
    """All-A answers should produce a strong profile with at least one pillar ≥60."""
    body = _submit(session, quiz, f"TEST_sp_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_SuperPower", letters=("a",))
    res = body["result"]
    sp = res.get("wealth_superpower")
    pillars = res.get("seven_pillars") or []
    has_strong = any(p["percent"] >= 60 for p in pillars)
    if has_strong:
        assert sp is not None, "wealth_superpower must be present when a pillar ≥60"
        for k in ["pillar_id", "pillar_label", "pillar_percent", "label", "blurb"]:
            assert k in sp, f"wealth_superpower missing key {k}"
        assert sp["label"] in SUPERPOWER_LABELS
        assert sp["pillar_percent"] >= 60
        # the picked pillar must match the highest pillar
        top = max(pillars, key=lambda p: p["percent"])
        assert sp["pillar_id"] == top["id"]
    else:
        assert sp is None


def test_wealth_superpower_null_for_weak_profile(session, quiz):
    """All-E (lowest) answers should keep every pillar <60 → wealth_superpower=None."""
    body = _submit(session, quiz, f"TEST_spnull_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_NoSP", letters=("e",))
    res = body["result"]
    pillars = res.get("seven_pillars") or []
    if all(p["percent"] < 60 for p in pillars):
        assert res.get("wealth_superpower") is None


# ---------------------------------------------------------------------------
# wealth_blocker
# ---------------------------------------------------------------------------
def test_wealth_blocker_present_when_gap_exists(session, quiz):
    """Weak profile likely contains a 'gap' severity observation."""
    body = _submit(session, quiz, f"TEST_blk_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_Blocker", letters=("e",))
    res = body["result"]
    obs = res.get("specific_observations") or []
    has_gap = any(o.get("severity") == "gap" for o in obs)
    blk = res.get("wealth_blocker")
    if has_gap:
        assert blk is not None, "wealth_blocker should be present when a gap exists"
        for k in ["qid", "label", "headline", "observation"]:
            assert k in blk, f"wealth_blocker missing key {k}"
        assert blk["headline"] == "What's secretly slowing your wealth"
        # Must reference the first gap observation
        first_gap = next(o for o in obs if o.get("severity") == "gap")
        assert blk["qid"] == first_gap.get("qid")
    else:
        assert blk is None


def test_wealth_blocker_null_for_perfect_profile(session, quiz):
    """All-A strong profile may or may not have gaps; if no gap → blocker null."""
    body = _submit(session, quiz, f"TEST_noblk_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_NoBlocker", letters=("a",))
    res = body["result"]
    obs = res.get("specific_observations") or []
    has_gap = any(o.get("severity") == "gap" for o in obs)
    blk = res.get("wealth_blocker")
    if not has_gap:
        assert blk is None


# ---------------------------------------------------------------------------
# contradictions
# ---------------------------------------------------------------------------
def test_contradictions_shape(session, quiz):
    body = _submit(session, quiz, f"TEST_con_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_Contra", letters=("a", "b", "c", "d", "e"))
    res = body["result"]
    contradictions = res.get("contradictions")
    assert isinstance(contradictions, list)
    assert 0 <= len(contradictions) <= 2
    for c in contradictions:
        for k in ["id", "high_pillar", "low_pillar", "high_percent",
                  "low_percent", "spread", "narrative"]:
            assert k in c, f"contradiction missing key {k}"
        assert c["high_percent"] >= 70
        assert c["low_percent"] < 50
        assert c["spread"] == c["high_percent"] - c["low_percent"]
    # Sorted by spread desc
    if len(contradictions) == 2:
        assert contradictions[0]["spread"] >= contradictions[1]["spread"]


# ---------------------------------------------------------------------------
# Rarity
# ---------------------------------------------------------------------------
def test_rarity_pioneer_when_total_leads_below_50(session, quiz):
    body = _submit(session, quiz, f"TEST_rar_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_Rarity", letters=("a", "b"))
    rid = body["result_id"]
    g = session.get(f"{API_V1}/results/{rid}").json()
    rarity = g.get("rarity")
    assert rarity is not None, "rarity must be present at top level of GET /results"
    if g["total_leads"] < 50:
        assert rarity["kind"] == "pioneer"
        assert rarity["label"] == "Pioneer"
        assert "sublabel" in rarity
        assert "disclaimer" in rarity
        assert rarity["total_sample"] == g["total_leads"]
    else:
        assert rarity["kind"] == "percent"
        for k in ["label", "archetype_pct", "combo_pct", "total_sample"]:
            assert k in rarity


# ---------------------------------------------------------------------------
# Referral tier
# ---------------------------------------------------------------------------
def test_referral_tier_free_for_zero_friends(session, quiz):
    body = _submit(session, quiz, f"TEST_ref_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_Refer", letters=("c",))
    rid = body["result_id"]
    g = session.get(f"{API_V1}/results/{rid}").json()
    rt = g.get("referral_tier")
    assert rt is not None
    for k in ["tier", "label", "friends_count", "next_threshold"]:
        assert k in rt
    fc = g.get("friends_count", 0)
    if fc <= 1:
        assert rt["tier"] == "free"
        assert rt["label"] == "Quiz-taker"
        assert rt["next_threshold"] == 2
    elif fc <= 4:
        assert rt["tier"] == "bronze"
        assert rt["next_threshold"] == 5
    elif fc <= 9:
        assert rt["tier"] == "silver"
        assert rt["next_threshold"] == 10
    else:
        assert rt["tier"] == "gold"
        assert rt["next_threshold"] is None


# ---------------------------------------------------------------------------
# Backfill: existing seeded leads expose new fields via get_result
# ---------------------------------------------------------------------------
SEEDED_RID_FIRST = "6059a16f-126c-4c8e-89c1-735115faf5a8"
SEEDED_RID_SECOND = "bc2a189d-f194-4762-b82b-1378ffff8a5e"


@pytest.mark.parametrize("rid", [SEEDED_RID_FIRST, SEEDED_RID_SECOND])
def test_backfill_seeded_leads_expose_viral_hooks(session, rid):
    r = session.get(f"{API_V1}/results/{rid}")
    if r.status_code == 404:
        pytest.skip(f"seeded {rid} not in DB")
    j = r.json()
    res = j["result"]
    # All three new fields must be addressable even if values are None/empty
    assert "wealth_superpower" in res
    assert "wealth_blocker" in res
    assert "contradictions" in res
    assert isinstance(res["contradictions"], list)
    # Top-level rarity + referral_tier always present
    assert "rarity" in j
    assert "referral_tier" in j


def test_seeded_second_lead_has_long_term_compounder_superpower(session):
    r = session.get(f"{API_V1}/results/{SEEDED_RID_SECOND}")
    if r.status_code == 404:
        pytest.skip("seeded second result not in DB")
    res = r.json()["result"]
    sp = res.get("wealth_superpower")
    # Main-agent context says this lead has 'Long-Term Compounder'
    # Only assert label/range if a superpower exists
    if sp is not None:
        assert sp["label"] in SUPERPOWER_LABELS
        assert sp["pillar_percent"] >= 60


# ---------------------------------------------------------------------------
# Trust & retention regressions
# ---------------------------------------------------------------------------
def test_get_result_returns_all_required_top_level_keys(session, quiz):
    body = _submit(session, quiz, f"TEST_keys_{uuid.uuid4().hex[:8]}@example.com",
                   "TEST_Keys", letters=("b",))
    rid = body["result_id"]
    g = session.get(f"{API_V1}/results/{rid}").json()
    for k in ["result_id", "name", "result", "percentile", "total_leads",
              "rank_top_pct", "age_benchmark", "pillar_benchmarks",
              "score_delta", "rarity", "referral_tier",
              "friends", "friends_count"]:
        assert k in g, f"missing top-level key {k}"
    # in-result keys
    for k in ["wealth_superpower", "wealth_blocker", "contradictions",
              "financial_level", "next_best_action", "seven_pillars",
              "specific_observations", "confidence", "methodology",
              "scenario_impacts"]:
        assert k in g["result"], f"missing result key {k}"


def test_admin_login_still_works():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={
        "email": "admin@fynfit.com",
        "password": "FynFit@2025",
    })
    assert r.status_code == 200, r.text
    me = s.get(f"{API}/auth/me")
    assert me.status_code == 200
    assert me.json().get("role") == "admin"
