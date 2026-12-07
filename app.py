"""School Attendance System - application factory (Lab 1 / Lab 24).

Run in development:
    flask --app app init-db       # create tables
    flask --app app seed          # optional demo data
    flask --app app run --debug
"""
import os

import click
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from sqlalchemy.exc import IntegrityError

from config import CONFIGS
from extensions import csrf, db, login_manager
from models import STATUS_LABELS, AttendanceSetting, User
from services.permissions import can_access, menu_for

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def create_app(config_name=None):
    config_name = config_name or os.environ.get("APP_ENV", "development")
    app = Flask(__name__, template_folder="views", static_folder="assets", static_url_path="/assets")
    app.config.from_object(CONFIGS[config_name])

    for folder in ("UPLOAD_FOLDER", "BACKUP_FOLDER", "EXPORT_FOLDER"):
        os.makedirs(app.config[folder], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    register_blueprints(app)
    register_template_helpers(app)
    register_error_handlers(app)
    register_cli(app)
    return app


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def register_blueprints(app):
    from controllers.absences import bp as absences_bp
    from controllers.attendance import bp as attendance_bp
    from controllers.auth import bp as auth_bp
    from controllers.backup import bp as backup_bp
    from controllers.classes import bp as classes_bp
    from controllers.dashboard import bp as dashboard_bp
    from controllers.enrollments import bp as enrollments_bp
    from controllers.excuses import bp as excuses_bp
    from controllers.reports import bp as reports_bp
    from controllers.settings import bp as settings_bp
    from controllers.students import bp as students_bp
    from controllers.users import bp as users_bp

    for bp in (auth_bp, dashboard_bp, students_bp, classes_bp, enrollments_bp, attendance_bp,
               absences_bp, excuses_bp, reports_bp, users_bp, settings_bp, backup_bp):
        app.register_blueprint(bp)


def register_template_helpers(app):
    @app.context_processor
    def inject_globals():
        menu = menu_for(current_user) if current_user.is_authenticated else []
        return {"menu": menu, "can_access": can_access, "STATUS_LABELS": STATUS_LABELS,
                "school_name": app.config["SCHOOL_NAME"]}

    @app.template_filter("fdate")
    def fdate(value, fmt="%m/%d/%Y"):
        return value.strftime(fmt) if value else ""

    @app.template_filter("longdate")
    def longdate(value):
        return value.strftime("%B %d, %Y") if value else ""


def register_error_handlers(app):
    """Lab 25 - understandable error pages instead of stack traces."""

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("errors/error.html", code=403, title="Access denied",
                               message="Your role does not have access to this page."), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/error.html", code=404, title="Page not found",
                               message="The record or page you are looking for does not exist."), 404

    @app.errorhandler(413)
    def too_large(_e):
        flash("The uploaded file is too large. The maximum size is 5 MB.", "danger")
        return redirect(request.referrer or url_for("dashboard.index"))

    @app.errorhandler(CSRFError)
    def csrf_error(_e):
        flash("Your session expired. Please submit the form again.", "warning")
        return redirect(request.referrer or url_for("dashboard.index"))

    @app.errorhandler(IntegrityError)
    def integrity_error(_e):
        db.session.rollback()
        flash("The record could not be saved because it duplicates or conflicts with existing data.", "danger")
        return redirect(request.referrer or url_for("dashboard.index"))

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        return render_template("errors/error.html", code=500, title="Something went wrong",
                               message="An unexpected error occurred. Please try again or contact the administrator."), 500


def register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        """Create all tables and default settings."""
        from datetime import date
        from models import SchoolYear
        db.create_all()
        AttendanceSetting.ensure_defaults()
        if not SchoolYear.query.first():
            today = date.today()
            start = today.year if today.month >= 6 else today.year - 1
            db.session.add(SchoolYear(name=f"{start}-{start + 1}", start_date=date(start, 6, 1),
                                      end_date=date(start + 1, 4, 30), is_active=True))
            db.session.commit()
            click.echo(f"Active school year {start}-{start + 1} created (edit it under Settings).")
        click.echo("Database tables created.")

    @app.cli.command("seed")
    @click.option("--days", default=40, help="School days of sample attendance to generate.")
    def seed(days):
        """Load demo users, classes, students and sample attendance."""
        from database.seed import seed_demo_data
        db.create_all()
        AttendanceSetting.ensure_defaults()
        click.echo(seed_demo_data(days=days))

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--full-name", prompt=True)
    @click.password_option()
    def create_admin(username, full_name, password):
        """Create an Administrator account (used during deployment)."""
        from services import validation as v
        try:
            v.username(username)
            v.password(password)
        except v.ValidationError as exc:
            raise click.ClickException(str(exc))
        if User.query.filter_by(username=username).first():
            raise click.ClickException("Username already exists.")
        user = User(username=username, full_name=full_name, role="Administrator")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Administrator '{username}' created.")

    @app.cli.command("import-students")
    @click.argument("csv_path")
    @click.option("--class-code", default=None, help="Also enroll the students in this class.")
    def import_students_cmd(csv_path, class_code):
        """Import initial student data from CSV (Lab 33)."""
        from services.import_service import import_students
        with open(csv_path, encoding="utf-8-sig") as fh:
            result = import_students(fh, class_code=class_code)
        click.echo(f"Imported {result['created']} student(s), enrolled {result['enrolled']}.")
        for err in result["errors"]:
            click.echo(f"  - {err}")

    @app.cli.command("backup")
    @click.option("--keep", default=30, help="Number of backups to keep.")
    def backup_cmd(keep):
        """Create a database backup (schedule this daily - Lab 31)."""
        from services.backup_service import create_backup, prune_backups, verify_backup
        path = create_backup()
        verify_backup(path)
        removed = prune_backups(keep=keep)
        click.echo(f"Backup created and verified: {path}")
        if removed:
            click.echo(f"Removed {len(removed)} old backup(s).")

    @app.cli.command("restore")
    @click.argument("backup_path")
    @click.confirmation_option(prompt="This replaces ALL current data. Continue?")
    def restore_cmd(backup_path):
        """Restore the database from a backup file."""
        from services.backup_service import BackupError, create_backup, restore_backup
        safety = create_backup(label="before_restore")
        try:
            meta = restore_backup(backup_path)
        except BackupError as exc:
            raise click.ClickException(str(exc))
        click.echo(f"Restored backup from {meta['created_at']}. Safety copy: {safety}")


app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", False))
