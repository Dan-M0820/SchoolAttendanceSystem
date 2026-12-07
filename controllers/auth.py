"""Login / logout (Lab 22)."""
from datetime import datetime
from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models import User

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or not password:
            flash("Please enter both username and password.", "danger")
            return render_template("auth/login.html", username=username), 400
        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            flash("Invalid username or password.", "danger")
            return render_template("auth/login.html", username=username), 401
        if not user.is_active:
            flash("This account is deactivated. Please contact the administrator.", "danger")
            return render_template("auth/login.html", username=username), 403
        login_user(user, remember=bool(request.form.get("remember")))
        user.last_login = datetime.now()
        db.session.commit()
        flash(f"Welcome, {user.full_name}!", "success")
        nxt = request.args.get("next")
        if nxt and urlparse(nxt).netloc == "" and nxt.startswith("/"):
            return redirect(nxt)
        return redirect(url_for("dashboard.index"))
    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    from services import validation as v
    if request.method == "POST":
        current = request.form.get("current_password") or ""
        new = request.form.get("new_password") or ""
        confirm = request.form.get("confirm_password") or ""
        try:
            if not current_user.check_password(current):
                raise v.ValidationError("Current password is incorrect.")
            v.password(new, "New password")
            if new != confirm:
                raise v.ValidationError("New password and confirmation do not match.")
        except v.ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("auth/change_password.html"), 400
        current_user.set_password(new)
        db.session.commit()
        flash("Password changed.", "success")
        return redirect(url_for("dashboard.index"))
    return render_template("auth/change_password.html")
