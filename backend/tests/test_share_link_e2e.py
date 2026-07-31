"""E2E tests for Advisor Handoff share-link endpoints via public URL."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://money-fit-assessment.preview.emergentagent.com").rstrip("/")
ASSESSMENT_ID = "ff6ec92c-6403-4d72-9cd5-79594d139ef5"


@pytest.fixture(scope="module")
def api():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---- RC-1 baseline still works ----
class TestRC1Baseline:
    def test_health_config(self, api):
        r = api.get(f"{BASE_URL}/api/v3/health/config")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

    def test_admin_integrity_audit(self, api):
        r = api.get(f"{BASE_URL}/api/v3/admin/integrity-audit")
        assert r.status_code == 200

    def test_assessment_share_card(self, api):
        r = api.get(f"{BASE_URL}/api/v3/assessments/{ASSESSMENT_ID}/share-card")
        assert r.status_code == 200
        data = r.json()
        assert "slots" in data
        assert len(data["slots"]) == 9

    def test_assessment_narrative(self, api):
        r = api.get(f"{BASE_URL}/api/v3/assessments/{ASSESSMENT_ID}/narrative")
        assert r.status_code == 200
        data = r.json()
        assert "blocks" in data
        assert len(data["blocks"]) == 8
        assert "ainc_engine_version" in data


# ---- Share Link Minting ----
class TestShareLinkMint:
    def test_mint_default(self, api):
        r = api.post(f"{BASE_URL}/api/v3/assessments/{ASSESSMENT_ID}/share-links", json={})
        assert r.status_code == 200, r.text
        data = r.json()
        assert len(data["share_token"]) >= 32
        assert data["share_path"] == f"/v3/share/{data['share_token']}"
        assert data["mode"] == "advisor"
        assert data["expires_at"] is not None
        pytest.shared_token = data["share_token"]

    def test_mint_client_mode_7day(self, api):
        r = api.post(f"{BASE_URL}/api/v3/assessments/{ASSESSMENT_ID}/share-links",
                     json={"mode": "client", "expiry_days": 7})
        assert r.status_code == 200
        data = r.json()
        assert data["mode"] == "client"
        pytest.client_token = data["share_token"]

    def test_mint_rejects_unknown_mode(self, api):
        r = api.post(f"{BASE_URL}/api/v3/assessments/{ASSESSMENT_ID}/share-links",
                     json={"mode": "hacker"})
        assert r.status_code == 422

    def test_mint_rejects_bad_expiry(self, api):
        r = api.post(f"{BASE_URL}/api/v3/assessments/{ASSESSMENT_ID}/share-links",
                     json={"expiry_days": 9999})
        assert r.status_code == 422

    def test_mint_rejects_nonexistent_assessment(self, api):
        r = api.post(f"{BASE_URL}/api/v3/assessments/does-not-exist-xyz/share-links", json={})
        assert r.status_code == 404


# ---- Share Link Consumption ----
class TestShareLinkConsume:
    def test_meta_no_assessment_id_leak(self, api):
        r = api.get(f"{BASE_URL}/api/v3/share/{pytest.shared_token}/meta")
        assert r.status_code == 200
        data = r.json()
        assert set(data.keys()) == {"share_token", "mode", "created_at", "expires_at"}
        assert "assessment_id" not in data

    def test_share_card_by_token(self, api):
        r = api.get(f"{BASE_URL}/api/v3/share/{pytest.shared_token}/share-card")
        assert r.status_code == 200
        data = r.json()
        assert len(data["slots"]) == 9
        assert "layout_version" in data

    def test_narrative_by_token(self, api):
        r = api.get(f"{BASE_URL}/api/v3/share/{pytest.shared_token}/narrative")
        assert r.status_code == 200
        data = r.json()
        assert len(data["blocks"]) == 8
        assert "ainc_engine_version" in data

    def test_bad_token_404(self, api):
        r = api.get(f"{BASE_URL}/api/v3/share/nonexistent-token-abc/share-card")
        assert r.status_code == 404
        assert r.json()["detail"]["code"] == "share_link_not_found"

    def test_meta_bad_token_404(self, api):
        r = api.get(f"{BASE_URL}/api/v3/share/nonexistent-token-abc/meta")
        assert r.status_code == 404


# ---- List ----
class TestList:
    def test_list_share_links(self, api):
        r = api.get(f"{BASE_URL}/api/v3/assessments/{ASSESSMENT_ID}/share-links")
        assert r.status_code == 200
        links = r.json()["links"]
        assert len(links) >= 2
        tokens = [l["share_token"] for l in links]
        assert pytest.shared_token in tokens
        # newest first
        assert links[0]["created_at"] >= links[-1]["created_at"]


# ---- Revoke ----
class TestRevoke:
    def test_revoke_client_token(self, api):
        r = api.post(f"{BASE_URL}/api/v3/share/{pytest.client_token}/revoke")
        assert r.status_code == 200
        assert r.json()["revoked"] is True

    def test_revoke_idempotent(self, api):
        r = api.post(f"{BASE_URL}/api/v3/share/{pytest.client_token}/revoke")
        assert r.status_code == 200
        assert r.json()["revoked"] is True

    def test_revoked_share_card_410(self, api):
        r = api.get(f"{BASE_URL}/api/v3/share/{pytest.client_token}/share-card")
        assert r.status_code == 410
        assert r.json()["detail"]["code"] == "share_link_revoked"

    def test_revoked_narrative_410(self, api):
        r = api.get(f"{BASE_URL}/api/v3/share/{pytest.client_token}/narrative")
        assert r.status_code == 410

    def test_revoke_bad_token_404(self, api):
        r = api.post(f"{BASE_URL}/api/v3/share/does-not-exist-abc/revoke")
        assert r.status_code == 404
