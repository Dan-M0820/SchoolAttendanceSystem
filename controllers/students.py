"""Student management, search and profile (Labs 3-4)."""
import io

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_

from extensions import db
from models import AbsenceRecord, Attendance, Student
from services import validation as v
from services.permissions import module_required, roles_required, ADMIN
from services.stats_service import student_summary

bp = Blueprint("students", __name__, url_prefix="/students")

GENDERS = ["Male", "Female"]


def _form_to_student(form, student=None):
    """Validate the registration form and copy it onto a Student (new or existing)."""
    number = v.student_number(form.get("student_number"))
    existing = Student.query.filter_by(student_number=number).first()
    if existing and (student is None or existing.student_id != student.student_id):
        raise v.ValidationError(f"Student number {number} is already registered to {existing.display_name}.")
    student = student or Student()
    student.student_number = number
    student.first_name = v.required(form.get("first_name"), "First name")
    student.middle_name = v.optional(form.get("middle_name"))
    student.last_name = v.required(form.get("last_name"), "Last name")
    student.gender = v.choice(form.get("gender"), GENDERS, "Gender")
    student.birth_date = v.parse_date(form.get("birth_date"), "Birth date")
    student.contact_number = v.contact_number(form.get("contact_number"))
    if student.status is None:
        student.status = "Active"
    return student


@bp.route("/")
@module_required("students")
def index():
    q = (request.args.get("q") or "").strip()
    status = request.args.get("status") or ""
    query = Student.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Student.student_number.ilike(like), Student.first_name.ilike(like),
                                 Student.last_name.ilike(like),
                                 (Student.first_name + " " + Student.last_name).ilike(like)))
    if status in ("Active", "Inactive"):
        query = query.filter_by(status=status)
    page = query.order_by(Student.last_name, Student.first_name).paginate(
        page=request.args.get("page", 1, type=int), per_page=20, error_out=False)
    return render_template("students/index.html", page=page, q=q, status=status)


@bp.route("/new", methods=["GET", "POST"])
@module_required("students")
def create():
    if request.method == "POST":
        if request.form.get("action") == "clear":
            return redirect(url_for("students.create"))
        try:
            student = _form_to_student(request.form)
        except v.ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("students/form.html", student=None, form=request.form, genders=GENDERS), 400
        db.session.add(student)
        db.session.commit()
        flash(f"Student {student.display_name} ({student.student_number}) registered.", "success")
        return redirect(url_for("students.profile", student_id=student.student_id))
    return render_template("students/form.html", student=None, form={}, genders=GENDERS)


@bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@roles_required(ADMIN, "Registrar")
def edit(student_id):
    student = db.get_or_404(Student, student_id)
    if request.method == "POST":
        try:
            _form_to_student(request.form, student)
        except v.ValidationError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
            return render_template("students/form.html", student=student, form=request.form, genders=GENDERS), 400
        db.session.commit()
        flash("Student record updated.", "success")
        return redirect(url_for("students.profile", student_id=student.student_id))
    form = {
        "student_number": student.student_number, "first_name": student.first_name,
        "middle_name": student.middle_name or "", "last_name": student.last_name, "gender": student.gender,
        "birth_date": student.birth_date.isoformat(), "contact_number": student.contact_number or "",
    }
    return render_template("students/form.html", student=student, form=form, genders=GENDERS)


@bp.route("/<int:student_id>")
@module_required("students")
def profile(student_id):
    student = db.get_or_404(Student, student_id)
    summary = student_summary(student)
    history = (Attendance.query.filter_by(student_id=student.student_id)
               .order_by(Attendance.attendance_date.desc()).limit(60).all())
    absences = (AbsenceRecord.query.filter_by(student_id=student.student_id)
                .order_by(AbsenceRecord.absence_date.desc()).all())
    return render_template("students/profile.html", student=student, summary=summary,
                           history=history, absences=absences)


@bp.route("/<int:student_id>/toggle-status", methods=["POST"])
@roles_required(ADMIN, "Registrar")
def toggle_status(student_id):
    student = db.get_or_404(Student, student_id)
    student.status = "Inactive" if student.is_active else "Active"
    db.session.commit()
    flash(f"{student.display_name} is now {student.status}.", "info")
    return redirect(request.referrer or url_for("students.index"))


@bp.route("/<int:student_id>/delete", methods=["POST"])
@roles_required(ADMIN, "Registrar")
def delete(student_id):
    student = db.get_or_404(Student, student_id)
    if student.attendance:
        flash("This student already has attendance records, so the record was deactivated instead of deleted "
              "to preserve attendance history.", "warning")
        student.status = "Inactive"
    else:
        db.session.delete(student)
        flash(f"Student {student.display_name} deleted.", "success")
    db.session.commit()
    return redirect(url_for("students.index"))


@bp.route("/import", methods=["GET", "POST"])
@module_required("students")
def import_csv():
    from models import ClassSection
    from services.import_service import import_students
    classes = ClassSection.query.order_by(ClassSection.grade_level, ClassSection.section).all()
    if request.method == "POST":
        upload = request.files.get("file")
        if not upload or not upload.filename.lower().endswith(".csv"):
            flash("Please choose a .csv file.", "danger")
            return render_template("students/import.html", classes=classes), 400
        text = io.StringIO(upload.stream.read().decode("utf-8-sig"))
        result = import_students(text, class_code=request.form.get("class_code") or None)
        flash(f"Imported {result['created']} student(s); enrolled {result['enrolled']}.",
              "success" if result["created"] else "warning")
        for err in result["errors"][:15]:
            flash(err, "danger")
        return redirect(url_for("students.index"))
    return render_template("students/import.html", classes=classes)

