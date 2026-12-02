"""Unit tests for the SchemeSetu rule-based eligibility matching engine."""

from app.scheme_engine import (
    STATUS_INSUFFICIENT_INFO,
    STATUS_LIKELY_ELIGIBLE,
    STATUS_NOT_ELIGIBLE,
    STATUS_POTENTIAL_MATCH,
    evaluate_scheme,
    match_schemes,
)
from app.services.scheme_service import build_default_scheme_service


def _schemes_by_id():
    service = build_default_scheme_service()
    return {s["id"]: s for s in service.list_schemes()}


def test_farmer_likely_eligible_and_non_farmer_excluded():
    schemes = _schemes_by_id()
    farmer_profile = {
        "beneficiary_category": "Farmer",
        "age": 44,
        "state": "Karnataka",
        "annual_income": 120000,
        "owns_land": True,
        "land_acres": 2.5,
        "grows_notified_crop": True,
        "is_income_tax_payer": False,
        "is_govt_employee": False,
    }

    pm_kisan_res = evaluate_scheme(schemes["pm-kisan"], farmer_profile)
    assert pm_kisan_res["status"] == STATUS_LIKELY_ELIGIBLE
    assert pm_kisan_res["match_score"] == 100
    assert len(pm_kisan_res["failed_conditions"]) == 0
    assert len(pm_kisan_res["unknown_conditions"]) == 0

    raitha_siri_res = evaluate_scheme(schemes["ka-raitha-siri"], farmer_profile)
    assert raitha_siri_res["status"] == STATUS_LIKELY_ELIGIBLE

    # A farmer from another state should NOT be eligible for Karnataka Raitha Siri
    outside_farmer = dict(farmer_profile, state="Other Indian State")
    outside_res = evaluate_scheme(schemes["ka-raitha-siri"], outside_farmer)
    assert outside_res["status"] == STATUS_NOT_ELIGIBLE


def test_student_scenarios():
    schemes = _schemes_by_id()
    student_profile = {
        "beneficiary_category": "Student",
        "age": 19,
        "state": "Karnataka",
        "annual_income": 180000,
        "education_level": "Undergraduate",
        "social_category": "OBC / Cat-1 / 2A / 2B / 3A / 3B",
        "above_80_percentile": True,
        "has_govt_hostel_seat": False,
    }

    ssp_res = evaluate_scheme(schemes["ka-ssp-postmatric"], student_profile)
    assert ssp_res["status"] == STATUS_LIKELY_ELIGIBLE
    assert ssp_res["match_score"] == 100

    vidyasiri_res = evaluate_scheme(schemes["ka-vidyasiri"], student_profile)
    assert vidyasiri_res["status"] == STATUS_LIKELY_ELIGIBLE

    csss_res = evaluate_scheme(schemes["pm-usp-csss"], student_profile)
    assert csss_res["status"] == STATUS_LIKELY_ELIGIBLE

    # Student with a government hostel seat is Not Eligible for Vidyasiri
    hostel_student = dict(student_profile, has_govt_hostel_seat=True)
    hostel_res = evaluate_scheme(schemes["ka-vidyasiri"], hostel_student)
    assert hostel_res["status"] == STATUS_NOT_ELIGIBLE

    # Farmer schemes should be Not Eligible for a Student
    pmk_student = evaluate_scheme(schemes["pm-kisan"], student_profile)
    assert pmk_student["status"] == STATUS_NOT_ELIGIBLE


def test_senior_citizen_scenarios():
    schemes = _schemes_by_id()
    senior_profile = {
        "beneficiary_category": "Senior Citizen",
        "age": 72,
        "gender": "Female",
        "state": "Karnataka",
        "annual_income": 18000,
        "is_bpl": True,
        "receives_govt_pension": False,
        "uses_cghs_echs": False,
    }

    sandhya_res = evaluate_scheme(schemes["ka-sandhya-suraksha"], senior_profile)
    assert sandhya_res["status"] == STATUS_LIKELY_ELIGIBLE
    assert sandhya_res["match_score"] == 100

    ignoaps_res = evaluate_scheme(schemes["ignoaps"], senior_profile)
    assert ignoaps_res["status"] == STATUS_LIKELY_ELIGIBLE

    vay_vandana_res = evaluate_scheme(schemes["ab-pmjay-vay-vandana"], senior_profile)
    assert vay_vandana_res["status"] == STATUS_LIKELY_ELIGIBLE

    # Age 62 fails Sandhya Suraksha (65+) and Vay Vandana (70+) but satisfies IGNOAPS (60+)
    younger_senior = dict(senior_profile, age=62)
    assert evaluate_scheme(schemes["ka-sandhya-suraksha"], younger_senior)["status"] == STATUS_NOT_ELIGIBLE
    assert evaluate_scheme(schemes["ab-pmjay-vay-vandana"], younger_senior)["status"] == STATUS_NOT_ELIGIBLE
    assert evaluate_scheme(schemes["ignoaps"], younger_senior)["status"] == STATUS_LIKELY_ELIGIBLE


def test_incomplete_profile_never_treated_as_match():
    schemes = _schemes_by_id()
    incomplete_farmer = {
        "beneficiary_category": "Farmer",
        "state": "Karnataka",
        "age": None,
        "owns_land": None,
        "annual_income": None,
    }

    pmk = evaluate_scheme(schemes["pm-kisan"], incomplete_farmer)
    assert pmk["status"] == STATUS_INSUFFICIENT_INFO
    assert pmk["match_score"] < 50
    assert len(pmk["unknown_conditions"]) >= 3

    # Core conditions satisfied, only confirmation condition missing -> Potential Match
    farmer_needs_confirmation = {
        "beneficiary_category": "Farmer",
        "state": "Karnataka",
        "age": 40,
        "owns_land": True,
        "is_income_tax_payer": None,
        "is_govt_employee": None,
    }
    pmk_potential = evaluate_scheme(schemes["pm-kisan"], farmer_needs_confirmation)
    assert pmk_potential["status"] == STATUS_POTENTIAL_MATCH
    assert len(pmk_potential["unknown_conditions"]) == 2


def test_match_schemes_filtering_and_ranking():
    service = build_default_scheme_service()
    all_schemes = service.list_schemes()
    profile = {
        "beneficiary_category": "Farmer",
        "age": 50,
        "state": "Karnataka",
        "owns_land": True,
        "grows_notified_crop": True,
        "is_income_tax_payer": False,
        "is_govt_employee": False,
    }
    output = match_schemes(
        all_schemes,
        profile,
        category_filter="Farmer",
        government_filter="Karnataka",
    )
    assert output["total_evaluated"] == 2
    assert all(r["scheme"]["government_level"] == "Karnataka" for r in output["results"])
    assert output["results"][0]["status"] == STATUS_LIKELY_ELIGIBLE
