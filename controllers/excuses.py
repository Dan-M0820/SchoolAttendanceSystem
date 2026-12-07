"""Excuse submission and approval (Labs 13-15)."""
import os
import uuid

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request,
                   send_from_directory, url_for)
from flask_login import current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import AbsenceRecord, Excuse, Student
from models.excuse import EXCUSE_REASONS
from services import attendance_service as svc
from services import scope
from services.permissions import can_access, module_required
from services.validation import ValidationError

bp = Blueprint("excuses", __name__, url_prefix="/excuses")


def _save_attachment(upload):
    if not upload or not upload.filename:
        return None
    ext = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
    if ext not in current_app.config["ALLOWED_ATTACHMENTS"]:
        raise ValidationError("Attachment must be a PDF, PNG or JPG file.")
    name = f"{uuid.uuid4().hex[:12]}_{secure_filename(upload.filename)}"
    upload.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
    return name


@bp.route("/")
@module_required("excuses")
def index():
    status = request.args.get("status") or "Pending"
    query = scope.restrict_classes(Excuse.query.join(Student).join(AbsenceRecord, Excuse.absence_id == AbsenceRecord.absence_id),
                                   AbsenceRecord.class_id)
    if status in ("Pending", "Approved", "Rejected"):
        query = query.filter(Excuse.status == status)
    excuses = query.order_by(Excuse.submitted_at.desc()).all()
    counts = {s: scope.restrict_classes(Excuse.query.join(AbsenceRecord, Excuse.absence_id == AbsenceRecord.absence_id)
                                        .filter(Excuse.status == s), AbsenceRecord.class_id).count()
              for s in ("Pending", "Approved", "Rejected")}
    return render_template("excuses/index.html", excuses=excuses, status=status, counts=counts)


@bp.route("/new", methods=["GET", "POST"])
@module_required("excuses")
def create():
    absence_id = request.values.get("absence_id", type=int)
    absence = db.session.get(AbsenceRecord, absence_id) if absence_id else None
    if absence and not scope.class_allowed(absence.class_id):
        flash("You can only submit excuses for a class you advise.", "danger")
        return redirect(url_for("excuses.index"))

    if request.method == "POST":
        attachment = None
        try:
            if absence is None:
                raise ValidationError("Please select the absence this excuse is for.")
            attachment = _save_attachment(request.files.get("attachment"))
            excuse = svc.submit_excuse(absence, request.form.get("reason"), request.form.get("remarks"),
                                       attachment, current_user)
        except ValidationError as exc:
            db.session.rollback()
            if attachment:
                os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], attachment))
            flash(str(exc), "danger")
            return render_template("excuses/form.html", absence=absence, reasons=EXCUSE_REASONS,
                                   open_absences=_open_absences(), form=request.form), 400
        flash(f"Excuse request for {excuse.student.display_name} submitted and is now Pending.", "success")
        return redirect(url_for("excuses.view", excuse_id=excuse.excuse_id))
    return render_template("excuses/form.html", absence=absence, reasons=EXCUSE_REASONS,
                           open_absences=_open_absences(), form={})


def _open_absences():
    """Unexcused absences without a pending/approved excuse."""
    rows = (scope.restrict_classes(AbsenceRecord.query.filter_by(status="Unexcused"), AbsenceRecord.class_id)
            .order_by(AbsenceRecord.absence_date.desc()).limit(300).all())
    return [a for a in rows if not a.has_open_excuse]


@bp.route("/<int:excuse_id>")
@module_required("excuses")
def view(excuse_id):
    excuse = db.get_or_404(Excuse, excuse_id)
    if not scope.class_allowed(excuse.absence.class_id):
        flash("You can only view excuses of a class you advise.", "danger")
        return redirect(url_for("excuses.index"))
    return render_template("excuses/view.html", excuse=excuse, can_review=can_access("excuse_review"))


@bp.route("/<int:excuse_id>/review", methods=["POST"])
@module_required("excuse_review")
def review(excuse_id):
    excuse = db.get_or_404(Excuse, excuse_id)
    if not scope.class_allowed(excuse.absence.class_id):
        flash("You can only review excuses of a class you advise.", "danger")
        return redirect(url_for("excuses.index"))
    try:
        svc.review_excuse(excuse, request.form.get("decision"), request.form.get("review_remarks"), current_user)
    except ValidationError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
        return redirect(url_for("excuses.view", excuse_id=excuse_id))
    if excuse.status == "Approved":
        flash(f"Excuse approved. {excuse.student.display_name}'s absence on "
              f"{excuse.absence.absence_date:%m/%d/%Y} is now Excused.", "success")
    else:
        flash("Excuse rejected. The absence remains Unexcused.", "info")
    return redirect(url_for("excuses.index"))


@bp.route("/attachment/<path:filename>")
@module_required("excuses")
def attachment(filename):
    found = Excuse.query.filter_by(attachment=filename).first()
    if not found or not scope.class_allowed(found.absence.class_id):
        abort(404)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
