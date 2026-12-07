"""Attendance recording, automatic absences and excuse workflow (Labs 7-15)."""
from datetime import datetime

from extensions import db
from models import AbsenceRecord, Attendance, Enrollment, Excuse, Student, STATUS_CODES, STATUS_LABELS
from models.attendance import PERIODS
from models.excuse import EXCUSE_REASONS
from services.validation import ValidationError, school_date


# ---------------------------------------------------------------- Lab 9
def validate_entry(student, class_section, attendance_date, status):
    """Return a list of error messages for one student's attendance entry."""
    errors = []
    name = student.display_name if student else "Unknown student"
    if student is None:
        return ["Student not found."]
    if not status:
        errors.append(f"No attendance status selected for {name}.")
    elif status not in STATUS_CODES:
        errors.append(f"Invalid attendance status '{status}' for {name}.")
    if not student.is_active:
        errors.append(f"{name} is inactive. Attendance cannot be recorded for inactive students.")
    enrolled = Enrollment.query.filter_by(student_id=student.student_id, class_id=class_section.class_id,
                                          status="Enrolled").first()
    if not enrolled:
        errors.append(f"{name} is not enrolled in {class_section.label}.")
    duplicate = Attendance.query.filter_by(student_id=student.student_id, class_id=class_section.class_id,
                                           attendance_date=attendance_date).first()
    if duplicate:
        errors.append(f"Attendance for {name} on {attendance_date:%B %d, %Y} has already been recorded.")
    return errors


# ---------------------------------------------------------------- Lab 10 / 15
def sync_absence(record):
    """Keep absence_records in step with an attendance row.

    * Absent  -> Unexcused absence record (created automatically)
    * Excused -> Excused absence record
    * Absent + an Approved excuse -> status becomes Excused (Lab 15 business rule)
    * Present / Late -> no absence record
    """
    if record.status in ("A", "E"):
        absence = record.absence
        if absence is None and (record.student_id is None or record.class_id is None):
            db.session.flush()  # record was built from relationships; assign its foreign keys
        if absence is None:
            absence = AbsenceRecord(attendance=record, student_id=record.student_id,
                                    class_id=record.class_id, absence_date=record.attendance_date)
            db.session.add(absence)
        if record.status == "A" and any(e.status == "Approved" for e in absence.excuses):
            record.status = "E"
        absence.status = "Excused" if record.status == "E" else "Unexcused"
        absence.absence_date = record.attendance_date
    elif record.absence is not None:
        record.absence = None  # delete-orphan cascade removes the absence and its excuses
    return record


# ---------------------------------------------------------------- Lab 7 / 8
def record_class_attendance(class_section, date_value, statuses, user=None, subject=None,
                            period="Whole Day", remarks=None):
    """Save attendance for a whole class.

    `statuses` maps student_id -> status code. All entries are validated first;
    if any entry is invalid nothing is saved (all-or-nothing).
    Returns the list of created Attendance rows.
    """
    attendance_date = school_date(date_value, class_section.school_year)
    if period not in PERIODS:
        raise ValidationError("Please select a valid attendance period.")
    if not statuses:
        raise ValidationError("There are no students to record. Enroll students in this class first.")

    errors, entries = [], []
    for student_id, status in statuses.items():
        student = db.session.get(Student, int(student_id))
        errs = validate_entry(student, class_section, attendance_date, status)
        errors.extend(errs)
        if not errs:
            entries.append((student, status))
    if errors:
        raise ValidationError("\n".join(errors))

    remarks = remarks or {}
    created = []
    for student, status in entries:
        record = Attendance(student_id=student.student_id, class_id=class_section.class_id,
                            attendance_date=attendance_date, subject=subject or None, period=period,
                            status=status, remarks=(remarks.get(student.student_id) or None),
                            recorded_by=getattr(user, "user_id", None))
        db.session.add(record)
        sync_absence(record)
        created.append(record)
    db.session.commit()
    return created


def update_attendance(record, status, remarks=None, user=None):
    """Correct one attendance row and re-sync its absence (Lab 8 / 10)."""
    if status not in STATUS_CODES:
        raise ValidationError("Please select a valid attendance status.")
    record.status = status
    record.remarks = remarks or None
    record.recorded_by = getattr(user, "user_id", record.recorded_by)
    sync_absence(record)
    db.session.commit()
    return record


# ---------------------------------------------------------------- Lab 13
def submit_excuse(absence, reason, remarks=None, attachment=None, user=None):
    if absence is None:
        raise ValidationError("Absence record not found.")
    if not reason:
        raise ValidationError("Reason for the absence is required.")
    if reason not in EXCUSE_REASONS:
        raise ValidationError("Please select a valid reason.")
    if reason == "Other" and not (remarks or "").strip():
        raise ValidationError("Please describe the reason in Remarks when 'Other' is selected.")
    if absence.status == "Excused" and not absence.excuses:
        raise ValidationError("This absence is already marked as excused.")
    if absence.has_open_excuse:
        raise ValidationError(f"An excuse for {absence.student.display_name} on "
                              f"{absence.absence_date:%m/%d/%Y} is already pending or approved.")
    excuse = Excuse(absence=absence, student_id=absence.student_id, reason=reason,
                    remarks=(remarks or "").strip() or None, attachment=attachment,
                    status="Pending", submitted_by=getattr(user, "user_id", None))
    db.session.add(excuse)
    db.session.commit()
    return excuse


# ---------------------------------------------------------------- Lab 14 / 15
def review_excuse(excuse, decision, review_remarks=None, user=None):
    if excuse.status != "Pending":
        raise ValidationError(f"This excuse has already been {excuse.status.lower()}.")
    if decision not in ("Approved", "Rejected"):
        raise ValidationError("Decision must be Approved or Rejected.")
    if decision == "Rejected" and not (review_remarks or "").strip():
        raise ValidationError("Please give a reason when rejecting an excuse.")

    excuse.status = decision
    excuse.review_remarks = (review_remarks or "").strip() or None
    excuse.reviewed_by = getattr(user, "user_id", None)
    excuse.reviewed_at = datetime.now()

    attendance = excuse.absence.attendance
    if decision == "Approved" and attendance.status == "A":
        attendance.status = "E"            # Absent + Approved -> Excused
    sync_absence(attendance)
    db.session.commit()
    return excuse


def status_options():
    return [(code, STATUS_LABELS[code]) for code in STATUS_CODES]
