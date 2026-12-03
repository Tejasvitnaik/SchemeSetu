"""Integration tests for SchemeSetu Flask routes, Auth gateway, and APIs."""

import pytest

from app import create_app


class _StubUserDataService:
    """In-memory stub simulating SupabaseUserDataService for offline tests."""

    def __init__(self):
        self.profiles = [
            {
                "id": "11111111-1111-1111-1111-111111111111",
                "user_id": "user-123",
                "profile_name": "Ramesh Gowda",
                "relation": "Self",
                "beneficiary_category": "Farmer",
                "age": 44,
                "state": "Karnataka",
                "annual_income": 120000,
                "owns_land": True,
            }
        ]
        self.saved = ["pm-kisan"]
        self.checklists = {}

    def list_family_profiles(self, access_token, user_id):
        return list(self.profiles)

    def create_family_profile(self, access_token, user_id, profile):
        created = {"id": "22222222-2222-2222-2222-222222222222", "user_id": user_id, **profile}
        self.profiles.append(created)
        return created

    def update_family_profile(self, access_token, user_id, profile_id, profile):
        for idx, item in enumerate(self.profiles):
            if item["id"] == profile_id:
                self.profiles[idx] = {**item, **profile}
                return self.profiles[idx]
        return None

    def delete_family_profile(self, access_token, user_id, profile_id):
        before = len(self.profiles)
        self.profiles = [p for p in self.profiles if p["id"] != profile_id]
        return len(self.profiles) < before

    def list_saved_schemes(self, access_token, user_id):
        return list(self.saved)

    def toggle_saved_scheme(self, access_token, user_id, scheme_id):
        if scheme_id in self.saved:
            self.saved.remove(scheme_id)
            return False, list(self.saved)
        self.saved.append(scheme_id)
        return True, list(self.saved)

    def get_checklist_map(self, access_token, user_id):
        return dict(self.checklists)

    def upsert_checklist_item(self, access_token, user_id, family_profile_id, scheme_id, doc_key, is_available):
        self.checklists.setdefault(family_profile_id, {}).setdefault(scheme_id, {})[doc_key] = is_available
        return {
            "family_profile_id": family_profile_id,
            "scheme_id": scheme_id,
            "doc_key": doc_key,
            "is_available": is_available,
        }


@pytest.fixture()
def client():
    app = create_app(supabase_enabled=False)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def auth_client():
    stub_service = _StubUserDataService()
    app = create_app(user_data_service=stub_service, supabase_enabled=True)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health_and_schemes_api(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    health_data = health.get_json()
    assert health_data["status"] == "ok"
    assert health_data["data_backend"] == "json"
    assert health_data["total_schemes"] >= 14

    schemes_res = client.get("/api/schemes?government_level=Karnataka")
    assert schemes_res.status_code == 200
    schemes_data = schemes_res.get_json()
    assert schemes_data["count"] > 0
    assert all(s["government_level"] == "Karnataka" for s in schemes_data["schemes"])

    detail_res = client.get("/api/schemes/pm-kisan")
    assert detail_res.status_code == 200
    assert detail_res.get_json()["scheme"]["id"] == "pm-kisan"

    missing_res = client.get("/api/schemes/nonexistent-scheme")
    assert missing_res.status_code == 404


def test_profile_validation_and_match_api(client):
    bad_profile = client.post(
        "/api/profile",
        json={"profile": {"age": 190, "beneficiary_category": "InvalidCat"}},
    )
    assert bad_profile.status_code == 400
    assert "errors" in bad_profile.get_json()

    valid_profile = client.post(
        "/api/profile",
        json={
            "profile": {
                "profile_name": "Test Farmer",
                "beneficiary_category": "Farmer",
                "age": 42,
                "state": "Karnataka",
                "annual_income": 100000,
                "owns_land": True,
            }
        },
    )
    assert valid_profile.status_code == 200
    vp_data = valid_profile.get_json()
    assert vp_data["valid"] is True
    assert vp_data["completeness"]["completeness_percent"] == 100

    match_res = client.post(
        "/api/match",
        json={
            "profile": {
                "beneficiary_category": "Senior Citizen",
                "age": 75,
                "state": "Karnataka",
                "annual_income": 15000,
                "is_bpl": True,
                "receives_govt_pension": False,
                "uses_cghs_echs": False,
            }
        },
    )
    assert match_res.status_code == 200
    match_data = match_res.get_json()
    assert match_data["status_counts"]["Likely Eligible"] >= 3


def test_html_pages_render_offline_mode(client):
    pages = [
        "/",
        "/profile",
        "/results",
        "/schemes/pm-kisan",
        "/saved",
        "/checklist",
        "/about",
        "/login",
        "/register",
    ]
    for path in pages:
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}, got {resp.status_code}"

    not_found = client.get("/schemes/unknown-id")
    assert not_found.status_code == 404


