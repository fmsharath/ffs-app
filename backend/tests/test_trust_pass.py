"""Trust Pass iteration backend tests — specific_observations, confidence,
scenario_impacts, methodology, pillar_benchmarks, and /api/v1 alias parity."""
import os
import requests
import pytest

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
API = f"{BASE_URL}/api"
API_V1 = f"{BASE_URL}/api/v1"
EXISTING_RESULT_ID = "17f07ed9-30f2-402e-936f-614af4bf5cfc"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def quiz_questions(session):
    r = session.get(f"{API}/quiz/questions")
    assert r.status_code == 200
    return r.json()["questions"]


@pytest.fixture(scope="module")
def submitted_v1(session, quiz_questions):
    # Submit through /api/v1/leads with a varied answer pattern (cycle a..e)
    letters = ["a", "b", "c", "d", "e"]
    answers = [
        {"question_id": q["id"], "option_id": letters[i % len(letters)]}
        for i, q in enumerate(quiz_questions)
    ]
    payload = {
        "name": "TEST_TrustPass",
        "email": "trust_pass@example.com",
        "phone": "+1234567899",
        "age_bracket": "30-44",
        "consent_privacy": True,
        "answers": answers,
    }
    r = session.post(f"{API_V1}/leads", json=payload)
    assert r.status_code == 200, r.text
    return r.json()


# ----- /api/v1/leads response shape -----
class TestLeadsV1Response:
    def test_has_top_level_fields(self, submitted_v1):
        assert "result_id" in submitted_v1
        assert "result" in submitted_v1

    def test_specific_observations_shape(self, submitted_v1):
        res = submitted_v1["result"]
        assert "specific_observations" in res
        obs = res["specific_observations"]
        assert isinstance(obs, list)
        assert len(obs) <= 6
        for o in obs:
            assert set(["id", "qid", "label", "observation", "severity"]).issubset(o.keys())
            assert o["severity"] in ("gap", "watch", "strength")

    def test_specific_observations_sort_order(self, submitted_v1):
        obs = submitted_v1["result"]["specific_observations"]
        sev_rank = {"gap": 0, "watch": 1, "strength": 2}
        ranks = [sev_rank[o["severity"]] for o in obs]
        assert ranks == sorted(ranks), f"Not sorted gaps→watches→strengths: {ranks}"

    def test_confidence_shape(self, submitted_v1):
        c = submitted_v1["result"].get("confidence")
        assert c is not None
        assert c["label"] in ("High", "Medium", "Low")
        assert 0 <= c["percent"] <= 100
        assert isinstance(c["message"], str) and len(c["message"]) > 0
        signals = c["signals"]
        assert isinstance(signals, list) and len(signals) == 3
        labels = [s["label"] for s in signals]
        assert labels == ["Completion", "Answer variety", "Behavioural spread"]

    def test_scenario_impacts_shape(self, submitted_v1):
        si = submitted_v1["result"].get("scenario_impacts")
        assert isinstance(si, list)
        assert 0 <= len(si) <= 3
        top_imp = submitted_v1["result"].get("top_improvements", [])
        assert len(si) == len(top_imp)
        for s in si:
            assert set(["qid", "lift", "from", "to", "ideal_option"]).issubset(s.keys())
            assert s["lift"] >= 0
            assert isinstance(s["ideal_option"], str) and len(s["ideal_option"]) > 0
            assert 0 <= s["from"] <= 100
            assert 0 <= s["to"] <= 100

    def test_methodology_shape(self, submitted_v1):
        m = submitted_v1["result"].get("methodology")
        assert m is not None
        assert "label" in m and "summary" in m
        weights = m["weights"]
        assert isinstance(weights, list) and len(weights) == 4
        pillars = {w["pillar"] for w in weights}
        assert pillars == {
            "Habits & Discipline",
            "Savings & Preparedness",
            "Investing & Wealth",
            "Mindset & Wellbeing",
        }
        assert sum(w["weight"] for w in weights) == 100
        for w in weights:
            assert w["weight"] == 25


