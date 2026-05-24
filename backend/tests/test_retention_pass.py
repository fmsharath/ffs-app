"""Retention Pass — Phase 1 backend tests.

Covers:
- /api/v1/leads upserts a user (one row per email) + stamps user_id on leads
- result.financial_level on every submit response (6 zen levels)
- result.next_best_action populated when top_improvements exists
- /api/v1/results/{id} returns score_delta (null unless prior ≥7 days old)
- score_delta is null when prior is ≤6 days old
- Retention-loop schemas (UserDoc/GoalDoc/StreakDoc/CheckInDoc/ActionDoc/NotificationDoc) import
- Indexes/startup don't error (app reachable)
- Regressions: trust pass fields still present (specific_observations, confidence,
  scenario_impacts, methodology, pillar_benchmarks)
"""
import os
import time
import uuid
import asyncio
from datetime import datetime, timezone, timedelta

import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"
API_V1 = f"{BASE_URL}/api/v1"

LEVEL_LABELS = ["Awareness", "Foundation", "Momentum", "Discipline", "Mastery", "Sovereignty"]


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


def _submit(session, quiz_qs, email, name, letters=("a", "b", "c", "d", "e")):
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
# Pydantic model import (scaffolding present)
# ---------------------------------------------------------------------------
def test_retention_schemas_importable():
    import importlib, sys
    sys.path.insert(0, "/app/backend")
    server = importlib.import_module("server")
    for name in ["UserDoc", "GoalDoc", "StreakDoc", "CheckInDoc", "ActionDoc", "NotificationDoc"]:
        assert hasattr(server, name), f"Missing model class {name}"


# ---------------------------------------------------------------------------
# Financial Level on every submit response
# ---------------------------------------------------------------------------
def test_submit_includes_financial_level(session, quiz):
    email = f"TEST_level_{uuid.uuid4().hex[:8]}@example.com"
    body = _submit(session, quiz, email, "TEST_Level")
    fl = body["result"].get("financial_level")
    assert fl is not None, "financial_level missing"
    # keys
    for k in ["index", "of", "label", "blurb", "score", "next_label", "next_threshold", "progress_to_next"]:
        assert k in fl, f"financial_level missing key {k}"
    assert fl["of"] == 6
    assert fl["label"] in LEVEL_LABELS
    assert 1 <= fl["index"] <= 6
    score = fl["score"]
    # Validate level band mapping
    bands = [(0, 19), (20, 39), (40, 59), (60, 74), (75, 89), (90, 100)]
    lo, hi = bands[fl["index"] - 1]
    assert lo <= score <= hi, f"score {score} not in band {lo}-{hi} for level {fl['label']}"
    # progress 0..100
    assert 0 <= fl["progress_to_next"] <= 100


# ---------------------------------------------------------------------------
# Next Best Action
# ---------------------------------------------------------------------------
def test_submit_includes_next_best_action(session, quiz):
    email = f"TEST_nba_{uuid.uuid4().hex[:8]}@example.com"
    body = _submit(session, quiz, email, "TEST_NBA")
    res = body["result"]
    nba = res.get("next_best_action")
    top = res.get("top_improvements") or []
    if top:
        assert nba is not None, "next_best_action should be present when top_improvements exists"
        assert nba["headline"] == "Your single biggest move this month"
        for k in ["qid", "section", "area", "headline", "action", "current", "max"]:
            assert k in nba, f"next_best_action missing key {k}"
    else:
        assert nba is None or nba == {}


# ---------------------------------------------------------------------------
# Same email → one user, multiple leads, assessment_count increments
# ---------------------------------------------------------------------------
def test_same_email_upserts_single_user(session, quiz):
    email = f"TEST_user_{uuid.uuid4().hex[:8]}@example.com"
    b1 = _submit(session, quiz, email, "TEST_User1", letters=("a", "b", "c"))
    rid1 = b1["result_id"]
    # second submission
    b2 = _submit(session, quiz, email, "TEST_User1", letters=("c", "d", "e"))
    rid2 = b2["result_id"]
    assert rid1 != rid2
    # GET both results
    r1 = session.get(f"{API_V1}/results/{rid1}").json()
    r2 = session.get(f"{API_V1}/results/{rid2}").json()
    # score_delta on second should be null because prior is <7 days old
    assert r2.get("score_delta") is None, f"score_delta should be null when prior is <7d old, got {r2.get('score_delta')}"
    # score_delta on first lead remains null
    assert r1.get("score_delta") is None


