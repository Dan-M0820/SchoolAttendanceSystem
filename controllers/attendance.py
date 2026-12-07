"""Daily attendance recording (Labs 7-9)."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from models import Attendance, ClassSection, SchoolYear
from models.attendance import PERIODS
from services import attendance_service as svc
from services import scope
from services.permissions import module_required
from services.validation import ValidationError

bp = Blueprint("attendance", __name__, url_prefix="/attendance")


def _classes():
    sy = SchoolYear.active()
    q = scope.restrict_classes(ClassSection.query, ClassSection.class_id)
    if sy:
        q = q.filter_by(school_year_id=sy.school_year_id)
    return q.order_by(ClassSection.grade_level, ClassSection.section).all()


@bp.route("/", methods=["GET", "POST"])
@module_required("attendance")
def index():
    src = request.form if request.method == "POST" else request.args
    class_id = src.get("class_id", type=int)
    date_str = src.get("date") or date.today().isoformat()
    subject = (src.get("subject") or "").strip()
    period = src.get("period") or "Whole Day"
    cls = db.session.get(ClassSection, class_id) if class_id else None
    if cls and not scope.class_allowed(cls.class_id):
        flash("You can only record attendance for a class you advise.", "danger")
        return redirect(url_for("attendance.index"))

    if request.method == "POST":
        if not cls:
            flash("Please select a class.", "danger")
            return redirect(url_for("attendance.index"))
        student_ids = request.form.getlist("student_ids", type=int)
        statuses = {sid: request.form.get(f"status_{sid}") for sid in student_ids}
        remarks = {sid: (request.form.get(f"remarks_{sid}") or "").strip() for sid in student_ids}
        try:
            created = svc.record_class_attendance(cls, date_str, statuses, user=current_user,
                                                  subject=subject, period=period, remarks=remarks)
        except ValidationError as exc:
            db.session.rollback()
            for line in str(exc).splitlines():
                flash(line, "danger")
        else:
            absents = sum(1 for r in created if r.status == "A")
            msg = f"Attendance saved for {len(created)} student(s) in {cls.label}."
            if absents:
                msg += f" {absents} absence record(s) created automatically."
            flash(msg, "success")
        return redirect(url_for("attendance.index", class_id=class_id, date=date_str,
                                subject=subject, period=period))

    roster, existing, date_error, sel_date = [], {}, None, None
    if cls:
        try:
            from services.validation import school_date
            sel_date = school_date(date_str, cls.school_year)
        except ValidationError as exc:
            date_error = str(exc)
        roster = cls.roster
        if sel_date:
            existing = {a.student_id: a for a in Attendance.query.filter_by(
                class_id=cls.class_id, attendance_date=sel_date)}
    pending = [s for s in roster if s.student_id not in existing]
    return render_template("attendance/index.html", classes=_classes(), cls=cls, date_str=date_str,
                           sel_date=sel_date, date_error=date_error, subject=subject, period=period,
                           periods=PERIODS, roster=roster, existing=existing, pending=pending,
                           status_options=svc.status_options())


@bp.route("/<int:attendance_id>/edit", methods=["GET", "POST"])
@module_required("attendance")
def edit(attendance_id):
    record = db.get_or_404(Attendance, attendance_id)
    if not scope.class_allowed(record.class_id):
        flash("You can only edit attendance for a class you advise.", "danger")
        return redirect(url_for("attendance.index"))
    if request.method == "POST":
        try:
            svc.update_attendance(record, request.form.get("status"), request.form.get("remarks"), current_user)
        except ValidationError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
            return render_template("attendance/edit.html", record=record, status_options=svc.status_options()), 400
        flash(f"Attendance for {record.student.display_name} on {record.attendance_date:%m/%d/%Y} "
              f"updated to {record.status_label}.", "success")
        return redirect(url_for("attendance.index", class_id=record.class_id, date=record.attendance_date.isoformat()))
    return render_template("attendance/edit.html", record=record, status_options=svc.status_options())
