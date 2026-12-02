"""Flask routes and API endpoints for SchemeSetu."""

from __future__ import annotations

from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify, render_template, request

from app.scheme_engine import evaluate_scheme, match_schemes
from app.utils.validators import (
    profile_completeness_summary,
    validate_profile_payload,
)

bp = Blueprint("main", __name__)


def _service():
    return current_app.extensions["scheme_service"]


@bp.route("/")
def dashboard():
    service = _service()
    summary = service.get_catalog_summary()
    all_schemes = service.list_schemes()
    # Select representative verified schemes across Farmer, Student, Senior Citizen, General
    featured_ids = ["pm-kisan", "ka-ssp-postmatric", "ka-sandhya-suraksha", "ab-pmjay-vay-vandana"]
    featured = [s for s in all_schemes if s["id"] in featured_ids]
    return render_template(
        "dashboard.html",
        catalog_summary=summary,
        featured_schemes=featured,
        active_nav="dashboard",
    )


@bp.route("/profile")
def profile_page():
    return render_template("profile.html", active_nav="profile")


@bp.route("/results")
def results_page():
    service = _service()
    summary = service.get_catalog_summary()
    return render_template(
        "results.html",
        catalog_summary=summary,
        active_nav="results",
    )


@bp.route("/schemes/<scheme_id>")
def scheme_details_page(scheme_id: str):
    service = _service()
    scheme = service.get_scheme(scheme_id)
    if not scheme:
        return render_template(
            "404.html",
            message="The requested government scheme was not found in our catalog.",
            active_nav="results",
        ), 404
    return render_template(
        "scheme_details.html",
        scheme=scheme,
        active_nav="results",
    )


@bp.route("/saved")
def saved_page():
    return render_template("saved.html", active_nav="saved")


@bp.route("/checklist")
def checklist_page():
    return render_template("checklist.html", active_nav="checklist")


@bp.route("/about")
def about_page():
    summary = _service().get_catalog_summary()
    return render_template(
        "about.html",
        catalog_summary=summary,
        active_nav="about",
    )


@bp.route("/api/health", methods=["GET"])
def api_health():
    summary = _service().get_catalog_summary()
    return jsonify(
        {
            "status": "ok",
            "service": "SchemeSetu",
            "data_backend": "json",
            "total_schemes": summary["total_schemes"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


@bp.route("/api/schemes", methods=["GET"])
def api_list_schemes():
    category = request.args.get("category")
    government_level = request.args.get("government_level")
    query = request.args.get("q")
    service = _service()
    schemes = service.list_schemes(
        category=category,
        government_level=government_level,
        query=query,
    )
    return jsonify(
        {
            "schemes": schemes,
            "count": len(schemes),
            "metadata": service.repository.get_metadata(),
        }
    )


@bp.route("/api/schemes/<scheme_id>", methods=["GET"])
def api_get_scheme(scheme_id: str):
    scheme = _service().get_scheme(scheme_id)
    if not scheme:
        return jsonify({"error": "Scheme not found", "scheme_id": scheme_id}), 404
    return jsonify({"scheme": scheme})


@bp.route("/api/profile", methods=["POST"])
def api_validate_profile():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid or missing JSON request body."}), 400

    allow_partial = bool(payload.get("allow_partial", True)) if isinstance(payload, dict) else True
    profile_data = payload.get("profile", payload) if isinstance(payload, dict) else payload

    normalized, errors = validate_profile_payload(
        profile_data, allow_partial=allow_partial
    )
    if errors:
        return jsonify({"valid": False, "errors": errors}), 400

    return jsonify(
        {
            "valid": True,
            "profile": normalized,
            "completeness": profile_completeness_summary(normalized),
        }
    )


@bp.route("/api/match", methods=["POST"])
def api_match_schemes():
    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return jsonify({"error": "Invalid or missing JSON request body."}), 400

    profile_raw = payload.get("profile", payload)
    filters = payload.get("filters", {}) if isinstance(payload.get("filters"), dict) else {}
    scheme_id = payload.get("scheme_id")

    normalized, errors = validate_profile_payload(profile_raw, allow_partial=True)
    if errors:
        return jsonify({"error": "Validation failed", "errors": errors}), 400

    service = _service()
    if scheme_id:
        scheme = service.get_scheme(scheme_id)
        if not scheme:
            return jsonify({"error": "Scheme not found", "scheme_id": scheme_id}), 404
        evaluation = evaluate_scheme(scheme, normalized)
        return jsonify(
            {
                "profile": normalized,
                "completeness": profile_completeness_summary(normalized),
                "evaluation": evaluation,
            }
        )

    all_schemes = service.list_schemes()
    match_output = match_schemes(
        all_schemes,
        normalized,
        category_filter=filters.get("category"),
        government_filter=filters.get("government_level"),
        status_filter=filters.get("status"),
    )

    return jsonify(
        {
            "profile": normalized,
            "completeness": profile_completeness_summary(normalized),
            **match_output,
        }
    )
