"""Attendance reports and filtering (Labs 16-19).

Every report can be printed (browser print / Save as PDF) or downloaded as CSV
by adding ?format=csv.
"""
import csv
import io
from datetime import date

from flask import Blueprint, Response, flash, render_template, request
from sqlalchemy import or_

from extensions import db
from models import Attendance, ClassSection, SchoolYear, Student, STATUS_LABELS
from services import scope
from services import validation as v
from services.permissions import module_required
from services.stats_service import class_report, daily_report, filtered_query, student_summary, summarize_counts, counts_for

bp = Blueprint("reports", __name__, url_prefix="/reports")


def _csv_response(filename, header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    writer.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


def _classes():
    return (scope.restrict_classes(ClassSection.query, ClassSection.class_id)
            .order_by(ClassSection.grade_level, ClassSection.section).all())


def _read_filters(args):
    """Parse the Lab 19 filters from the query string."""
    f, errors = {}, []
    for key, label in (("date_from", "From date"), ("date_to", "To date")):
        if args.get(key):
            try:
                f[key] = v.parse_date(args[key], label, allow_future=True)
            except v.ValidationError as exc:
                errors.append(str(exc))
    if f.get("date_from") and f.get("date_to") and f["date_from"] > f["date_to"]:
        errors.append("From date must be on or before To date.")
    for key in ("school_year_id", "class_id", "student_id"):
        if args.get(key, type=int):
            f[key] = args.get(key, type=int)
    for key in ("grade_level", "section"):
        if args.get(key):
            f[key] = args[key]
    if args.get("status") in STATUS_LABELS:
        f["status"] = args["status"]
    ids = scope.class_ids()
    if ids is not None:  # Adviser: reports cover only the advised class(es)
        f["class_ids"] = ids
    return f, errors


@bp.route("/")
@module_required("reports")
def index():
    return render_template("reports/index.html")


# ---------------------------------------------------------------- Lab 16
@bp.route("/daily")
@module_required("reports")
def daily():
    cls = db.session.get(ClassSection, request.args.get("class_id", type=int) or 0)
    if cls and not scope.class_allowed(cls.class_id):
        flash("You can only view reports of a class you advise.", "danger")
        cls = None
    report_date, rows, totals = None, [], None
    if request.args.get("date"):
        try:
            report_date = v.parse_date(request.args["date"], "Report date")
        except v.ValidationError as exc:
            flash(str(exc), "danger")
    report_date = report_date or date.today()
    if cls:
        rows, totals = daily_report(cls, report_date)
        if request.args.get("format") == "csv":
            data = [[r["student"].student_number, r["student"].display_name,
                     *["X" if r["record"] and r["record"].status == c else "" for c in "PLAE"],
                     r["record"].remarks if r["record"] and r["record"].remarks else
                     ("" if r["record"] else "Not recorded")] for r in rows]
            return _csv_response(f"daily_attendance_{cls.class_code}_{report_date}.csv",
                                 ["Student No.", "Student", "Present", "Late", "Absent", "Excused", "Remarks"], data)
    return render_template("reports/daily.html", classes=_classes(), cls=cls, report_date=report_date,
                           rows=rows, totals=totals)


# ---------------------------------------------------------------- Lab 17
@bp.route("/student")
@module_required("reports")
def student():
    filters, errors = _read_filters(request.args)
    for e in errors:
        flash(e, "danger")
    q = (request.args.get("q") or "").strip()
    stu = db.session.get(Student, filters.get("student_id") or 0)
    if stu and not scope.student_allowed(stu):
        flash("You can only view reports of students in a class you advise.", "danger")
        stu = None
    matches = []
    if not stu and q:
        like = f"%{q}%"
        matches = (scope.restrict_students(Student.query, Student.student_id)
                   .filter(or_(Student.student_number.ilike(like), Student.first_name.ilike(like),
                               Student.last_name.ilike(like))).order_by(Student.last_name).limit(20).all())
        if len(matches) == 1:
            stu = matches[0]
            filters["student_id"] = stu.student_id
    summary, records = None, []
    if stu:
        summary = student_summary(stu, filters)
        f = dict(filters, student_id=stu.student_id)
        records = filtered_query(f).order_by(Attendance.attendance_date).all()
        if request.args.get("format") == "csv":
            data = [[a.attendance_date.isoformat(), a.class_section.label, a.status_label,
                     a.absence.status if a.absence else "", a.remarks or ""] for a in records]
            data.append([])
            data.append(["Total school days", summary["total_days"]])
            for key in ("present", "late", "absent", "excused", "unexcused"):
                data.append([key.title(), summary[key]])
            data.append(["Attendance rate (%)", summary["rate"]])
            return _csv_response(f"student_attendance_{stu.student_number}.csv",
                                 ["Date", "Class", "Status", "Absence", "Remarks"], data)
    return render_template("reports/student.html", stu=stu, summary=summary, records=records,
                           matches=matches, q=q, args=request.args)


# ---------------------------------------------------------------- Lab 18
@bp.route("/class")
@module_required("reports")
def class_():
    filters, errors = _read_filters(request.args)
    for e in errors:
        flash(e, "danger")
    cls = db.session.get(ClassSection, filters.get("class_id") or 0)
    if cls and not scope.class_allowed(cls.class_id):
        flash("You can only view reports of a class you advise.", "danger")
        cls = None
    rows, totals = [], None
    if cls:
        rows = class_report(cls, filters)
        f = dict(filters)
        f.pop("status", None)
        totals = summarize_counts(counts_for(f))
        if request.args.get("format") == "csv":
            data = [[r["student"].student_number, r["student"].display_name, r["present"], r["late"], r["absent"],
                     r["excused"], r["unexcused"], r["total_days"], r["rate"]] for r in rows]
            return _csv_response(f"class_attendance_{cls.class_code}.csv",
                                 ["Student No.", "Student", "Present", "Late", "Absent", "Excused", "Unexcused",
                                  "School Days", "Rate (%)"], data)
    from models import AttendanceSetting
    return render_template("reports/class.html", classes=_classes(), cls=cls, rows=rows, totals=totals,
                           args=request.args, threshold=AttendanceSetting.get("alert_unexcused_threshold", int))


# ---------------------------------------------------------------- Lab 19
@bp.route("/custom")
@module_required("reports")
def custom():
    filters, errors = _read_filters(request.args)
    for e in errors:
        flash(e, "danger")
    ran = bool(request.args.get("run")) and not errors
    records, totals = [], None
    if ran:
        query = filtered_query(filters).order_by(Attendance.attendance_date.desc(), Student.last_name)
        totals = summarize_counts(counts_for(filters))
        if request.args.get("format") == "csv":
            data = [[a.attendance_date.isoformat(), a.student.student_number, a.student.display_name,
                     a.class_section.grade_level, a.class_section.section, a.status_label,
                     a.absence.status if a.absence else "", a.remarks or ""] for a in query.all()]
            return _csv_response("custom_attendance_report.csv",
                                 ["Date", "Student No.", "Student", "Grade", "Section", "Status", "Absence", "Remarks"], data)
        records = query.limit(500).all()
    my_classes = scope.restrict_classes(db.session.query(ClassSection.grade_level, ClassSection.section, ClassSection.class_id), ClassSection.class_id)
    grades = sorted({g for g, _, _ in my_classes})
    sections = sorted({s for _, s, _ in my_classes})
    students = scope.restrict_students(Student.query, Student.student_id).order_by(Student.last_name, Student.first_name).all()
    return render_template("reports/custom.html", args=request.args, ran=ran, records=records, totals=totals,
                           school_years=SchoolYear.query.order_by(SchoolYear.start_date.desc()).all(),
                           grades=grades, sections=sections, students=students)
