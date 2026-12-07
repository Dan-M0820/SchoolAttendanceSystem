"""Demo data for development, testing and the final demonstration.

    flask --app app seed            # 40 school days of sample attendance
    flask --app app seed --days 0   # users, classes and students only
"""
import random
from datetime import date, datetime, timedelta

from extensions import db
from models import (AbsenceRecord, Attendance, AttendanceSetting, ClassSection, Enrollment, Excuse,
                    SchoolYear, Student, User)
from services.attendance_service import sync_absence

DEMO_USERS = [
    # username, password, full name, role
    ("admin", "admin12345", "System Administrator", "Administrator"),
    ("teacher", "teacher12345", "Liza M. Santos", "Teacher"),
    ("adviser", "adviser12345", "Ramon C. Villanueva", "Adviser"),
    ("registrar", "registrar12345", "Grace P. Tan", "Registrar"),
    ("principal", "principal12345", "Dr. Ernesto B. Ramos", "Principal"),
]

CLASSES = [
    ("G7-MABINI", "Grade 7", "Mabini"),
    ("G8-RIZAL", "Grade 8", "Rizal"),
    ("G9-BONIFACIO", "Grade 9", "Bonifacio"),
    ("G10-LUNA", "Grade 10", "Luna"),
]

FIRST_M = ["Juan", "Pedro", "Jose", "Mark", "Carlo", "Miguel", "Paolo", "Rafael", "Gabriel", "Adrian", "Kevin", "Joshua"]
FIRST_F = ["Maria", "Ana", "Andrea", "Bea", "Camille", "Danica", "Ella", "Francine", "Hannah", "Isabel", "Joy", "Kyla"]
LAST = ["Dela Cruz", "Santos", "Reyes", "Garcia", "Mendoza", "Bautista", "Villanueva", "Ramos", "Aquino", "Castillo",
        "Flores", "Gonzales", "Lopez", "Navarro", "Pascual", "Torres", "Domingo", "Mijares", "Salazar", "Fernandez"]
MIDDLE = ["D.", "C.", "B.", "M.", "R.", "S.", "L.", "A."]


def _school_days(end, count):
    days, d = [], end
    while len(days) < count:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    return sorted(days)


