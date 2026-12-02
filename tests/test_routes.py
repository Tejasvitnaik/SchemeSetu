"""Integration tests for SchemeSetu Flask routes and JSON APIs."""

import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health_and_schemes_api(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    health_data = health.get_json()
    assert health_data["status"] == "ok"
    assert health_data["data_backend"] == "json"
    assert health_data["total_schemes"] >= 10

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


def test_html_pages_render(client):
    pages = [
        "/",
        "/profile",
        "/results",
        "/schemes/pm-kisan",
        "/saved",
        "/checklist",
        "/about",
    ]
    for path in pages:
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}, got {resp.status_code}"

    not_found = client.get("/schemes/unknown-id")
    assert not_found.status_code == 404
