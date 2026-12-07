"""Lab 25 / Lab 28 - System tests: navigation, security, validation and error handling,
report accuracy and performance against the whole application."""
import time

import pytest

from services.permissions import MODULE_ROLES
from tests.conftest import last_school_day, login

PAGES = {  # url -> module
    "/dashboard": "dashboard", "/students/": "students", "/students/new": "students",
    "/classes/": "classes", "/classes/new": "classes", "/attendance/": "attendance",
    "/absences/": "absences", "/absences/summary": "absences", "/excuses/": "excuses",
    "/excuses/new": "excuses", "/reports/": "reports", "/reports/daily": "reports",
    "/reports/student": "reports", "/reports/class": "reports", "/reports/custom?run=1": "reports",
    "/users/": "users", "/settings/": "settings", "/backup/": "backup",
}


@pytest.mark.parametrize("role", list(MODULE_ROLES["dashboard"]))
def test_st01_role_access_matrix(client, users, school, role):
    """Each role reaches only the modules in the access matrix; everything else is 403."""
    login(client, role)
    for url, module in PAGES.items():
        code = client.get(url).status_code
        allowed = MODULE_ROLES[module]
        if url == "/classes/new":  # only Administrator and Registrar may create classes
            allowed = {"Administrator", "Registrar"}
        expected = 200 if role in allowed else 403
        assert code == expected, f"{role} {url} -> {code}, expected {expected}"


def test_st02_menu_matches_role(client, users):
    login(client, "Principal")
    html = client.get("/dashboard").data
    assert b">Reports<" in html and b">Students<" not in html and b">Users<" not in html


def test_st03_login_required(client):
    for url in PAGES:
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_st04_logout(client, users):
    login(client, "Teacher")
    client.post("/logout")
    assert client.get("/dashboard").status_code == 302


def test_st05_open_redirect_blocked(client, users):
    r = client.post("/login?next=https://evil.example.com", data={"username": "teacher", "password": "teacher12345"})
    assert "evil" not in r.headers["Location"]


def test_st06_empty_fields_show_messages(client, users, school):
    login(client, "Administrator")
    r = client.post("/students/new", data={})
    assert r.status_code == 400 and b"Student number is required" in r.data
    r = client.post("/login", data={"username": "", "password": ""})
    r = client.post("/excuses/new", data={})
    assert r.status_code == 400 and b"select the absence" in r.data
    r = client.post("/users/new", data={"username": "ab", "full_name": "", "role": "Teacher", "password": "x"})
    assert r.status_code == 400


def test_st07_duplicate_attendance_message(client, users, school):
    login(client, "Teacher")
    s = school["students"][0]
    data = {"class_id": school["cls"].class_id, "date": last_school_day().isoformat(),
            "student_ids": [s.student_id], f"status_{s.student_id}": "P"}
    client.post("/attendance/", data=data)
    r = client.post("/attendance/", data=data, follow_redirects=True)
    assert b"has already been recorded" in r.data


def test_st08_invalid_date_message(client, users, school):
    login(client, "Teacher")
    r = client.get(f"/attendance/?class_id={school['cls'].class_id}&date=2026-02-30")
    assert b"is not a valid date" in r.data


def test_st09_404_page(client, users):
    login(client, "Administrator")
    r = client.get("/students/99999")
    assert r.status_code == 404 and b"does not exist" in r.data


def test_st10_last_admin_protected(client, users):
    login(client, "Administrator")
    admin = users["Administrator"]
    r = client.post(f"/users/{admin.user_id}/edit", data={"full_name": "A", "role": "Teacher", "is_active": "1"})
    assert r.status_code == 400 and b"at least one active Administrator" in r.data


def test_st11_csv_downloads(client, users, school):
    login(client, "Administrator")
    cls = school["cls"]
    for url in (f"/reports/daily?class_id={cls.class_id}&format=csv",
                f"/reports/class?class_id={cls.class_id}&format=csv",
                f"/reports/student?student_id={school['students'][0].student_id}&format=csv",
                "/reports/custom?run=1&format=csv"):
        r = client.get(url)
        assert r.status_code == 200 and r.mimetype == "text/csv", url


def test_st12_attachment_type_restricted(client, users, school):
    import io
    from services import attendance_service as svc
    from models import AbsenceRecord
    svc.record_class_attendance(school["cls"], last_school_day().isoformat(), {school["students"][0].student_id: "A"})
    login(client, "Teacher")
    ab = AbsenceRecord.query.one()
    r = client.post("/excuses/new", data={"absence_id": ab.absence_id, "reason": "Illness",
                                          "attachment": (io.BytesIO(b"MZ..."), "virus.exe")},
                    content_type="multipart/form-data")
    assert r.status_code == 400 and b"PDF, PNG or JPG" in r.data


def test_st13_performance_with_demo_data(app, client, db):
    """Seed ~1,600 attendance rows; dashboard and class report must respond in under 2 seconds."""
    from database.seed import seed_demo_data
    from models import ClassSection
    seed_demo_data(days=40)
    client.post("/login", data={"username": "admin", "password": "admin12345"})
    for url in ("/dashboard", f"/reports/class?class_id={ClassSection.query.first().class_id}", "/absences/"):
        t = time.perf_counter()
        r = client.get(url)
        elapsed = time.perf_counter() - t
        assert r.status_code == 200 and elapsed < 2.0, f"{url} took {elapsed:.2f}s"
