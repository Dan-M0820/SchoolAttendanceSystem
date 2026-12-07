"""Attendance statistics, report data, dashboard and alerts (Labs 12, 16-21).

Counting rules used everywhere in the system:
    Total school days  = number of attendance records
    Present            = status P
    Late               = status L
    Absent (total)     = status A + status E
    Excused            = status E
    Unexcused          = status A
    Attendance rate    = (Present days / Total school days) x 100
                         where Present days = P + L  (a late student still attended)
                         - set `late_counts_as_present` to 0 to use P only.
"""
from collections import OrderedDict
from datetime import date, timedelta

from sqlalchemy import func

from extensions import db
from models import Attendance, AttendanceSetting, ClassSection, Enrollment, SchoolYear, Student


def empty_counts():
    return {"P": 0, "L": 0, "A": 0, "E": 0}


def summarize_counts(counts):
    """Turn raw status counts into the summary used by every report."""
    total = sum(counts.values())
    late_present = AttendanceSetting.get("late_counts_as_present", int) == 1
    attended = counts["P"] + (counts["L"] if late_present else 0)
    return {
        "total_days": total,
        "present": counts["P"],
        "late": counts["L"],
        "absent": counts["A"] + counts["E"],
        "excused": counts["E"],
        "unexcused": counts["A"],
        "rate": round(attended / total * 100, 2) if total else 0.0,
    }


def attendance_rate(present, late, total):
    late_present = AttendanceSetting.get("late_counts_as_present", int) == 1
    attended = present + (late if late_present else 0)
    return round(attended / total * 100, 2) if total else 0.0


# ---------------------------------------------------------------- Lab 19 filters
def filtered_query(filters=None):
    """Attendance query narrowed by the report filters (Lab 19)."""
    f = filters or {}
    q = Attendance.query.join(Student).join(ClassSection, Attendance.class_id == ClassSection.class_id)
    if f.get("date_from"):
        q = q.filter(Attendance.attendance_date >= f["date_from"])
    if f.get("date_to"):
        q = q.filter(Attendance.attendance_date <= f["date_to"])
    if f.get("school_year_id"):
        q = q.filter(ClassSection.school_year_id == f["school_year_id"])
    if f.get("grade_level"):
        q = q.filter(ClassSection.grade_level == f["grade_level"])
    if f.get("section"):
        q = q.filter(ClassSection.section == f["section"])
    if f.get("class_id"):
        q = q.filter(Attendance.class_id == f["class_id"])
    if f.get("class_ids") is not None:  # Adviser scope
        q = q.filter(Attendance.class_id.in_(f["class_ids"]))
    if f.get("student_id"):
        q = q.filter(Attendance.student_id == f["student_id"])
    if f.get("status"):
        q = q.filter(Attendance.status == f["status"])
    return q


def counts_for(filters=None):
    rows = (filtered_query(filters).with_entities(Attendance.status, func.count(Attendance.attendance_id))
            .group_by(Attendance.status).all())
    counts = empty_counts()
    for status, n in rows:
        counts[status] = n
    return counts


# ---------------------------------------------------------------- Lab 4 / 12 / 17
def student_summary(student, filters=None):
    f = dict(filters or {})
    f["student_id"] = student.student_id
    f.pop("status", None)
    return summarize_counts(counts_for(f))


# ---------------------------------------------------------------- Lab 18
def class_report(class_section, filters=None):
    f = dict(filters or {})
    f["class_id"] = class_section.class_id
    f.pop("status", None)
    rows = (filtered_query(f)
            .with_entities(Attendance.student_id, Attendance.status, func.count(Attendance.attendance_id))
            .group_by(Attendance.student_id, Attendance.status).all())
    per_student = {}
    for student_id, status, n in rows:
        per_student.setdefault(student_id, empty_counts())[status] = n
    report = []
    for student in class_section.roster:
        summary = summarize_counts(per_student.get(student.student_id, empty_counts()))
        summary["student"] = student
        report.append(summary)
    # Students with the most absences first so problems stand out
    report.sort(key=lambda r: (-r["absent"], r["student"].last_name))
    return report


# ---------------------------------------------------------------- Lab 16
def daily_report(class_section, report_date):
    records = {a.student_id: a for a in Attendance.query.filter_by(
        class_id=class_section.class_id, attendance_date=report_date)}
    rows = [{"student": s, "record": records.get(s.student_id)} for s in class_section.roster]
    counts = empty_counts()
    for r in records.values():
        counts[r.status] += 1
    return rows, summarize_counts(counts)


