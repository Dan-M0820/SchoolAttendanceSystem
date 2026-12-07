"""Role-based access control (Lab 23).

One table decides which roles may use which module. The navigation menu and
every protected route read from it, so they never disagree.
"""
from functools import wraps

from flask import abort
from flask_login import current_user, login_required

ADMIN = "Administrator"

MODULE_ROLES = {
    "dashboard":   {ADMIN, "Teacher", "Adviser", "Registrar", "Principal"},
    "students":    {ADMIN, "Teacher", "Registrar"},
    "classes":     {ADMIN, "Teacher", "Registrar"},
    "enrollments": {ADMIN, "Teacher", "Registrar"},
    "attendance":  {ADMIN, "Teacher", "Adviser"},
    "absences":    {ADMIN, "Teacher", "Adviser"},
    "excuses":     {ADMIN, "Teacher", "Adviser"},
    "excuse_review": {ADMIN, "Teacher", "Adviser"},
    "reports":     {ADMIN, "Teacher", "Adviser", "Principal"},
    "users":       {ADMIN},
    "settings":    {ADMIN},
    "backup":      {ADMIN},
}

# Order of the main menu (Lab 1 expected output)
MENU = [
    ("dashboard", "Dashboard", "dashboard.index"),
    ("students", "Students", "students.index"),
    ("classes", "Classes", "classes.index"),
    ("attendance", "Attendance", "attendance.index"),
    ("absences", "Absences", "absences.index"),
    ("excuses", "Excuses", "excuses.index"),
    ("reports", "Reports", "reports.index"),
    ("users", "Users", "users.index"),
]


def can_access(module, user=None):
    user = user or current_user
    if not getattr(user, "is_authenticated", False):
        return False
    return user.role in MODULE_ROLES.get(module, set())


def module_required(module):
    """Decorator: user must be logged in AND have a role allowed for `module`."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not can_access(module):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def menu_for(user):
    return [(label, endpoint) for module, label, endpoint in MENU if can_access(module, user)]
#bago to 1pr
def roles_required(*allowed_roles):
    """Decorator: user must be logged in AND have one of the specific allowed roles."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in allowed_roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator