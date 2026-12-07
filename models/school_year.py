from extensions import db


class SchoolYear(db.Model):
    __tablename__ = "school_years"

    school_year_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)  # e.g. 2026-2027
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, default=False, nullable=False)

    classes = db.relationship("ClassSection", back_populates="school_year")

    @classmethod
    def active(cls):
        return cls.query.filter_by(is_active=True).first()

    def __repr__(self):
        return f"<SchoolYear {self.name}>"
