"""Flask application factory for SchemeSetu."""

from __future__ import annotations

import os
from flask import Flask, jsonify, render_template, request, session

from app.routes import bp as main_bp
from app.services.scheme_service import SchemeService, build_default_scheme_service
from app.services.supabase_client import is_supabase_configured
from app.services.user_data_service import SupabaseUserDataService


def create_app(
    scheme_service: SchemeService | None = None,
    user_data_service: Any = None,
    supabase_enabled: bool | None = None,
) -> Flask:
    """Create and configure the SchemeSetu Flask application."""
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, "templates"),
        static_folder=os.path.join(base_dir, "static"),
    )
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "schemesetu-dev-secret-change-in-production"
    )
    app.config["JSON_AS_ASCII"] = False
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    use_supabase = (
        is_supabase_configured() if supabase_enabled is None else supabase_enabled
    )
    app.extensions["supabase_enabled"] = use_supabase
    app.extensions["scheme_service"] = scheme_service or build_default_scheme_service(
        force_json=not use_supabase
    )
    app.extensions["user_data_service"] = user_data_service or SupabaseUserDataService()
    app.register_blueprint(main_bp)

    @app.context_processor
    def inject_auth_context():
        return {
            "current_user": session.get("sb_user"),
            "supabase_enabled": bool(app.extensions.get("supabase_enabled")),
        }

    @app.errorhandler(404)
    def handle_404(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint not found"}), 404
        return render_template("404.html", message="Page not found.", active_nav=""), 404

    @app.errorhandler(500)
    def handle_500(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error"}), 500
        return render_template(
            "404.html",
            message="An unexpected server error occurred. Please try again.",
            active_nav="",
        ), 500

    return app
