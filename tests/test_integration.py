"""Lab 27 - Integration test: modules communicate correctly, end to end through the web UI.

Register Student -> Assign to Class -> Record Absent -> Absence Created -> Submit Excuse
-> Approve Excuse -> Attendance becomes Excused -> Report Updated -> Dashboard Updated
"""
from models import AbsenceRecord, Attendance, Excuse, Student
from tests.conftest import last_school_day, login


def test_it01_full_attendance_workflow(client, db, users, school):
    cls = school["cls"]
    day = last_school_day().isoformat()

    # IT-01 Register student (Registrar)
    login(client, "Registrar")
    r = client.post("/students/new", data={"student_number": "2026-0005", "first_name": "Carlo", "last_name": "Mendoza",
                                           "gender": "Male", "birth_date": "2012-04-04", "contact_number": "09170000000"})
    assert r.status_code == 302
    carlo = Student.query.filter_by(student_number="2026-0005").one()

    # IT-02 Assign student to class
    r = client.post(f"/classes/{cls.class_id}/enroll/", data={"student_ids": [carlo.student_id]})
    assert r.status_code == 302 and carlo in cls.roster
    client.post("/logout")

    # IT-03 Record attendance with Carlo absent (Teacher)
    login(client, "Teacher")
    page = client.get(f"/attendance/?class_id={cls.class_id}&date={day}")
    assert b"Carlo" in page.data and b"SAVE ATTENDANCE" in page.data
    form = {"class_id": cls.class_id, "date": day, "period": "Whole Day",
            "student_ids": [s.student_id for s in cls.roster]}
    for s in cls.roster:
        form[f"status_{s.student_id}"] = "A" if s.student_id == carlo.student_id else "P"
    r = client.post("/attendance/", data=form, follow_redirects=True)
    assert b"Attendance saved for 5 student(s)" in r.data and b"1 absence record(s) created" in r.data

    # IT-04 Absence created automatically
    absence = AbsenceRecord.query.filter_by(student_id=carlo.student_id).one()
    assert absence.status == "Unexcused"
    assert b"Carlo" in client.get("/absences/").data

    # IT-05 Submit excuse
    r = client.post("/excuses/new", data={"absence_id": absence.absence_id, "reason": "Medical Appointment",
                                          "remarks": "Dental check-up"})
    assert r.status_code == 302
    excuse = Excuse.query.one()
    assert excuse.status == "Pending"
    client.post("/logout")

    # IT-06 Approve excuse (Adviser)
    login(client, "Adviser")
    r = client.post(f"/excuses/{excuse.excuse_id}/review", data={"decision": "Approved"}, follow_redirects=True)
    assert b"is now Excused" in r.data

    # IT-07 Attendance becomes Excused
    att = Attendance.query.filter_by(student_id=carlo.student_id).one()
    assert att.status == "E" and att.absence.status == "Excused"

    # IT-08 Reports updated
    r = client.get(f"/reports/student?student_id={carlo.student_id}&format=csv")
    assert b"Excused" in r.data and b"Unexcused,0" in r.data
    r = client.get(f"/reports/class?class_id={cls.class_id}&format=csv")
    assert b"2026-0005,Carlo Mendoza,0,0,1,1,0,1,0.0" in r.data
    client.post("/logout")

    # IT-09 Dashboard updated (Principal)
    login(client, "Principal")
    r = client.get("/dashboard")
    assert r.status_code == 200 and b'"pie": [4, 0, 0, 1]' in r.data


def test_it02_rejected_excuse_keeps_absence_unexcused_and_triggers_alert(client, db, users, school):
    from datetime import timedelta
    pedro = school["students"][2]
    login(client, "Teacher")
    d = last_school_day()
    days = []
    while len(days) < 5:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    for day in days:
        client.post("/attendance/", data={"class_id": school["cls"].class_id, "date": day.isoformat(),
                                          "student_ids": [pedro.student_id], f"status_{pedro.student_id}": "A"})
    assert AbsenceRecord.query.count() == 5
    ab = AbsenceRecord.query.first()
    client.post("/excuses/new", data={"absence_id": ab.absence_id, "reason": "Illness"})
    e = Excuse.query.one()
    client.post(f"/excuses/{e.excuse_id}/review", data={"decision": "Rejected", "review_remarks": "No certificate"})
    assert ab.status == "Unexcused"
    r = client.get("/dashboard")
    assert b"Pedro Reyes" in r.data and b"5 Unexcused Absences" in r.data


def test_it03_csv_import_with_enrollment(client, users, school):
    import io
    login(client, "Registrar")
    csv_data = ("student_number,first_name,middle_name,last_name,gender,birth_date,contact_number\n"
                "2026-0201,Lorenzo,P.,Aguilar,Male,2012-02-14,09171112233\n"
                "2026-0001,Dup,,Licate,Male,2012-02-14,\n"
                "bad,Bad,,Row,Male,2012-02-14,\n")
    r = client.post("/students/import", data={"file": (io.BytesIO(csv_data.encode()), "students.csv"),
                                              "class_code": "G8-RIZAL"}, content_type="multipart/form-data",
                    follow_redirects=True)
    assert b"Imported 1 student(s); enrolled 1" in r.data
    assert b"Row 3" in r.data and b"Row 4" in r.data
    assert Student.query.filter_by(student_number="2026-0201").one() in school["cls"].roster
