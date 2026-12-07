"""CSV import of initial student data (Lab 33 - deployment data load).

Expected columns (header row required):
    student_number,first_name,middle_name,last_name,gender,birth_date,contact_number
birth_date accepts YYYY-MM-DD or MM/DD/YYYY.
"""
import csv

from extensions import db
from models import ClassSection, Enrollment, Student
from services import validation as v

REQUIRED_COLUMNS = {"student_number", "first_name", "last_name", "gender", "birth_date"}


def import_students(file_obj, class_code=None):
    reader = csv.DictReader(file_obj)
    missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
    if missing:
        return {"created": 0, "enrolled": 0, "errors": [f"Missing column(s): {', '.join(sorted(missing))}"]}

    class_section = None
    if class_code:
        class_section = ClassSection.query.filter_by(class_code=class_code).first()
        if not class_section:
            return {"created": 0, "enrolled": 0, "errors": [f"Class code {class_code} not found."]}

    created = enrolled = 0
    errors = []
    seen = set()
    for line_no, row in enumerate(reader, start=2):
        try:
            number = v.student_number(row.get("student_number"))
            if number in seen or Student.query.filter_by(student_number=number).first():
                raise v.ValidationError(f"Student number {number} already exists.")
            student = Student(
                student_number=number,
                first_name=v.required(row.get("first_name"), "First name"),
                middle_name=v.optional(row.get("middle_name")),
                last_name=v.required(row.get("last_name"), "Last name"),
                gender=v.choice((row.get("gender") or "").strip().title(), ["Male", "Female"], "Gender"),
                birth_date=v.parse_date(row.get("birth_date"), "Birth date"),
                contact_number=v.contact_number(row.get("contact_number")),
                status="Active",
            )
        except v.ValidationError as exc:
            errors.append(f"Row {line_no}: {exc}")
            continue
        seen.add(number)
        db.session.add(student)
        created += 1
        if class_section:
            db.session.add(Enrollment(student=student, class_section=class_section))
            enrolled += 1
    db.session.commit()
    return {"created": created, "enrolled": enrolled, "errors": errors}
