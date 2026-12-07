"""Attendance settings and school years (administrator)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from models import AttendanceSetting, SchoolYear
from services import validation as v
from services.permissions import module_required

bp = Blueprint("settings", __name__, url_prefix="/settings")


@bp.route("/", methods=["GET", "POST"])
@module_required("settings")
def index():
    AttendanceSetting.ensure_defaults()
    if request.method == "POST":
        try:
            threshold = int(request.form.get("alert_unexcused_threshold", ""))
            rate = int(request.form.get("alert_rate_threshold", ""))
            if not 1 <= threshold <= 100 or not 1 <= rate <= 100:
                raise ValueError
        except ValueError:
            flash("Thresholds must be whole numbers from 1 to 100.", "danger")
            return redirect(url_for("settings.index"))
        values = {"alert_unexcused_threshold": str(threshold), "alert_rate_threshold": str(rate),
                  "late_counts_as_present": "1" if request.form.get("late_counts_as_present") else "0"}
        for key, value in values.items():
            AttendanceSetting.query.filter_by(key=key).first().value = value
        db.session.commit()
        flash("Settings saved.", "success")
        return redirect(url_for("settings.index"))
    settings = {s.key: s for s in AttendanceSetting.query.all()}
    years = SchoolYear.query.order_by(SchoolYear.start_date.desc()).all()
    return render_template("settings/index.html", settings=settings, years=years)


@bp.route("/school-years", methods=["POST"])
@module_required("settings")
def add_school_year():
    try:
        start = v.parse_date(request.form.get("start_date"), "Start date", allow_future=True)
        end = v.parse_date(request.form.get("end_date"), "End date", allow_future=True)
        if end <= start:
            raise v.ValidationError("End date must be after the start date.")
        name = f"{start.year}-{end.year}"
        if SchoolYear.query.filter_by(name=name).first():
            raise v.ValidationError(f"School year {name} already exists.")
    except v.ValidationError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("settings.index"))
    sy = SchoolYear(name=name, start_date=start, end_date=end, is_active=SchoolYear.query.count() == 0)
    db.session.add(sy)
    db.session.commit()
    flash(f"School year {name} added.", "success")
    return redirect(url_for("settings.index"))


@bp.route("/school-years/<int:sy_id>/activate", methods=["POST"])
@module_required("settings")
def activate_school_year(sy_id):
    target = db.get_or_404(SchoolYear, sy_id)
    for sy in SchoolYear.query.all():
        sy.is_active = sy.school_year_id == target.school_year_id
    db.session.commit()
    flash(f"School year {target.name} is now active.", "success")
    return redirect(url_for("settings.index"))
