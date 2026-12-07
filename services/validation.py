"""Reusable input validation (Lab 9 and Lab 25).

Every validator returns a cleaned value or raises ValidationError with a
message the user can understand.
"""
import re
from datetime import date, datetime


class ValidationError(ValueError):
    pass


STUDENT_NUMBER_RE = re.compile(r"^\d{4}-\d{4}$")         # e.g. 2026-0001
CONTACT_RE = re.compile(r"^09\d{9}$")                    # PH mobile, e.g. 09171234567
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,50}$")


def required(value, field):
    value = (value or "").strip()
    if not value:
        raise ValidationError(f"{field} is required.")
    return value


def optional(value):
    value = (value or "").strip()
    return value or None


def parse_date(value, field="Date", allow_future=False, min_year=1990):
    value = required(value, field)
    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            parsed = datetime.strptime(value, fmt).date()
            break
        except ValueError:
            continue
    else:
        raise ValidationError(f"{field} '{value}' is not a valid date.")
    if parsed.year < min_year:
        raise ValidationError(f"{field} is too far in the past.")
    if not allow_future and parsed > date.today():
        raise ValidationError(f"{field} cannot be in the future.")
    return parsed


def student_number(value):
    value = required(value, "Student number")
    if not STUDENT_NUMBER_RE.match(value):
        raise ValidationError("Student number must follow the format YYYY-NNNN (e.g. 2026-0001).")
    return value


def contact_number(value):
    value = optional(value)
    if value is None:
        return None
    value = value.replace(" ", "").replace("-", "")
    if not CONTACT_RE.match(value):
        raise ValidationError("Contact number must be an 11-digit mobile number starting with 09.")
    return value


def choice(value, options, field):
    value = required(value, field)
    if value not in options:
        raise ValidationError(f"Please select a valid {field.lower()}.")
    return value


def username(value):
    value = required(value, "Username")
    if not USERNAME_RE.match(value):
        raise ValidationError("Username must be 3-50 letters, numbers, dots or underscores.")
    return value


def password(value, field="Password"):
    value = value or ""
    if len(value) < 8:
        raise ValidationError(f"{field} must be at least 8 characters.")
    if not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
        raise ValidationError(f"{field} must contain both letters and numbers.")
    return value


def school_date(value, school_year=None):
    """Attendance date: valid, not in the future, not a weekend, inside the school year."""
    parsed = parse_date(value, "Attendance date")
    if parsed.weekday() >= 5:
        raise ValidationError(f"{parsed:%B %d, %Y} is a weekend. Attendance is recorded on school days only.")
    if school_year and not (school_year.start_date <= parsed <= school_year.end_date):
        raise ValidationError(
            f"{parsed:%B %d, %Y} is outside school year {school_year.name} "
            f"({school_year.start_date:%m/%d/%Y} - {school_year.end_date:%m/%d/%Y})."
        )
    return parsed
