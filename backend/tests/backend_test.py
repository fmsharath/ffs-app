"""FynFit backend tests"""
import os
import requests
import pytest

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://money-fit-assessment.preview.emergentagent.com').rstrip('/')
API = f"{BASE_URL}/api"
# Test admin credentials — read from env so secrets never live in source.
# Defaults match the local seed in server.py startup_event (also env-driven).
ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'admin@fynfit.com')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')
if not ADMIN_PASSWORD:
    pytest.skip("ADMIN_PASSWORD env var not set — skipping admin-gated tests", allow_module_level=True)


@pytest.fixture
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture
def admin_session(session):
    r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return session


# Quiz
def test_quiz_questions(session):
    r = session.get(f"{API}/quiz/questions")
    assert r.status_code == 200
    data = r.json()
    assert len(data["questions"]) == 16
    assert len(data["categories"]) == 4
    # ensure no score leak
    assert "score" not in data["questions"][0]["options"][0]
    cats = {c["id"] for c in data["categories"]}
    assert cats == {"savings", "behaviour", "investments", "insurance"}


# Lead submit + results
@pytest.fixture(scope="module")
def submitted_lead():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    qres = s.get(f"{API}/quiz/questions").json()
    answers = [{"question_id": q["id"], "option_id": "c"} for q in qres["questions"]]
    payload = {"name": "TEST_User", "email": "test_user@example.com", "phone": "+1234567890", "answers": answers}
    r = s.post(f"{API}/leads", json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def test_lead_submission_response(submitted_lead):
    assert "result_id" in submitted_lead
    res = submitted_lead["result"]
    assert "overall_percent" in res
    assert "verdict" in res
    assert len(res["categories"]) == 4
    # each "c" option scores 5 or 6 -> percent should be in mid range
    assert 50 <= res["overall_percent"] <= 80


def test_get_result_excludes_pii(submitted_lead, session):
    rid = submitted_lead["result_id"]
    r = session.get(f"{API}/results/{rid}")
    assert r.status_code == 200
    data = r.json()
    assert data["result_id"] == rid
    assert data["name"] == "TEST_User"
    assert "email" not in data
    assert "phone" not in data
    assert "answers" not in data
    assert len(data["result"]["categories"]) == 4


def test_get_result_not_found(session):
    r = session.get(f"{API}/results/nonexistent-id")
    assert r.status_code == 404


# Auth
def test_login_wrong_creds(session):
    r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": "wrong"})
    assert r.status_code == 401


def test_login_success_sets_cookie(session):
    r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    assert "access_token" in session.cookies
    data = r.json()
    assert data["email"] == ADMIN_EMAIL
    assert data["role"] == "admin"


# Admin endpoints
def test_admin_leads_unauthorized(session):
    s = requests.Session()
    r = s.get(f"{API}/admin/leads")
    assert r.status_code == 401


def test_admin_leads_authorized(admin_session, submitted_lead):
    r = admin_session.get(f"{API}/admin/leads")
    assert r.status_code == 200
    data = r.json()
    assert "leads" in data and "total" in data
    assert any(l["id"] == submitted_lead["result_id"] for l in data["leads"])


def test_admin_stats(admin_session, submitted_lead):
    r = admin_session.get(f"{API}/admin/stats")
    assert r.status_code == 200
    data = r.json()
    assert "total_leads" in data and "avg_score" in data
    assert data["total_leads"] >= 1


def test_admin_stats_unauthorized():
    r = requests.get(f"{API}/admin/stats")
    assert r.status_code == 401
