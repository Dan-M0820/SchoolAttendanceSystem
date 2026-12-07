from datetime import datetime

from extensions import db


class Student(db.Model):
    __tablename__ = "students"

    student_id = db.Column(db.Integer, primary_key=True)
    student_number = db.Column(db.String(20), unique=True, nullable=False)
    first_name = db.Column(db.String(60), nullable=False)
    middle_name = db.Column(db.String(60))
    last_name = db.Column(db.String(60), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    contact_number = db.Column(db.String(20))
    status = db.Column(db.String(10), nullable=False, default="Active")  # Active / Inactive
    created_at = db.Column(db.DateTime, default=datetime.now)

    enrollments = db.relationship("Enrollment", back_populates="student", cascade="all, delete-orphan")
    attendance = db.relationship("Attendance", back_populates="student", cascade="all, delete-orphan")

    @property
    def full_name(self):
        middle = f" {self.middle_name}" if self.middle_name else ""
        return f"{self.first_name}{middle} {self.last_name}"

    @property
    def display_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def is_active(self):
        return self.status == "Active"

    @property
    def current_class(self):
        """The class the student is enrolled in for the active school year."""
        active = [e for e in self.enrollments if e.status == "Enrolled"]
        active.sort(key=lambda e: (e.class_section.school_year.is_active, e.date_enrolled), reverse=True)
        return active[0].class_section if active else None

    def __repr__(self):
        return f"<Student {self.student_number} {self.display_name}>"
