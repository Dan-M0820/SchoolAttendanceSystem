"""User management (Labs 22-23)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from models import ROLES, User
from services import validation as v
from services.permissions import MODULE_ROLES, module_required

bp = Blueprint("users", __name__, url_prefix="/users")


def _admin_count():
    return User.query.filter_by(role="Administrator", is_active_user=True).count()


@bp.route("/")
@module_required("users")
def index():
    users = User.query.order_by(User.role, User.full_name).all()
    modules = sorted(MODULE_ROLES)
    return render_template("users/index.html", users=users, roles=ROLES, modules=modules, module_roles=MODULE_ROLES)


@bp.route("/new", methods=["GET", "POST"])
@module_required("users")
def create():
    if request.method == "POST":
        try:
            username = v.username(request.form.get("username"))
            if User.query.filter_by(username=username).first():
                raise v.ValidationError(f"Username '{username}' is already taken.")
            full_name = v.required(request.form.get("full_name"), "Full name")
            role = v.choice(request.form.get("role"), ROLES, "Role")
            password = v.password(request.form.get("password"))
            if password != request.form.get("confirm_password"):
                raise v.ValidationError("Password and confirmation do not match.")
        except v.ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("users/form.html", user=None, roles=ROLES, form=request.form), 400
        user = User(username=username, full_name=full_name, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f"User {username} ({role}) created.", "success")
        return redirect(url_for("users.index"))
    return render_template("users/form.html", user=None, roles=ROLES, form={})


@bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@module_required("users")
def edit(user_id):
    user = db.get_or_404(User, user_id)
    if request.method == "POST":
        try:
            full_name = v.required(request.form.get("full_name"), "Full name")
            role = v.choice(request.form.get("role"), ROLES, "Role")
            active = request.form.get("is_active") == "1"
            removing_admin = user.role == "Administrator" and user.is_active_user and (role != "Administrator" or not active)
            if removing_admin and _admin_count() <= 1:
                raise v.ValidationError("The system must keep at least one active Administrator.")
            if user.user_id == current_user.user_id and not active:
                raise v.ValidationError("You cannot deactivate your own account.")
            new_password = request.form.get("password")
            if new_password:
                v.password(new_password)
                if new_password != request.form.get("confirm_password"):
                    raise v.ValidationError("Password and confirmation do not match.")
        except v.ValidationError as exc:
            flash(str(exc), "danger")
            return render_template("users/form.html", user=user, roles=ROLES, form=request.form), 400
        user.full_name, user.role, user.is_active_user = full_name, role, active
        if new_password:
            user.set_password(new_password)
        db.session.commit()
        flash("User updated.", "success")
        return redirect(url_for("users.index"))
    form = {"username": user.username, "full_name": user.full_name, "role": user.role,
            "is_active": "1" if user.is_active_user else "0"}
    return render_template("users/form.html", user=user, roles=ROLES, form=form)
