"""Flask application factory for SchemeSetu."""

from __future__ import annotations

import os
from flask import Flask, jsonify, render_template, request

from app.routes import bp as main_bp
from app.services.scheme_service import SchemeService, build_default_scheme_service


def create_app(scheme_service: SchemeService | None = None) -> Flask:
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

    app.extensions["scheme_service"] = scheme_service or build_default_scheme_service()
    app.register_blueprint(main_bp)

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
