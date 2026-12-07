"""Attendance dashboard and alerts (Labs 20-21)."""
from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user

from services import scope
from services.permissions import module_required
from services.stats_service import dashboard_data

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@module_required("dashboard")
def index():
    return render_template("dashboard.html", d=dashboard_data(class_ids=scope.class_ids()))
