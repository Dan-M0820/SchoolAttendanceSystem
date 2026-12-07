"""Database models (Lab 2).

Tables: school_years, users, students, classes, enrollments, attendance,
absence_records, excuses, attendance_settings.
"""
from .school_year import SchoolYear
from .user import User, ROLES
from .student import Student
from .class_section import ClassSection
from .enrollment import Enrollment
from .attendance import Attendance, STATUS_LABELS, STATUS_CODES
from .absence import AbsenceRecord
from .excuse import Excuse, EXCUSE_STATUSES
from .setting import AttendanceSetting

__all__ = [
    "SchoolYear", "User", "ROLES", "Student", "ClassSection", "Enrollment",
    "Attendance", "STATUS_LABELS", "STATUS_CODES", "AbsenceRecord", "Excuse",
    "EXCUSE_STATUSES", "AttendanceSetting",
]