def test_auth_gateway_and_protected_routes(auth_client):
    # Unauthenticated visitor hitting / is redirected to /login
    root_resp = auth_client.get("/")
    assert root_resp.status_code == 302
    assert "/login" in root_resp.headers["Location"]

    # Login and Register pages render cleanly
    assert auth_client.get("/login").status_code == 200
    assert auth_client.get("/register").status_code == 200

    # Protected APIs reject unauthenticated callers
    assert auth_client.get("/api/family-profiles").status_code == 401

    # Registration validation checks email, password, and required profile fields
    bad_reg = auth_client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "123", "profile": {}},
    )
    assert bad_reg.status_code == 400
    err_fields = bad_reg.get_json()["errors"]
    assert "email" in err_fields
    assert "password" in err_fields
    assert "beneficiary_category" in err_fields

    # Simulate authenticated Supabase session
    with auth_client.session_transaction() as sess:
        sess["sb_access_token"] = "fake-jwt"
        sess["sb_refresh_token"] = "fake-refresh"
        sess["sb_user"] = {"id": "user-123", "email": "ramesh@example.com", "profile_name": "Ramesh Gowda"}

    assert auth_client.get("/").status_code == 200
    assert auth_client.get("/profile").status_code == 200
    assert auth_client.get("/results").status_code == 200
    assert auth_client.get("/saved").status_code == 200
    assert auth_client.get("/checklist").status_code == 200

    prof_res = auth_client.get("/api/family-profiles")
    assert prof_res.status_code == 200
    assert len(prof_res.get_json()["profiles"]) == 1

    toggle_res = auth_client.post("/api/saved-schemes/toggle", json={"scheme_id": "pmfby"})
    assert toggle_res.status_code == 200
    assert "pmfby" in toggle_res.get_json()["scheme_ids"]

    cl_res = auth_client.post(
        "/api/checklists",
        json={
            "family_profile_id": "11111111-1111-1111-1111-111111111111",
            "scheme_id": "pm-kisan",
            "doc_key": "doc_0",
            "is_available": True,
        },
    )
    assert cl_res.status_code == 200
    assert cl_res.get_json()["item"]["is_available"] is True

    # Logout clears session
    logout_res = auth_client.get("/logout")
    assert logout_res.status_code == 302
    assert auth_client.get("/api/family-profiles").status_code == 401


def test_auth_forms_disable_email_autofill(auth_client):
    login_html = auth_client.get("/login").get_data(as_text=True)
    assert 'id="login_email"' in login_html
    assert 'id="reg_email"' in login_html
    assert 'autocomplete="email"' not in login_html
    assert 'autocomplete="off"' in login_html
    assert 'readonly' in login_html


def test_user_state_and_saved_scheme_roundtrip(auth_client):
    assert auth_client.get("/api/user-state").status_code == 401

    with auth_client.session_transaction() as sess:
        sess["sb_access_token"] = "fake-jwt"
        sess["sb_refresh_token"] = "fake-refresh"
        sess["sb_user"] = {"id": "user-123", "email": "ramesh@example.com", "profile_name": "Ramesh Gowda"}

    state_before = auth_client.get("/api/user-state")
    assert state_before.status_code == 200
    data_before = state_before.get_json()
    assert len(data_before["profiles"]) == 1
    assert data_before["scheme_ids"] == ["pm-kisan"]

    save_res = auth_client.post("/api/saved-schemes/toggle", json={"scheme_id": "ka-vidyasiri"})
    assert save_res.status_code == 200
    assert save_res.get_json()["saved"] is True
    assert "ka-vidyasiri" in save_res.get_json()["scheme_ids"]

    state_after = auth_client.get("/api/user-state").get_json()
    assert "ka-vidyasiri" in state_after["scheme_ids"]

    saved_list = auth_client.get("/api/saved-schemes").get_json()
    assert "ka-vidyasiri" in saved_list["scheme_ids"]

    unsave_res = auth_client.post("/api/saved-schemes/toggle", json={"scheme_id": "ka-vidyasiri"})
    assert unsave_res.status_code == 200
    assert unsave_res.get_json()["saved"] is False
    assert "ka-vidyasiri" not in unsave_res.get_json()["scheme_ids"]


def test_expired_jwt_without_refresh_returns_401():
    class _ExpiredStub(_StubUserDataService):
        def list_saved_schemes(self, access_token, user_id):
            raise RuntimeError("JWT expired")

    app = create_app(user_data_service=_ExpiredStub(), supabase_enabled=True)
    app.config["TESTING"] = True
    with app.test_client() as c:
        with c.session_transaction() as sess:
            sess["sb_access_token"] = "expired-jwt"
            sess["sb_refresh_token"] = ""
            sess["sb_user"] = {"id": "user-123", "email": "u@example.com", "profile_name": "U"}
        resp = c.get("/api/saved-schemes")
        assert resp.status_code == 401
        assert resp.get_json()["auth_required"] is True
