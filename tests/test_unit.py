"""Lab 26 - Unit tests: each module tested independently.

Test IDs (UT-xx) match documentation/Unit_Test_Report.md.
"""
from datetime import date, timedelta

import pytest

from models import AbsenceRecord, Attendance, ClassSection, Excuse, Student
from services import attendance_service as svc
from services import validation as v
from services.backup_service import BackupError, create_backup, restore_backup, verify_backup
from services.stats_service import attendance_alerts, class_report, dashboard_data, student_summary, summarize_counts
from tests.conftest import last_school_day


def school_days(n):
    days, d = [], last_school_day()
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    return days


# ------------------------------------------------------------------ Student module
class TestStudent:
    def test_ut01_add_student(self, login_as, db):
        client = login_as("Registrar")
        resp = client.post("/students/new", data={"student_number": "2026-0100", "first_name": "Juan",
                                                  "middle_name": "D.", "last_name": "Dela Cruz", "gender": "Male",
                                                  "birth_date": "2012-01-15", "contact_number": "09171234567"})
        assert resp.status_code == 302
        s = Student.query.filter_by(student_number="2026-0100").one()
        assert s.full_name == "Juan D. Dela Cruz" and s.status == "Active"

    def test_ut02_edit_student(self, login_as, db, school):
        client = login_as("Registrar")
        s = school["students"][0]
        resp = client.post(f"/students/{s.student_id}/edit", data={
            "student_number": s.student_number, "first_name": "Juan", "last_name": "Dela Cruz Jr.",
            "gender": "Male", "birth_date": "2012-01-15", "contact_number": ""})
        assert resp.status_code == 302
        assert db.session.get(Student, s.student_id).last_name == "Dela Cruz Jr."

    def test_ut03_delete_student_without_history(self, login_as, db, school):
        client = login_as("Registrar")
        s = school["students"][3]
        client.post(f"/students/{s.student_id}/delete")
        assert db.session.get(Student, s.student_id) is None

    def test_ut04_delete_student_with_history_deactivates(self, login_as, db, school):
        cls, s = school["cls"], school["students"][0]
        svc.record_class_attendance(cls, last_school_day().isoformat(), {s.student_id: "P"})
        client = login_as("Registrar")
        client.post(f"/students/{s.student_id}/delete")
        assert db.session.get(Student, s.student_id).status == "Inactive"

    def test_ut05_duplicate_student_number_rejected(self, login_as, school):
        client = login_as("Registrar")
        resp = client.post("/students/new", data={"student_number": "2026-0001", "first_name": "X", "last_name": "Y",
                                                  "gender": "Male", "birth_date": "2012-01-01"})
        assert resp.status_code == 400 and b"already registered" in resp.data

    @pytest.mark.parametrize("value", ["", "26-1", "2026-01", "abcd-efgh"])
    def test_ut06_invalid_student_number(self, value):
        with pytest.raises(v.ValidationError):
            v.student_number(value)

    def test_ut07_search_student(self, login_as, school):
        client = login_as("Teacher")
        resp = client.get("/students/?q=Reyes")
        assert b"Reyes" in resp.data and b"Garcia" not in resp.data


# ------------------------------------------------------------------ Class module
class TestClass:
    def test_ut08_create_class(self, login_as, school):
        client = login_as("Registrar")
        resp = client.post("/classes/new", data={"class_code": "g7-mabini", "grade_level": "Grade 7",
                                                 "section": "Mabini", "school_year_id": school["sy"].school_year_id})
        assert resp.status_code == 302
        c = ClassSection.query.filter_by(class_code="G7-MABINI").one()
        assert c.label == "Grade 7 - Mabini"

    def test_ut09_update_class_and_assign_adviser(self, login_as, db, school, users):
        client = login_as("Administrator")
        cls = school["cls"]
        resp = client.post(f"/classes/{cls.class_id}/edit", data={
            "class_code": cls.class_code, "grade_level": "Grade 8", "section": "Rizal",
            "school_year_id": cls.school_year_id, "adviser_id": users["Teacher"].user_id})
        assert resp.status_code == 302
        assert db.session.get(ClassSection, cls.class_id).adviser_id == users["Teacher"].user_id

    def test_ut10_duplicate_section_rejected(self, login_as, school):
        client = login_as("Registrar")
        resp = client.post("/classes/new", data={"class_code": "OTHER", "grade_level": "Grade 8", "section": "Rizal",
                                                 "school_year_id": school["sy"].school_year_id})
        assert resp.status_code == 400

    def test_ut11_enroll_student(self, login_as, db, school):
        client = login_as("Registrar")
        s = Student(student_number="2026-0099", first_name="New", last_name="Student", gender="Male",
                    birth_date=date(2012, 1, 1))
        db.session.add(s)
        db.session.commit()
        client.post(f"/classes/{school['cls'].class_id}/enroll/", data={"student_ids": [s.student_id]})
        assert s in school["cls"].roster


