from extensions import db

DEFAULT_SETTINGS = {
    "alert_unexcused_threshold": ("5", "Unexcused absences before an attendance alert is shown (Lab 21)"),
    "alert_rate_threshold": ("85", "Attendance rate (%) below which a student is flagged"),
    "late_counts_as_present": ("1", "1 = late days count toward the attendance rate"),
}


class AttendanceSetting(db.Model):
    __tablename__ = "attendance_settings"

    setting_id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(50), unique=True, nullable=False)
    value = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))

    @classmethod
    def get(cls, key, cast=str):
        row = cls.query.filter_by(key=key).first()
        raw = row.value if row else DEFAULT_SETTINGS.get(key, ("",))[0]
        try:
            return cast(raw)
        except (TypeError, ValueError):
            return cast(DEFAULT_SETTINGS[key][0])

    @classmethod
    def ensure_defaults(cls):
        for key, (value, description) in DEFAULT_SETTINGS.items():
            if not cls.query.filter_by(key=key).first():
                db.session.add(cls(key=key, value=value, description=description))
        db.session.commit()
