"""Flask implementation of the Bunker Margin Monitor.

Uses Blueprints to organise concerns:
- ``views``   — full-page dashboard render + HTMX partials
- ``api``     — JSON figure / KPI endpoints used by the client
- ``exports`` — CSV download + parity endpoint for the test harness
- ``auth``    — Flask-Login stub guarding ``/settings/``
- ``stream``  — Server-Sent Events headlines feed
"""
from __future__ import annotations

from flask import Flask
from flask_login import LoginManager

from bunker_shared.style import register_template

from .auth import DEMO_USER, User, auth_bp
from .api import api_bp
from .exports import exports_bp
from .stream import stream_bp
from .views import views_bp


def create_app() -> Flask:
    """Application factory — wires up blueprints, login manager, plotly template."""
    register_template()

    app = Flask(__name__, static_folder="../static", static_url_path="/static")
    app.config["SECRET_KEY"] = "bunker-flask-demo-secret"

    # ── Flask-Login ──────────────────────────────────────────────────────────
    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def _load_user(user_id: str) -> User | None:
        if user_id == DEMO_USER.id:
            return DEMO_USER
        return None

    # ── Blueprints ───────────────────────────────────────────────────────────
    app.register_blueprint(views_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(exports_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(stream_bp)

    return app