# ------------------------------------------------------------------ Attendance module
class TestAttendance:
    def test_ut12_save_attendance_for_class(self, school):
        cls, st = school["cls"], school["students"]
        created = svc.record_class_attendance(cls, last_school_day().isoformat(),
                                              {st[0].student_id: "P", st[1].student_id: "P",
                                               st[2].student_id: "A", st[3].student_id: "L"})
        assert len(created) == 4
        assert sorted(a.status for a in Attendance.query.all()) == ["A", "L", "P", "P"]

    def test_ut13_duplicate_attendance_blocked(self, school):
        cls, s = school["cls"], school["students"][0]
        d = last_school_day()
        svc.record_class_attendance(cls, d.isoformat(), {s.student_id: "P"})
        with pytest.raises(v.ValidationError) as exc:
            svc.record_class_attendance(cls, d.isoformat(), {s.student_id: "A"})
        assert f"Attendance for Juan Dela Cruz on {d:%B %d, %Y} has already been recorded." in str(exc.value)

    def test_ut14_inactive_student_blocked(self, db, school):
        s = school["students"][0]
        s.status = "Inactive"
        db.session.commit()
        with pytest.raises(v.ValidationError, match="inactive"):
            svc.record_class_attendance(school["cls"], last_school_day().isoformat(), {s.student_id: "P"})

    def test_ut15_not_enrolled_blocked(self, db, school):
        s = Student(student_number="2026-0500", first_name="Out", last_name="Sider", gender="Male",
                    birth_date=date(2012, 1, 1))
        db.session.add(s)
        db.session.commit()
        with pytest.raises(v.ValidationError, match="not enrolled"):
            svc.record_class_attendance(school["cls"], last_school_day().isoformat(), {s.student_id: "P"})

    def test_ut16_missing_status_blocked(self, school):
        with pytest.raises(v.ValidationError, match="No attendance status"):
            svc.record_class_attendance(school["cls"], last_school_day().isoformat(),
                                        {school["students"][0].student_id: None})

    @pytest.mark.parametrize("bad", ["2026-13-45", "not-a-date", (date.today() + timedelta(days=3)).isoformat()])
    def test_ut17_invalid_date_blocked(self, school, bad):
        with pytest.raises(v.ValidationError):
            svc.record_class_attendance(school["cls"], bad, {school["students"][0].student_id: "P"})

    def test_ut18_all_or_nothing(self, school):
        st = school["students"]
        with pytest.raises(v.ValidationError):
            svc.record_class_attendance(school["cls"], last_school_day().isoformat(),
                                        {st[0].student_id: "P", st[1].student_id: "X"})
        assert Attendance.query.count() == 0


# ------------------------------------------------------------------ Absence module
class TestAbsence:
    def test_ut19_absent_creates_absence_record(self, school):
        s = school["students"][2]
        svc.record_class_attendance(school["cls"], last_school_day().isoformat(), {s.student_id: "A"})
        ab = AbsenceRecord.query.one()
        assert ab.student_id == s.student_id and ab.status == "Unexcused"

    def test_ut20_present_creates_no_absence(self, school):
        svc.record_class_attendance(school["cls"], last_school_day().isoformat(),
                                    {school["students"][0].student_id: "P", school["students"][1].student_id: "L"})
        assert AbsenceRecord.query.count() == 0

    def test_ut21_correcting_absent_to_present_removes_absence(self, school):
        rec = svc.record_class_attendance(school["cls"], last_school_day().isoformat(),
                                          {school["students"][2].student_id: "A"})[0]
        svc.update_attendance(rec, "P")
        assert AbsenceRecord.query.count() == 0

    def test_ut22_attendance_summary_formula(self, school):
        s = school["students"][2]
        statuses = ["P"] * 6 + ["L"] * 2 + ["A"] * 1 + ["E"] * 1
        for d, st in zip(school_days(len(statuses)), statuses):
            svc.record_class_attendance(school["cls"], d.isoformat(), {s.student_id: st})
        summ = student_summary(s)
        assert summ == {"total_days": 10, "present": 6, "late": 2, "absent": 2, "excused": 1, "unexcused": 1,
                        "rate": 80.0}


