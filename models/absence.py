from datetime import datetime

from extensions import db


class AbsenceRecord(db.Model):
    """Created automatically when attendance status is Absent (Lab 10)."""
    __tablename__ = "absence_records"

    absence_id = db.Column(db.Integer, primary_key=True)
    attendance_id = db.Column(db.Integer, db.ForeignKey("attendance.attendance_id"), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.student_id"), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.class_id"), nullable=False)
    absence_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(10), nullable=False, default="Unexcused")  # Unexcused / Excused
    created_at = db.Column(db.DateTime, default=datetime.now)

    attendance = db.relationship("Attendance", back_populates="absence")
    student = db.relationship("Student")
    class_section = db.relationship("ClassSection")
    excuses = db.relationship("Excuse", back_populates="absence", cascade="all, delete-orphan",
                              order_by="Excuse.submitted_at.desc()")

    @property
    def latest_excuse(self):
        return self.excuses[0] if self.excuses else None

    @property
    def has_open_excuse(self):
        return any(e.status in ("Pending", "Approved") for e in self.excuses)