def seed_demo_data(days=40):
    if User.query.first():
        return "Database already has users - seed skipped. Delete database/attendance.db to start over."
    rng = random.Random(2026)
    AttendanceSetting.ensure_defaults()

    users = {}
    for username, password, name, role in DEMO_USERS:
        u = User(username=username, full_name=name, role=role)
        u.set_password(password)
        db.session.add(u)
        users[username] = u

    today = date.today()
    start_year = today.year if today.month >= 6 else today.year - 1
    # Reuse the school year created by `init-db` if it exists
    sy = SchoolYear.query.filter_by(name=f"{start_year}-{start_year + 1}").first()
    if sy is None:
        sy = SchoolYear(name=f"{start_year}-{start_year + 1}", start_date=date(start_year, 6, 1),
                        end_date=date(start_year + 1, 4, 30))
        db.session.add(sy)
    for other in SchoolYear.query.all():
        other.is_active = False
    sy.is_active = True

    classes = []
    for i, (code, grade, section) in enumerate(CLASSES):
        adviser = users["adviser"] if section == "Rizal" else users["teacher"] if i % 2 == 0 else None
        c = ClassSection(class_code=f"{code}-{start_year}", class_name=f"{grade} - {section}", grade_level=grade,
                         section=section, adviser=adviser, school_year=sy)
        db.session.add(c)
        classes.append(c)

    # The four students used in the lab guide examples, all in Grade 8 - Rizal
    fixed = [("Juan", "D.", "Dela Cruz", "Male", date(2012, 1, 15)), ("Maria", "C.", "Santos", "Female", date(2012, 3, 2)),
             ("Pedro", "B.", "Reyes", "Male", date(2011, 11, 20)), ("Ana", "M.", "Garcia", "Female", date(2012, 6, 9))]
    seq = 1
    students_by_class = {c.class_code: [] for c in classes}
    rizal = classes[1]
    for first, middle, last, gender, bday in fixed:
        s = Student(student_number=f"{start_year}-{seq:04d}", first_name=first, middle_name=middle, last_name=last,
                    gender=gender, birth_date=bday, contact_number=f"0917{rng.randint(1000000, 9999999)}")
        db.session.add(s)
        db.session.add(Enrollment(student=s, class_section=rizal, date_enrolled=sy.start_date))
        students_by_class[rizal.class_code].append(s)
        seq += 1

    used = {(f, l) for f, _, l, _, _ in fixed}
    for c in classes:
        grade_no = int(c.grade_level.split()[1])
        while len(students_by_class[c.class_code]) < 10:
            gender = rng.choice(["Male", "Female"])
            first = rng.choice(FIRST_M if gender == "Male" else FIRST_F)
            last = rng.choice(LAST)
            if (first, last) in used:
                continue
            used.add((first, last))
            s = Student(student_number=f"{start_year}-{seq:04d}", first_name=first, middle_name=rng.choice(MIDDLE),
                        last_name=last, gender=gender,
                        birth_date=date(start_year - 6 - grade_no, rng.randint(1, 12), rng.randint(1, 28)),
                        contact_number=f"09{rng.randint(100000000, 999999999)}")
            db.session.add(s)
            db.session.add(Enrollment(student=s, class_section=c, date_enrolled=sy.start_date))
            students_by_class[c.class_code].append(s)
            seq += 1
    db.session.flush()

    # Sample attendance. Grade 8 - Rizal is left unrecorded for today so it can be used in the live demo.
    created = 0
    last_day = min(today, sy.end_date)
    school_days = [d for d in _school_days(last_day, days) if d >= sy.start_date] if days else []
    # (present prob, late prob) - Pedro Reyes and Ana Garcia get frequent absences for the alert demo
    frequent = {students_by_class[rizal.class_code][2].student_number: (0.62, 0.08),
                students_by_class[rizal.class_code][3].student_number: (0.76, 0.08)}
    for c in classes:
        recorder = c.adviser or users["teacher"]
        for d in school_days:
            if c is rizal and d == today:
                continue
            for s in students_by_class[c.class_code]:
                p_present, p_late = frequent.get(s.student_number, (0.92, 0.04))
                r = rng.random()
                status = "P" if r < p_present else "L" if r < p_present + p_late else "A"
                a = Attendance(student=s, class_section=c, attendance_date=d, status=status, period="Whole Day",
                               recorded_by=recorder.user_id,
                               recorded_at=datetime.combine(d, datetime.min.time()) + timedelta(hours=7, minutes=30))
                db.session.add(a)
                sync_absence(a)
                created += 1
    db.session.flush()

    # A few excuses: some approved (absence becomes Excused), one rejected, some pending
    reasons = ["Medical Appointment", "Illness", "Family Emergency"]
    absences = [ab for ab in AbsenceRecord.query.order_by(AbsenceRecord.absence_date).all()
                if ab.student.student_number not in frequent]
    for i, ab in enumerate(absences[::3]):
        kind = ("Approved", "Approved", "Rejected", "Pending")[i % 4]
        e = Excuse(absence=ab, student_id=ab.student_id, reason=rng.choice(reasons),
                   remarks="Parent's letter submitted to adviser.", status=kind,
                   submitted_by=users["teacher"].user_id,
                   submitted_at=datetime.combine(ab.absence_date + timedelta(days=1), datetime.min.time()) + timedelta(hours=8))
        if kind != "Pending":
            e.reviewed_by = users["adviser"].user_id
            e.reviewed_at = e.submitted_at + timedelta(hours=3)
            e.review_remarks = None if kind == "Approved" else "No supporting document."
        db.session.add(e)
        if kind == "Approved":
            ab.attendance.status = "E"
            sync_absence(ab.attendance)
    db.session.commit()

    lines = [f"Demo data loaded: school year {sy.name}, {len(classes)} classes, "
             f"{Student.query.count()} students, {created} attendance records, {Excuse.query.count()} excuses.",
             "Demo accounts (username / password):"]
    lines += [f"  {u:<10} / {p:<16} {r}" for u, p, _, r in DEMO_USERS]
    lines.append("Change these passwords before deployment.")
    return "\n".join(lines)
