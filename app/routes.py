"""Flask routes, Supabase Auth endpoints, and API endpoints for SchemeSetu."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import wraps
import threading
import time
from typing import Any
from urllib.parse import quote

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.scheme_engine import evaluate_scheme, match_schemes
from app.services.supabase_client import create_anon_client, refresh_auth_session
from app.utils.validators import (
    profile_completeness_summary,
    validate_profile_payload,
)

bp = Blueprint("main", __name__)


def _service():
    return current_app.extensions["scheme_service"]


def _user_data():
    return current_app.extensions["user_data_service"]


def _supabase_enabled() -> bool:
    return bool(current_app.extensions.get("supabase_enabled"))


def _store_session(access_token: str, refresh_token: str, user_dict: dict[str, Any]) -> None:
    session["sb_access_token"] = access_token
    session["sb_refresh_token"] = refresh_token
    session["sb_user"] = user_dict


def _current_auth() -> tuple[str | None, dict[str, Any] | None]:
    return session.get("sb_access_token"), session.get("sb_user")


_REFRESH_LOCK = threading.Lock()
_RECENT_REFRESHES: dict[str, tuple[float, dict[str, Any]]] = {}
_REFRESH_CACHE_TTL_SECONDS = 30.0


def _refresh_session_deduped(refresh_token: str) -> dict[str, Any] | None:
    """Refresh a Supabase session once across concurrent requests using the same token."""
    if not refresh_token:
        return None
    now = time.monotonic()
    with _REFRESH_LOCK:
        stale_keys = [
            key
            for key, (expires_at, _) in _RECENT_REFRESHES.items()
            if expires_at <= now
        ]
        for key in stale_keys:
            _RECENT_REFRESHES.pop(key, None)

        cached = _RECENT_REFRESHES.get(refresh_token)
        if cached:
            return cached[1]

        refreshed = refresh_auth_session(refresh_token)
        if refreshed:
            _RECENT_REFRESHES[refresh_token] = (
                now + _REFRESH_CACHE_TTL_SECONDS,
                refreshed,
            )
        return refreshed


def _run_with_token_refresh(fn):
    """Execute a Supabase operation, refreshing the JWT once if expired."""
    token, user = _current_auth()
    if not token or not user:
        raise PermissionError("Authentication required.")
    try:
        return fn(token, user["id"])
    except Exception as exc:
        msg = str(exc).lower()
        if "jwt" in msg or "expired" in msg or "401" in msg or "invalid token" in msg:
            refreshed = _refresh_session_deduped(session.get("sb_refresh_token", ""))
            if refreshed:
                _store_session(
                    refreshed["access_token"],
                    refreshed["refresh_token"],
                    refreshed["user"],
                )
                return fn(refreshed["access_token"], refreshed["user"]["id"])
            session.clear()
            raise PermissionError("Session expired. Please sign in again.") from exc
        raise


def login_required_page(view_fn):
    """Redirect unauthenticated browser visitors to /login when Supabase Auth is active."""

    @wraps(view_fn)
    def wrapped(*args, **kwargs):
        if _supabase_enabled():
            token, user = _current_auth()
            if not token or not user:
                next_url = quote(request.full_path.rstrip("?"))
                return redirect(f"/login?next={next_url}")
        return view_fn(*args, **kwargs)

    return wrapped


def login_required_api(view_fn):
    """Require an authenticated Supabase session for user-owned API endpoints."""

    @wraps(view_fn)
    def wrapped(*args, **kwargs):
        if not _supabase_enabled():
            return jsonify({"error": "Supabase authentication is not enabled."}), 503
        token, user = _current_auth()
        if not token or not user:
            return jsonify({"error": "Please sign in to access your saved data.", "auth_required": True}), 401
        try:
            return view_fn(*args, **kwargs)
        except PermissionError as exc:
            return jsonify({"error": str(exc), "auth_required": True}), 401

    return wrapped


# ===================================================================
# AUTHENTICATION PAGES & APIS
# ===================================================================

@bp.route("/login")
def login_page():
    if _supabase_enabled() and session.get("sb_user"):
        return redirect(url_for("main.dashboard"))
    summary = _service().get_catalog_summary()
    return render_template(
        "auth.html",
        initial_mode="login",
        catalog_summary=summary,
        active_nav="login",
    )


@bp.route("/register")
def register_page():
    if _supabase_enabled() and session.get("sb_user"):
        return redirect(url_for("main.dashboard"))
    summary = _service().get_catalog_summary()
    return render_template(
        "auth.html",
        initial_mode="register",
        catalog_summary=summary,
        active_nav="register",
    )


@bp.route("/logout")
def logout_page():
    session.clear()
    return redirect(url_for("main.login_page"))


@bp.route("/api/auth/register", methods=["POST"])
def api_auth_register():
    if not _supabase_enabled():
        return jsonify({"error": "Supabase is not configured."}), 503

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON body."}), 400

    email = str(payload.get("email") or "").strip().lower()
    password = str(payload.get("password") or "")
    profile_raw = payload.get("profile")

    field_errors: dict[str, str] = {}
    if not email or "@" not in email or "." not in email.split("@")[-1]:
        field_errors["email"] = "Please enter a valid email address."
    if len(password) < 6:
        field_errors["password"] = "Password must be at least 6 characters."

    normalized_profile, profile_errors = validate_profile_payload(
        profile_raw if isinstance(profile_raw, dict) else {}, allow_partial=False
    )
    field_errors.update(profile_errors)

    if field_errors:
        return jsonify({"error": "Validation failed", "errors": field_errors}), 400

    if not normalized_profile.get("profile_name"):
        normalized_profile["profile_name"] = email.split("@")[0]
    if not normalized_profile.get("relation"):
        normalized_profile["relation"] = "Self"

    try:
        client = create_anon_client()
        auth_resp = client.auth.sign_up(
            {
                "email": email,
                "password": password,
                "options": {
                    "data": {
                        "profile_name": normalized_profile["profile_name"],
                        "initial_profile": normalized_profile,
                    }
                },
            }
        )
    except Exception as exc:
        return jsonify({"error": f"Registration failed: {exc}"}), 400

    if not auth_resp or not auth_resp.user:
        return jsonify({"error": "Could not register user account."}), 400

    user_dict = {
        "id": auth_resp.user.id,
        "email": auth_resp.user.email,
        "profile_name": normalized_profile["profile_name"],
    }

    if auth_resp.session and auth_resp.session.access_token:
        _store_session(
            auth_resp.session.access_token,
            auth_resp.session.refresh_token,
            user_dict,
        )
        created_profile = _user_data().create_family_profile(
            auth_resp.session.access_token, auth_resp.user.id, normalized_profile
        )
        return (
            jsonify(
                {
                    "authenticated": True,
                    "email_confirmation_required": False,
                    "user": user_dict,
                    "profile": created_profile,
                    "redirect": "/",
                }
            ),
            201,
        )

    return (
        jsonify(
            {
                "authenticated": False,
                "email_confirmation_required": True,
                "user": user_dict,
                "message": (
                    "Account created! Please check your email inbox to confirm your email address, "
                    "then sign in. Your citizen details will automatically sync to your profile."
                ),
            }
        ),
        201,
    )


@bp.route("/api/auth/login", methods=["POST"])
def api_auth_login():
    if not _supabase_enabled():
        return jsonify({"error": "Supabase is not configured."}), 503

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON body."}), 400

    email = str(payload.get("email") or "").strip().lower()
    password = str(payload.get("password") or "")
    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    try:
        client = create_anon_client()
        auth_resp = client.auth.sign_in_with_password(
            {"email": email, "password": password}
        )
    except Exception as exc:
        msg = str(exc)
        if "email not confirmed" in msg.lower():
            return (
                jsonify(
                    {
                        "error": (
                            "Email not confirmed yet. Check your inbox or disable "
                            "'Confirm email' in Supabase Auth Providers for instant demo login."
                        )
                    }
                ),
                401,
            )
        return jsonify({"error": f"Invalid login credentials ({msg})."}), 401

    if not auth_resp or not auth_resp.session or not auth_resp.user:
        return jsonify({"error": "Invalid email or password."}), 401

    meta = auth_resp.user.user_metadata or {}
    user_dict = {
        "id": auth_resp.user.id,
        "email": auth_resp.user.email,
        "profile_name": meta.get("profile_name") or email.split("@")[0],
    }
    _store_session(
        auth_resp.session.access_token,
        auth_resp.session.refresh_token,
        user_dict,
    )

    profiles = _user_data().ensure_initial_profile_from_metadata(
        auth_resp.session.access_token, auth_resp.user.id, meta
    )

    next_url = str(payload.get("next") or "/")
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = "/"

    return jsonify(
        {
            "authenticated": True,
            "user": user_dict,
            "profiles_count": len(profiles),
            "redirect": next_url,
        }
    )


@bp.route("/api/auth/logout", methods=["POST"])
def api_auth_logout():
    session.clear()
    return jsonify({"authenticated": False, "redirect": "/login"})


@bp.route("/api/auth/me", methods=["GET"])
def api_auth_me():
    _, user = _current_auth()
    return jsonify(
        {
            "supabase_enabled": _supabase_enabled(),
            "authenticated": bool(user),
            "user": user,
        }
    )


# ===================================================================
# PRIMARY APPLICATION PAGES
# ===================================================================

@bp.route("/")
@login_required_page
def dashboard():
    service = _service()
    summary = service.get_catalog_summary()
    all_schemes = service.list_schemes()
    featured_ids = [
        "pm-kisan",
        "ka-ssp-postmatric",
        "ka-sandhya-suraksha",
        "ab-pmjay-vay-vandana",
    ]
    featured = [s for s in all_schemes if s["id"] in featured_ids]
    return render_template(
        "dashboard.html",
        catalog_summary=summary,
        featured_schemes=featured,
        active_nav="dashboard",
    )


@bp.route("/profile")
@login_required_page
def profile_page():
    return render_template("profile.html", active_nav="profile")


@bp.route("/results")
@login_required_page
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
        return (
            render_template(
                "404.html",
                message="The requested government scheme was not found in our catalog.",
                active_nav="results",
            ),
            404,
        )
    return render_template(
        "scheme_details.html",
        scheme=scheme,
        active_nav="results",
    )


@bp.route("/saved")
@login_required_page
def saved_page():
    return render_template("saved.html", active_nav="saved")


@bp.route("/checklist")
@login_required_page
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


# ===================================================================
# USER DATA APIS (SUPABASE POSTGRES + RLS)
# ===================================================================

@bp.route("/api/user-state", methods=["GET"])
@login_required_api
def api_get_user_state():
    def _load(tok: str, uid: str) -> dict[str, Any]:
        ud = _user_data()
        return {
            "profiles": ud.list_family_profiles(tok, uid),
            "scheme_ids": ud.list_saved_schemes(tok, uid),
            "checklists": ud.get_checklist_map(tok, uid),
        }

    return jsonify(_run_with_token_refresh(_load))


@bp.route("/api/family-profiles", methods=["GET"])
@login_required_api
def api_list_family_profiles():
    profiles = _run_with_token_refresh(
        lambda tok, uid: _user_data().list_family_profiles(tok, uid)
    )
    return jsonify({"profiles": profiles})


@bp.route("/api/family-profiles", methods=["POST"])
@login_required_api
def api_create_family_profile():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON body."}), 400
    profile_raw = payload.get("profile", payload)
    normalized, errors = validate_profile_payload(profile_raw, allow_partial=True)
    if errors:
        return jsonify({"error": "Validation failed", "errors": errors}), 400
    created = _run_with_token_refresh(
        lambda tok, uid: _user_data().create_family_profile(tok, uid, normalized)
    )
    return jsonify({"profile": created}), 201


@bp.route("/api/family-profiles/<profile_id>", methods=["PUT"])
@login_required_api
def api_update_family_profile(profile_id: str):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON body."}), 400
    profile_raw = payload.get("profile", payload)
    normalized, errors = validate_profile_payload(profile_raw, allow_partial=True)
    if errors:
        return jsonify({"error": "Validation failed", "errors": errors}), 400
    updated = _run_with_token_refresh(
        lambda tok, uid: _user_data().update_family_profile(
            tok, uid, profile_id, normalized
        )
    )
    if not updated:
        return jsonify({"error": "Profile not found."}), 404
    return jsonify({"profile": updated})


@bp.route("/api/family-profiles/<profile_id>", methods=["DELETE"])
@login_required_api
def api_delete_family_profile(profile_id: str):
    deleted = _run_with_token_refresh(
        lambda tok, uid: _user_data().delete_family_profile(tok, uid, profile_id)
    )
    if not deleted:
        return jsonify({"error": "Profile not found."}), 404
    return jsonify({"deleted": True, "id": profile_id})


@bp.route("/api/saved-schemes", methods=["GET"])
@login_required_api
def api_list_saved_schemes():
    scheme_ids = _run_with_token_refresh(
        lambda tok, uid: _user_data().list_saved_schemes(tok, uid)
    )
    return jsonify({"scheme_ids": scheme_ids})


@bp.route("/api/saved-schemes/toggle", methods=["POST"])
@login_required_api
def api_toggle_saved_scheme():
    payload = request.get_json(silent=True)
    scheme_id = (payload or {}).get("scheme_id") if isinstance(payload, dict) else None
    if not scheme_id or not _service().get_scheme(str(scheme_id)):
        return jsonify({"error": "Valid scheme_id is required."}), 400
    saved, scheme_ids = _run_with_token_refresh(
        lambda tok, uid: _user_data().toggle_saved_scheme(tok, uid, str(scheme_id))
    )
    return jsonify({"saved": saved, "scheme_ids": scheme_ids})


@bp.route("/api/checklists", methods=["GET"])
@login_required_api
def api_get_checklists():
    checklists = _run_with_token_refresh(
        lambda tok, uid: _user_data().get_checklist_map(tok, uid)
    )
    return jsonify({"checklists": checklists})


@bp.route("/api/checklists", methods=["POST"])
@login_required_api
def api_upsert_checklist():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON body."}), 400
    family_profile_id = str(payload.get("family_profile_id") or "").strip()
    scheme_id = str(payload.get("scheme_id") or "").strip()
    doc_key = str(payload.get("doc_key") or "").strip()
    is_available = bool(payload.get("is_available", False))
    if not family_profile_id or not scheme_id or not doc_key:
        return (
            jsonify({"error": "family_profile_id, scheme_id, and doc_key are required."}),
            400,
        )
    item = _run_with_token_refresh(
        lambda tok, uid: _user_data().upsert_checklist_item(
            tok, uid, family_profile_id, scheme_id, doc_key, is_available
        )
    )
    return jsonify({"item": item})


# ===================================================================
# CORE SCHEME & MATCHING ENGINE APIS
# ===================================================================

@bp.route("/api/health", methods=["GET"])
def api_health():
    summary = _service().get_catalog_summary()
    return jsonify(
        {
            "status": "ok",
            "service": "SchemeSetu",
            "data_backend": summary["backend"],
            "auth_enabled": _supabase_enabled(),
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

    allow_partial = (
        bool(payload.get("allow_partial", True)) if isinstance(payload, dict) else True
    )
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