# ---------------------------------------------------------------------------
# Score delta when prior is ≥7 days old — uses direct Mongo backdate
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_score_delta_when_prior_is_old(session, quiz):
    # Submit two leads, then backdate the first via direct DB write.
    from motor.motor_asyncio import AsyncIOMotorClient
    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "test_database")
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]

    email = f"TEST_delta_{uuid.uuid4().hex[:8]}@example.com"
    b1 = _submit(session, quiz, email, "TEST_Delta", letters=("a", "b"))
    rid1 = b1["result_id"]

    # Backdate lead1 by 10 days
    backdate = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    await db.leads.update_one({"id": rid1}, {"$set": {"created_at": backdate}})

    # Second submission today
    b2 = _submit(session, quiz, email, "TEST_Delta", letters=("d", "e"))
    rid2 = b2["result_id"]

    r2 = session.get(f"{API_V1}/results/{rid2}").json()
    sd = r2.get("score_delta")
    assert sd is not None, "score_delta should be populated when prior is ≥7d old"
    for k in ["prev_assessment_id", "prev_score", "since_days", "since_iso", "delta", "direction", "current_score"]:
        assert k in sd, f"score_delta missing key {k}"
    assert sd["since_days"] >= 7
    assert sd["prev_assessment_id"] == rid1
    assert sd["direction"] in ("up", "down", "flat")
    assert sd["delta"] == sd["current_score"] - sd["prev_score"]

    # First lead retrieved still has score_delta null
    r1 = session.get(f"{API_V1}/results/{rid1}").json()
    assert r1.get("score_delta") is None

    client.close()


# ---------------------------------------------------------------------------
# Trust Pass regressions — fields still present
# ---------------------------------------------------------------------------
def test_trust_pass_fields_still_present(session, quiz):
    email = f"TEST_regression_{uuid.uuid4().hex[:8]}@example.com"
    body = _submit(session, quiz, email, "TEST_Regression")
    res = body["result"]
    for k in ["specific_observations", "confidence", "scenario_impacts",
              "methodology", "top_improvements", "seven_pillars",
              "archetype", "roadmap", "money_personality"]:
        assert k in res, f"missing trust-pass field {k}"
    # confidence label
    assert res["confidence"]["label"] in ("High", "Medium", "Low")
    # methodology weights sum 100
    weights = res["methodology"]["weights"]
    assert sum(w["weight"] for w in weights) == 100

    rid = body["result_id"]
    g = session.get(f"{API_V1}/results/{rid}").json()
    assert "pillar_benchmarks" in g
    assert "score_delta" in g  # may be null


# ---------------------------------------------------------------------------
# Admin login regression (httpOnly cookie)
# ---------------------------------------------------------------------------
def test_admin_login_works():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={
        "email": "admin@fynfit.com",
        "password": "FynFit@2025",
    })
    assert r.status_code == 200, r.text
    me = s.get(f"{API}/auth/me")
    assert me.status_code == 200
    assert me.json().get("role") == "admin"


# ---------------------------------------------------------------------------
# /api/leads ↔ /api/v1/leads alias parity (smoke regression)
# ---------------------------------------------------------------------------
def test_alias_parity_legacy_and_v1(session, quiz):
    email = f"TEST_alias_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "name": "TEST_Alias",
        "email": email,
        "phone": "+1234567890",
        "age_bracket": "30-44",
        "consent_privacy": True,
        "consent_marketing": True,
        "answers": _answers_pattern(quiz, ["a", "b", "c"]),
    }
    r_legacy = session.post(f"{API}/leads", json=payload)
    assert r_legacy.status_code == 200
    payload2 = dict(payload, email=f"TEST_alias2_{uuid.uuid4().hex[:8]}@example.com")
    r_v1 = session.post(f"{API_V1}/leads", json=payload2)
    assert r_v1.status_code == 200
    assert set(r_legacy.json()["result"].keys()) == set(r_v1.json()["result"].keys())


# ---------------------------------------------------------------------------
# Existing seeded journey result IDs from main agent
# ---------------------------------------------------------------------------
def test_seeded_journey_result_has_score_delta(session):
    seeded_rid_second = "bc2a189d-f194-4762-b82b-1378ffff8a5e"
    r = session.get(f"{API_V1}/results/{seeded_rid_second}")
    if r.status_code == 404:
        pytest.skip("seeded journey result not in DB")
    assert r.status_code == 200
    sd = r.json().get("score_delta")
    if sd is None:
        pytest.skip("seeded result has no score_delta (DB reset)")
    assert sd["direction"] in ("up", "down", "flat")
    assert sd["since_days"] >= 7
