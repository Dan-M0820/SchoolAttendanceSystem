"""Assign students to classes (Lab 6)."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from models import ClassSection, Enrollment, Student
from services.permissions import module_required

bp = Blueprint("enrollments", __name__, url_prefix="/classes/<int:class_id>/enroll")


@bp.route("/", methods=["GET", "POST"])
@module_required("enrollments")
def enroll(class_id):
    cls = db.get_or_404(ClassSection, class_id)
    if request.method == "POST":
        ids = request.form.getlist("student_ids", type=int)
        if not ids:
            flash("Select at least one student to enroll.", "warning")
            return redirect(url_for("enrollments.enroll", class_id=class_id))
        added, skipped = 0, []
        for sid in ids:
            student = db.session.get(Student, sid)
            if not student or not student.is_active:
                skipped.append(f"{student.display_name if student else sid} (inactive or not found)")
                continue
            # One active class per school year
            other = (Enrollment.query.join(ClassSection)
                     .filter(Enrollment.student_id == sid, Enrollment.status == "Enrolled",
                             ClassSection.school_year_id == cls.school_year_id,
                             Enrollment.class_id != cls.class_id).first())
            if other:
                skipped.append(f"{student.display_name} (already in {other.class_section.label})")
                continue
            existing = Enrollment.query.filter_by(student_id=sid, class_id=class_id).first()
            if existing:
                if existing.status == "Enrolled":
                    skipped.append(f"{student.display_name} (already enrolled)")
                    continue
                existing.status, existing.date_enrolled = "Enrolled", date.today()
            else:
                db.session.add(Enrollment(student_id=sid, class_id=class_id))
            added += 1
        db.session.commit()
        if added:
            flash(f"{added} student(s) enrolled in {cls.label}.", "success")
        for s in skipped:
            flash(f"Not enrolled: {s}", "warning")
        return redirect(url_for("classes.view", class_id=class_id))

    q = (request.args.get("q") or "").strip()
    enrolled_ids = {e.student_id for e in cls.enrollments if e.status == "Enrolled"}
    query = Student.query.filter_by(status="Active")
    if q:
        like = f"%{q}%"
        query = query.filter((Student.student_number.ilike(like)) | (Student.last_name.ilike(like))
                             | (Student.first_name.ilike(like)))
    candidates = [s for s in query.order_by(Student.last_name, Student.first_name).all()
                  if s.student_id not in enrolled_ids]
    return render_template("enrollments/enroll.html", cls=cls, candidates=candidates, q=q)


@bp.route("/<int:student_id>/remove", methods=["POST"])
@module_required("enrollments")
def remove(class_id, student_id):
    enrollment = Enrollment.query.filter_by(class_id=class_id, student_id=student_id).first_or_404()
    enrollment.status = request.form.get("status") if request.form.get("status") in ("Dropped", "Transferred") else "Dropped"
    db.session.commit()
    flash(f"{enrollment.student.display_name} marked as {enrollment.status}.", "info")
    return redirect(url_for("classes.view", class_id=class_id))
