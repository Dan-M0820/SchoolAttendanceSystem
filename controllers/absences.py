"""Absence management and summary (Labs 10-12)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_

from extensions import db
from models import AbsenceRecord, ClassSection, Student
from services import scope
from services import validation as v
from services.permissions import module_required
from services.stats_service import student_summary

bp = Blueprint("absences", __name__, url_prefix="/absences")


@bp.route("/")
@module_required("absences")
def index():
    args = request.args
    query = AbsenceRecord.query.join(Student).join(ClassSection, AbsenceRecord.class_id == ClassSection.class_id)
    query = scope.restrict_classes(query, AbsenceRecord.class_id)
    try:
        if args.get("date_from"):
            query = query.filter(AbsenceRecord.absence_date >= v.parse_date(args["date_from"], "From date"))
        if args.get("date_to"):
            query = query.filter(AbsenceRecord.absence_date <= v.parse_date(args["date_to"], "To date"))
    except v.ValidationError as exc:
        flash(str(exc), "danger")
    if args.get("class_id", type=int):
        query = query.filter(AbsenceRecord.class_id == args.get("class_id", type=int))
    if args.get("status") in ("Excused", "Unexcused"):
        query = query.filter(AbsenceRecord.status == args["status"])
    q = (args.get("q") or "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Student.student_number.ilike(like), Student.first_name.ilike(like),
                                 Student.last_name.ilike(like)))
    page = query.order_by(AbsenceRecord.absence_date.desc(), Student.last_name).paginate(
        page=args.get("page", 1, type=int), per_page=25, error_out=False)
    classes = scope.restrict_classes(ClassSection.query, ClassSection.class_id).order_by(ClassSection.grade_level, ClassSection.section).all()
    return render_template("absences/index.html", page=page, classes=classes, args=args)


@bp.route("/<int:absence_id>")
@module_required("absences")
def view(absence_id):
    absence = db.get_or_404(AbsenceRecord, absence_id)
    if not scope.class_allowed(absence.class_id):
        flash("You can only view absences of a class you advise.", "danger")
        return redirect(url_for("absences.index"))
    return render_template("absences/view.html", absence=absence)


@bp.route("/summary")
@module_required("absences")
def summary():
    q = (request.args.get("q") or "").strip()
    student = None
    matches = []
    sid = request.args.get("student_id", type=int)
    if sid:
        student = db.session.get(Student, sid)
        if student and not scope.student_allowed(student):
            flash("You can only view students of a class you advise.", "danger")
            student = None
    elif q:
        like = f"%{q}%"
        matches = (scope.restrict_students(Student.query, Student.student_id)
                   .filter(or_(Student.student_number.ilike(like), Student.first_name.ilike(like),
                               Student.last_name.ilike(like)))
                   .order_by(Student.last_name).limit(20).all())
        if len(matches) == 1:
            student = matches[0]
    ids = scope.class_ids()
    data = student_summary(student, {"class_ids": ids} if ids is not None else None) if student else None
    return render_template("absences/summary.html", student=student, summary=data, matches=matches, q=q)
