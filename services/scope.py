"""Adviser data scope.

An Adviser works only with the class(es) they advise (ClassSection.adviser_id).
Every other role is unrestricted here, because what they may open is already
decided by services/permissions.py.

class_ids() returns None  -> no restriction
                 a list   -> only these class ids (may be empty)
"""
from flask_login import current_user

from extensions import db
from models import Enrollment


def is_adviser():
    return getattr(current_user, "is_authenticated", False) and current_user.role == "Adviser"


def class_ids():
    if not is_adviser():
        return None
    return [c.class_id for c in current_user.advised_classes]


def class_allowed(class_id):
    ids = class_ids()
    return ids is None or class_id in ids


def restrict_classes(query, column):
    ids = class_ids()
    return query if ids is None else query.filter(column.in_(ids))


def restrict_students(query, student_id_column):
    """Limit a query to students enrolled in the adviser's classes."""
    ids = class_ids()
    if ids is None:
        return query
    sub = db.session.query(Enrollment.student_id).filter(Enrollment.class_id.in_(ids))
    return query.filter(student_id_column.in_(sub))


def student_allowed(student):
    ids = class_ids()
    if ids is None:
        return True
    return Enrollment.query.filter(Enrollment.student_id == student.student_id,
                                   Enrollment.class_id.in_(ids)).first() is not None
