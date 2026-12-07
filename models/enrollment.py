from datetime import date

from extensions import db


class Enrollment(db.Model):
    __tablename__ = "enrollments"
    __table_args__ = (db.UniqueConstraint("student_id", "class_id", name="uq_enrollment_student_class"),)

    enrollment_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.student_id"), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.class_id"), nullable=False)
    date_enrolled = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.String(15), nullable=False, default="Enrolled")  # Enrolled / Dropped / Transferred

    student = db.relationship("Student", back_populates="enrollments")
    class_section = db.relationship("ClassSection", back_populates="enrollments")
