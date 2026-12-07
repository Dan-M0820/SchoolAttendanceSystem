from datetime import datetime

from extensions import db

EXCUSE_STATUSES = ["Pending", "Approved", "Rejected"]  # Lab 14
EXCUSE_REASONS = ["Medical Appointment", "Illness", "Family Emergency", "Bereavement",
                  "School Activity", "Weather/Calamity", "Other"]


class Excuse(db.Model):
    __tablename__ = "excuses"

    excuse_id = db.Column(db.Integer, primary_key=True)
    absence_id = db.Column(db.Integer, db.ForeignKey("absence_records.absence_id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.student_id"), nullable=False)
    reason = db.Column(db.String(60), nullable=False)
    remarks = db.Column(db.Text)
    attachment = db.Column(db.String(255))
    status = db.Column(db.String(10), nullable=False, default="Pending")
    submitted_by = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    submitted_at = db.Column(db.DateTime, default=datetime.now)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    reviewed_at = db.Column(db.DateTime)
    review_remarks = db.Column(db.String(255))

    absence = db.relationship("AbsenceRecord", back_populates="excuses")
    student = db.relationship("Student")
    submitter = db.relationship("User", foreign_keys=[submitted_by])
    reviewer = db.relationship("User", foreign_keys=[reviewed_by])
