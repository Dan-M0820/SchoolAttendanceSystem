"""Class management (Lab 5)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from models import Attendance, ClassSection, SchoolYear, User
from services import validation as v
from services.permissions import module_required
from services.permissions import module_required, roles_required, ADMIN #bago 1pr
from flask_login import current_user                                    #bago 2pr

bp = Blueprint("classes", __name__, url_prefix="/classes")

GRADE_LEVELS = [f"Grade {n}" for n in range(1, 13)]


def _advisers():
    return (User.query.filter(User.role.in_(["Teacher", "Adviser"]), User.is_active_user.is_(True))
            .order_by(User.full_name).all())


def _form_to_class(form, cls=None):
    code = v.required(form.get("class_code"), "Class code").upper()
    existing = ClassSection.query.filter_by(class_code=code).first()
    if existing and (cls is None or existing.class_id != cls.class_id):
        raise v.ValidationError(f"Class code {code} already exists.")
    grade = v.choice(form.get("grade_level"), GRADE_LEVELS, "Grade level")
    section = v.required(form.get("section"), "Section")
    sy_id = form.get("school_year_id", type=int)
    sy = db.session.get(SchoolYear, sy_id) if sy_id else None
    if not sy:
        raise v.ValidationError("Please select a school year.")
    duplicate = ClassSection.query.filter_by(grade_level=grade, section=section, school_year_id=sy.school_year_id).first()
    if duplicate and (cls is None or duplicate.class_id != cls.class_id):
        raise v.ValidationError(f"{grade} - {section} already exists for school year {sy.name}.")
    adviser_id = form.get("adviser_id", type=int)
    if adviser_id and not db.session.get(User, adviser_id):
        raise v.ValidationError("Selected adviser was not found.")

    cls = cls or ClassSection()
    cls.class_code = code
    cls.class_name = v.optional(form.get("class_name")) or f"{grade} - {section}"
    cls.grade_level = grade
    cls.section = section
    cls.school_year_id = sy.school_year_id
    cls.adviser_id = adviser_id or None
    return cls


def _render_form(cls, form, status=200):
    return render_template("classes/form.html", cls=cls, form=form, grade_levels=GRADE_LEVELS,
                           advisers=_advisers(), school_years=SchoolYear.query.order_by(SchoolYear.start_date.desc()).all()), status


@bp.route("/")
@module_required("classes")
def index():
    sy_id = request.args.get("school_year_id", type=int)
    active = SchoolYear.active()
    if sy_id is None and active:
        sy_id = active.school_year_id
    query = ClassSection.query
    if sy_id:
        query = query.filter_by(school_year_id=sy_id)
    classes = query.order_by(ClassSection.grade_level, ClassSection.section).all()
    return render_template("classes/index.html", classes=classes, sy_id=sy_id,
                           school_years=SchoolYear.query.order_by(SchoolYear.start_date.desc()).all())


@bp.route("/new", methods=["GET", "POST"])
@roles_required(ADMIN, "Registrar")         #bago 1pr
def create():
    if request.method == "POST":
        try:
            cls = _form_to_class(request.form)
        except v.ValidationError as exc:
            flash(str(exc), "danger")
            return _render_form(None, request.form, 400)
        db.session.add(cls)
        db.session.commit()
        flash(f"Class {cls.label} created.", "success")
        return redirect(url_for("classes.view", class_id=cls.class_id))
    active = SchoolYear.active()
    return _render_form(None, {"school_year_id": active.school_year_id if active else None})


@bp.route("/<int:class_id>/edit", methods=["GET", "POST"])
@roles_required(ADMIN, "Registrar")     #bago 1pr
def edit(class_id):
    cls = db.get_or_404(ClassSection, class_id)
    if request.method == "POST":
        try:
            _form_to_class(request.form, cls)
        except v.ValidationError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
            return _render_form(cls, request.form, 400)
        db.session.commit()
        flash("Class updated.", "success")
        return redirect(url_for("classes.view", class_id=cls.class_id))
    form = {"class_code": cls.class_code, "class_name": cls.class_name, "grade_level": cls.grade_level,
            "section": cls.section, "adviser_id": cls.adviser_id, "school_year_id": cls.school_year_id}
    return _render_form(cls, form)


@bp.route("/<int:class_id>")
@module_required("classes")
def view(class_id):
    cls = db.get_or_404(ClassSection, class_id) #bago 2pr v
    if current_user.role in ["Teacher", "Adviser"] and cls.adviser_id != current_user.user_id:
        flash("You are not authorized to view the roster for a class you do not advise.", "danger")
        return redirect(url_for("classes.index"))  #bago 2pr <
    return render_template("classes/view.html", cls=cls)


@bp.route("/<int:class_id>/delete", methods=["POST"])
@roles_required(ADMIN, "Registrar")             #bago 1pr
def delete(class_id):
    cls = db.get_or_404(ClassSection, class_id)
    if Attendance.query.filter_by(class_id=class_id).first():
        flash("This class already has attendance records and cannot be deleted.", "danger")
        return redirect(url_for("classes.view", class_id=class_id))
    db.session.delete(cls)
    db.session.commit()
    flash("Class deleted.", "success")
    return redirect(url_for("classes.index"))