# ------------------------------------------------------------------ Excuse module
class TestExcuse:
    def _absence(self, school):
        svc.record_class_attendance(school["cls"], last_school_day().isoformat(), {school["students"][2].student_id: "A"})
        return AbsenceRecord.query.one()

    def test_ut23_submit_excuse(self, school):
        e = svc.submit_excuse(self._absence(school), "Medical Appointment", "Check-up")
        assert e.status == "Pending"

    def test_ut24_missing_reason_rejected(self, school):
        with pytest.raises(v.ValidationError, match="Reason"):
            svc.submit_excuse(self._absence(school), "")

    def test_ut25_other_requires_remarks(self, school):
        with pytest.raises(v.ValidationError, match="Remarks"):
            svc.submit_excuse(self._absence(school), "Other", "")

    def test_ut26_approve_excuse_sets_excused(self, school, users):
        ab = self._absence(school)
        e = svc.submit_excuse(ab, "Illness")
        svc.review_excuse(e, "Approved", user=users["Adviser"])
        assert ab.attendance.status == "E" and ab.status == "Excused" and e.reviewed_by == users["Adviser"].user_id

    def test_ut27_reject_requires_reason_and_keeps_unexcused(self, school):
        ab = self._absence(school)
        e = svc.submit_excuse(ab, "Illness")
        with pytest.raises(v.ValidationError):
            svc.review_excuse(e, "Rejected", "")
        svc.review_excuse(e, "Rejected", "No medical certificate")
        assert ab.attendance.status == "A" and ab.status == "Unexcused"

    def test_ut28_no_second_pending_excuse(self, school):
        ab = self._absence(school)
        svc.submit_excuse(ab, "Illness")
        with pytest.raises(v.ValidationError, match="already pending"):
            svc.submit_excuse(ab, "Illness")

    def test_ut29_cannot_review_twice(self, school):
        e = svc.submit_excuse(self._absence(school), "Illness")
        svc.review_excuse(e, "Approved")
        with pytest.raises(v.ValidationError, match="already been approved"):
            svc.review_excuse(e, "Rejected", "late")


# ------------------------------------------------------------------ Reports & dashboard
class TestReportsDashboard:
    def test_ut30_class_report_rows(self, school):
        st = school["students"]
        for d in school_days(3):
            svc.record_class_attendance(school["cls"], d.isoformat(),
                                        {st[0].student_id: "P", st[1].student_id: "L", st[2].student_id: "A",
                                         st[3].student_id: "P"})
        rows = class_report(school["cls"])
        assert rows[0]["student"].first_name == "Pedro" and rows[0]["absent"] == 3 and rows[0]["rate"] == 0.0
        juan = next(r for r in rows if r["student"].first_name == "Juan")
        assert juan["rate"] == 100.0

    def test_ut31_rate_with_late_excluded(self, db):
        from models import AttendanceSetting
        AttendanceSetting.query.filter_by(key="late_counts_as_present").one().value = "0"
        db.session.commit()
        assert summarize_counts({"P": 8, "L": 2, "A": 0, "E": 0})["rate"] == 80.0

    def test_ut32_dashboard_statistics(self, school):
        st = school["students"]
        today = last_school_day()
        svc.record_class_attendance(school["cls"], today.isoformat(),
                                    {st[0].student_id: "P", st[1].student_id: "P", st[2].student_id: "A",
                                     st[3].student_id: "L"})
        d = dashboard_data(today=today)
        assert d["total_students"] == 4
        assert (d["today_summary"]["present"], d["today_summary"]["absent"], d["today_summary"]["late"]) == (2, 1, 1)
        assert d["today_summary"]["rate"] == 75.0

    def test_ut33_attendance_alert_threshold(self, school):
        s = school["students"][2]
        for d in school_days(5):
            svc.record_class_attendance(school["cls"], d.isoformat(), {s.student_id: "A"})
        alerts, threshold = attendance_alerts()
        assert threshold == 5 and alerts[0]["student"].student_id == s.student_id and alerts[0]["unexcused"] == 5


# ------------------------------------------------------------------ Login / users
class TestLogin:
    def test_ut34_valid_login(self, client, users):
        resp = client.post("/login", data={"username": "administrator", "password": "admin12345"})
        assert resp.status_code == 302 and "/dashboard" in resp.headers["Location"]

    def test_ut35_invalid_login(self, client, users):
        resp = client.post("/login", data={"username": "administrator", "password": "wrong"})
        assert resp.status_code == 401 and b"Invalid username or password" in resp.data

    def test_ut36_inactive_user_cannot_login(self, client, db, users):
        users["Teacher"].is_active_user = False
        db.session.commit()
        resp = client.post("/login", data={"username": "teacher", "password": "teacher12345"})
        assert resp.status_code == 403

    def test_ut37_password_hashed(self, users):
        assert users["Teacher"].password_hash != "teacher12345"
        assert users["Teacher"].check_password("teacher12345")


# ------------------------------------------------------------------ Backup
class TestBackup:
    def test_ut38_backup_restore_roundtrip(self, app, db, school):
        path = create_backup(folder=app.config["BACKUP_FOLDER"])
        verify_backup(path)
        db.session.delete(school["students"][3])
        db.session.commit()
        assert Student.query.count() == 3
        restore_backup(path)
        assert Student.query.count() == 4

    def test_ut39_tampered_backup_detected(self, app, school):
        path = create_backup(folder=app.config["BACKUP_FOLDER"])
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace("Juan", "Hacker"))
        with pytest.raises(BackupError, match="Checksum"):
            verify_backup(path)
