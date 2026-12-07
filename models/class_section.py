from extensions import db


class ClassSection(db.Model):
    """A class/section (table: classes). Named ClassSection because `class` is a Python keyword."""
    __tablename__ = "classes"

    class_id = db.Column(db.Integer, primary_key=True)
    class_code = db.Column(db.String(20), unique=True, nullable=False)
    class_name = db.Column(db.String(100), nullable=False)
    grade_level = db.Column(db.String(20), nullable=False)
    section = db.Column(db.String(50), nullable=False)
    adviser_id = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    school_year_id = db.Column(db.Integer, db.ForeignKey("school_years.school_year_id"), nullable=False)

    adviser = db.relationship("User", back_populates="advised_classes")
    school_year = db.relationship("SchoolYear", back_populates="classes")
    enrollments = db.relationship("Enrollment", back_populates="class_section", cascade="all, delete-orphan")

    @property
    def label(self):
        return f"{self.grade_level} - {self.section}"

    @property
    def roster(self):
        """Enrolled students sorted by last name (Lab 6)."""
        students = [e.student for e in self.enrollments if e.status == "Enrolled"]
        return sorted(students, key=lambda s: (s.last_name.lower(), s.first_name.lower()))

    def __repr__(self):
        return f"<Class {self.class_code} {self.label}>"