# ----- /api/v1/results/{id} -----
class TestResultsV1:
    def test_get_results_v1_has_pillar_benchmarks_key(self, session, submitted_v1):
        rid = submitted_v1["result_id"]
        r = session.get(f"{API_V1}/results/{rid}")
        assert r.status_code == 200
        data = r.json()
        # key must exist always — empty list if insufficient peers, never undefined/error
        assert "pillar_benchmarks" in data
        assert isinstance(data["pillar_benchmarks"], list)
        # Also confirm the result body still carries the new derived fields
        assert "specific_observations" in data["result"]
        assert "confidence" in data["result"]
        assert "scenario_impacts" in data["result"]
        assert "methodology" in data["result"]

    def test_pillar_benchmarks_shape_when_present(self, session, submitted_v1):
        rid = submitted_v1["result_id"]
        r = session.get(f"{API_V1}/results/{rid}")
        data = r.json()
        pbs = data["pillar_benchmarks"]
        assert len(pbs) <= 7
        for pb in pbs:
            assert set([
                "user_percent", "peer_avg_percent", "percentile_in_bracket",
                "rank_top_pct", "peer_total", "label", "id", "age_bracket",
            ]).issubset(pb.keys())
            assert pb["peer_total"] >= 3
            assert 0 <= pb["user_percent"] <= 100
            assert 0 <= pb["peer_avg_percent"] <= 100
            assert 0 <= pb["percentile_in_bracket"] <= 100

    def test_existing_seed_result_id(self, session):
        # Trust Test seed lead from previous iteration must still resolve and carry new fields
        r = session.get(f"{API_V1}/results/{EXISTING_RESULT_ID}")
        if r.status_code == 404:
            pytest.skip("Seed result not present in this environment")
        assert r.status_code == 200
        data = r.json()
        assert "pillar_benchmarks" in data
        assert "specific_observations" in data["result"]
        assert "confidence" in data["result"]
        assert "methodology" in data["result"]


# ----- /api/leads ↔ /api/v1/leads parity -----
class TestAliasParity:
    def test_alias_returns_same_shape(self, session, quiz_questions):
        letters = ["a", "b", "c", "d", "e"]
        answers = [
            {"question_id": q["id"], "option_id": letters[i % len(letters)]}
            for i, q in enumerate(quiz_questions)
        ]
        payload = {
            "name": "TEST_AliasParity",
            "email": "alias_parity@example.com",
            "phone": "+1112223334",
            "age_bracket": "30-44",
            "consent_privacy": True,
            "answers": answers,
        }
        r1 = session.post(f"{API}/leads", json=payload.copy())
        r2 = session.post(f"{API_V1}/leads", json=payload.copy())
        assert r1.status_code == 200 and r2.status_code == 200
        keys1 = set(r1.json()["result"].keys())
        keys2 = set(r2.json()["result"].keys())
        assert keys1 == keys2
        for k in ("specific_observations", "confidence", "scenario_impacts", "methodology"):
            assert k in keys1
            assert k in keys2


# ----- Regressions: existing core endpoints still work -----
class TestRegressions:
    def test_quiz_questions(self, session):
        r = session.get(f"{API}/quiz/questions")
        assert r.status_code == 200
        assert len(r.json()["questions"]) == 32

    def test_admin_login(self, session):
        r = session.post(f"{API}/auth/login",
                         json={"email": "admin@fynfit.com", "password": "FynFit@2025"})
        assert r.status_code == 200
        assert "access_token" in session.cookies

    def test_events_endpoint_accepts(self, session, submitted_v1):
        r = session.post(f"{API}/events", json={
            "event_type": "share_clicked",
            "result_id": submitted_v1["result_id"],
            "payload": {"channel": "test"},
        })
        # accept either 200 or 204
        assert r.status_code in (200, 201, 204)