# ---------------------------------------------------------------- Lab 21
def attendance_alerts(limit=None, school_year_id=None, class_ids=None):
    threshold = AttendanceSetting.get("alert_unexcused_threshold", int)
    q = (db.session.query(Student, func.count(Attendance.attendance_id).label("unexcused"))
         .join(Attendance, Attendance.student_id == Student.student_id)
         .filter(Attendance.status == "A", Student.status == "Active"))
    if school_year_id:
        q = q.join(ClassSection, Attendance.class_id == ClassSection.class_id).filter(
            ClassSection.school_year_id == school_year_id)
    if class_ids is not None:
        q = q.filter(Attendance.class_id.in_(class_ids))
    q = (q.group_by(Student.student_id)
         .having(func.count(Attendance.attendance_id) >= threshold)
         .order_by(func.count(Attendance.attendance_id).desc(), Student.last_name))
    if limit:
        q = q.limit(limit)
    return [{"student": s, "unexcused": n} for s, n in q.all()], threshold


# ---------------------------------------------------------------- Lab 20
def dashboard_data(today=None, class_ids=None):
    today = today or date.today()
    sy = SchoolYear.active()
    sy_filter = {"school_year_id": sy.school_year_id} if sy else {}
    if class_ids is not None:  # Adviser: only the advised class(es)
        sy_filter["class_ids"] = class_ids

    if class_ids is None:
        total_students = Student.query.filter_by(status="Active").count()
    else:
        total_students = (Student.query.join(Enrollment, Enrollment.student_id == Student.student_id)
                          .filter(Student.status == "Active", Enrollment.status == "Enrolled",
                                  Enrollment.class_id.in_(class_ids)).distinct().count())
    today_counts = counts_for({**sy_filter, "date_from": today, "date_to": today})
    today_summary = summarize_counts(today_counts)

    # Monthly trend for the active school year (or the last 6 months)
    start = sy.start_date if sy else today - timedelta(days=180)
    trend = OrderedDict()
    month_rows = (filtered_query({**sy_filter, "date_from": start, "date_to": today})
                  .with_entities(Attendance.attendance_date, Attendance.status).all())
    for d, status in month_rows:
        key = d.strftime("%Y-%m")
        trend.setdefault(key, empty_counts())[status] += 1
    trend = OrderedDict(sorted(trend.items()))
    trend_labels = [date(int(k[:4]), int(k[5:]), 1).strftime("%b %Y") for k in trend]
    trend_rates = [summarize_counts(c)["rate"] for c in trend.values()]
    trend_absences = [c["A"] + c["E"] for c in trend.values()]

    # Absence by class / attendance rate by grade level
    by_class, by_grade = {}, {}
    rows = (filtered_query(sy_filter)
            .with_entities(ClassSection.grade_level, ClassSection.section, Attendance.status,
                           func.count(Attendance.attendance_id))
            .group_by(ClassSection.grade_level, ClassSection.section, Attendance.status).all())
    for grade, section, status, n in rows:
        by_class.setdefault(f"{grade} - {section}", empty_counts())[status] += n
        by_grade.setdefault(grade, empty_counts())[status] += n

    overall = summarize_counts(counts_for(sy_filter))
    alerts, threshold = attendance_alerts(limit=10, school_year_id=sy.school_year_id if sy else None,
                                          class_ids=class_ids)
    frequent_q = (db.session.query(Student, func.count(Attendance.attendance_id))
                  .join(Attendance).filter(Attendance.status.in_(["A", "E"])))
    if class_ids is not None:
        frequent_q = frequent_q.filter(Attendance.class_id.in_(class_ids))
    frequent = (frequent_q.group_by(Student.student_id)
                .order_by(func.count(Attendance.attendance_id).desc()).limit(5).all())

    return {
        "school_year": sy,
        "today": today,
        "total_students": total_students,
        "today_summary": today_summary,
        "today_counts": today_counts,
        "overall": overall,
        "trend_labels": trend_labels,
        "trend_rates": trend_rates,
        "trend_absences": trend_absences,
        "class_labels": sorted(by_class),
        "class_absences": [by_class[k]["A"] + by_class[k]["E"] for k in sorted(by_class)],
        "grade_labels": sorted(by_grade),
        "grade_rates": [summarize_counts(by_grade[k])["rate"] for k in sorted(by_grade)],
        "alerts": alerts,
        "alert_threshold": threshold,
        "frequent": [{"student": s, "absences": n} for s, n in frequent],
    }
