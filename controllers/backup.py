"""Backup and recovery screen (Lab 31)."""
import os

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename

from services.backup_service import BackupError, create_backup, list_backups, restore_backup, verify_backup
from services.permissions import module_required

bp = Blueprint("backup", __name__, url_prefix="/backup")


def _path(name):
    name = secure_filename(name)
    path = os.path.join(current_app.config["BACKUP_FOLDER"], name)
    return path if os.path.isfile(path) else None


@bp.route("/")
@module_required("backup")
def index():
    return render_template("backup/index.html", backups=list_backups())


@bp.route("/create", methods=["POST"])
@module_required("backup")
def create():
    path = create_backup()
    verify_backup(path)
    flash(f"Backup created and verified: {os.path.basename(path)}", "success")
    return redirect(url_for("backup.index"))


@bp.route("/verify/<name>", methods=["POST"])
@module_required("backup")
def verify(name):
    path = _path(name)
    if not path:
        flash("Backup file not found.", "danger")
        return redirect(url_for("backup.index"))
    try:
        meta = verify_backup(path)["meta"]
    except BackupError as exc:
        flash(f"Integrity check FAILED: {exc}", "danger")
    else:
        total = sum(meta["tables"].values())
        flash(f"Integrity check passed: {name} ({total} rows, checksum OK).", "success")
    return redirect(url_for("backup.index"))


@bp.route("/download/<name>")
@module_required("backup")
def download(name):
    if not _path(name):
        flash("Backup file not found.", "danger")
        return redirect(url_for("backup.index"))
    return send_from_directory(current_app.config["BACKUP_FOLDER"], secure_filename(name), as_attachment=True)


@bp.route("/restore", methods=["POST"])
@module_required("backup")
def restore():
    if request.form.get("confirm") != "RESTORE":
        flash("Type RESTORE in the confirmation box to restore a backup.", "warning")
        return redirect(url_for("backup.index"))
    upload = request.files.get("file")
    if upload and upload.filename:
        name = "uploaded_" + secure_filename(upload.filename)
        path = os.path.join(current_app.config["BACKUP_FOLDER"], name)
        upload.save(path)
    else:
        path = _path(request.form.get("name", ""))
    if not path:
        flash("Select or upload a backup file.", "danger")
        return redirect(url_for("backup.index"))
    try:
        verify_backup(path)
        safety = create_backup(label="before_restore")
        meta = restore_backup(path)
    except BackupError as exc:
        flash(f"Restore cancelled: {exc}", "danger")
        return redirect(url_for("backup.index"))
    flash(f"Database restored from backup taken {meta['created_at']}. "
          f"A safety copy of the previous data was saved as {os.path.basename(safety)}.", "success")
    return redirect(url_for("backup.index"))
