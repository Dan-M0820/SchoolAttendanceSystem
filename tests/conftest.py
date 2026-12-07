"""Shared pytest fixtures. Each test runs against a fresh in-memory SQLite database."""
import os
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from extensions import db as _db  # noqa: E402
from models import AttendanceSetting, ClassSection, Enrollment, SchoolYear, Student, User  # noqa: E402

PASSWORDS = {"Administrator": "admin12345", "Teacher": "teacher12345", "Adviser": "adviser12345",
             "Registrar": "registrar12345", "Principal": "principal12345"}


def last_school_day(d=None):
    """Most recent weekday on or before d (attendance is not allowed on weekends or future dates)."""
    d = d or date.today()
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


@pytest.fixture
def app(tmp_path):
    app = create_app("testing")
    app.config.update(UPLOAD_FOLDER=str(tmp_path / "uploads"), BACKUP_FOLDER=str(tmp_path / "backups"))
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    with app.app_context():
        _db.create_all()
        AttendanceSetting.ensure_defaults()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def db(app):
    return _db


@pytest.fixture
def users(db):
    out = {}
    for role, pw in PASSWORDS.items():
        u = User(username=role.lower(), full_name=f"Test {role}", role=role)
        u.set_password(pw)
        db.session.add(u)
        out[role] = u
    db.session.commit()
    return out


@pytest.fixture
def school(db, users):
    """One active school year, class Grade 8 - Rizal and four enrolled students."""
    today = date.today()
    sy = SchoolYear(name="TEST-SY", start_date=today - timedelta(days=200), end_date=today + timedelta(days=100),
                    is_active=True)
    cls = ClassSection(class_code="G8-RIZAL", class_name="Grade 8 - Rizal", grade_level="Grade 8", section="Rizal",
                       school_year=sy, adviser=users["Adviser"])
    db.session.add_all([sy, cls])
    names = [("2026-0001", "Juan", "Dela Cruz", "Male"), ("2026-0002", "Maria", "Santos", "Female"),
             ("2026-0003", "Pedro", "Reyes", "Male"), ("2026-0004", "Ana", "Garcia", "Female")]
    students = []
    for number, first, last, gender in names:
        s = Student(student_number=number, first_name=first, last_name=last, gender=gender,
                    birth_date=date(2012, 1, 15), status="Active")
        db.session.add(s)
        db.session.add(Enrollment(student=s, class_section=cls))
        students.append(s)
    db.session.commit()
    return {"sy": sy, "cls": cls, "students": students}


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, role):
    return client.post("/login", data={"username": role.lower(), "password": PASSWORDS[role]},
                       follow_redirects=False)


@pytest.fixture
def login_as(client, users):
    def _login(role):
        resp = login(client, role)
        assert resp.status_code == 302, f"login failed for {role}"
        return client
    return _login
