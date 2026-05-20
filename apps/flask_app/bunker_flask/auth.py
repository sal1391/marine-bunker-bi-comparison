"""Flask-Login stub — showcase Blueprint #2.

Trivial in-memory credentials (admin/admin). This exists to demonstrate the
``@login_required`` decorator guarding ``/settings/``; it is not real auth.
"""
from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import (
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)

auth_bp = Blueprint("auth", __name__)


class User(UserMixin):
    def __init__(self, user_id: str, username: str):
        self.id = user_id
        self.username = username


# In-memory "database": a single demo user.
DEMO_USER = User(user_id="1", username="admin")
DEMO_PASSWORD = "admin"  # noqa: S105 — demo only


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.settings"))
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == DEMO_USER.username and password == DEMO_PASSWORD:
            login_user(DEMO_USER)
            next_url = request.args.get("next") or url_for("auth.settings")
            return redirect(next_url)
        error = "Invalid credentials. Try admin / admin."
    return render_template("login.html", error=error)


@auth_bp.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("views.dashboard"))


@auth_bp.route("/settings/")
@login_required
def settings():
    return render_template("settings.html", user=current_user)
