from datetime import datetime

from extensions import db

# Lab 8 - attendance status codes
STATUS_LABELS = {"P": "Present", "A": "Absent", "L": "Late", "E": "Excused"}
STATUS_CODES = list(STATUS_LABELS.keys())
PERIODS = ["Whole Day", "Morning", "Afternoon"]


class Attendance(db.Model):
    __tablename__ = "attendance"
    # Lab 9 - one record per student / class / date
    __table_args__ = (
        db.UniqueConstraint("student_id", "class_id", "attendance_date", name="uq_attendance_student_class_date"),
        db.CheckConstraint("status IN ('P','A','L','E')", name="ck_attendance_status"),
    )

    attendance_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.student_id"), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.class_id"), nullable=False)
    attendance_date = db.Column(db.Date, nullable=False, index=True)
    subject = db.Column(db.String(60))
    period = db.Column(db.String(20), nullable=False, default="Whole Day")
    status = db.Column(db.String(1), nullable=False)
    remarks = db.Column(db.String(255))
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    recorded_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)

    student = db.relationship("Student", back_populates="attendance")
    class_section = db.relationship("ClassSection")
    recorder = db.relationship("User")
    absence = db.relationship("AbsenceRecord", back_populates="attendance", uselist=False,
                              cascade="all, delete-orphan")

    @property
    def status_label(self):
        return STATUS_LABELS.get(self.status, self.status)
