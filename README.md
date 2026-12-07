# School Attendance System

One integrated web application covering all 35 laboratory activities:
**Student → Class → Attendance → Absence → Excuse → Attendance Reports → Dashboard → Testing → Deployment**

- **Stack:** Python 3.10+ · Flask · Flask-SQLAlchemy · Flask-Login · Flask-WTF (CSRF) · Chart.js (bundled, works offline)
- **Database:** SQLite by default (no setup needed). PostgreSQL works if you set `DATABASE_URL`.
- **Tests:** 64 automated tests (unit, integration, system), all passing.

---

## 1. Quick start (Windows, VS Code terminal)

```bat
cd SchoolAttendanceSystem
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env

flask --app app init-db
flask --app app seed
flask --app app run --debug
```

On macOS/Linux, use `source .venv/bin/activate` and `cp .env.example .env`.

Open **http://127.0.0.1:5000** and log in with one of the demo accounts:

| Username | Password | Role |
|---|---|---|
| admin | admin12345 | Administrator: full system |
| teacher | teacher12345 | Teacher: students, classes, attendance, absences, excuses, reports |
| adviser | adviser12345 | Adviser: attendance, absences, excuses, reports |
| registrar | registrar12345 | Registrar: student and class records, enrollment |
| principal | principal12345 | Principal: dashboard and reports |

`seed` loads 4 classes, 40 students and about 40 school days of sample attendance. Grade 8 - Rizal is left
unrecorded for today, so you can use it in the live demo. To start with an empty system, skip `seed`
and create an administrator with `flask --app app create-admin`.

To start over, delete `database/attendance.db` and run `init-db` and `seed` again.

## 2. Run the tests (Labs 26–28)

```bat
python -m pytest -v
```

## 3. Project structure (Lab 1)

```
SchoolAttendanceSystem/
├── app.py                  Application factory, error handlers, CLI commands
├── config.py               Development / production / testing settings
├── extensions.py           db, login manager, CSRF
├── serve.py                Production server (waitress)
├── controllers/            One Flask blueprint per module (routes)
├── models/                 Database tables (SQLAlchemy models)
├── services/               Business rules: attendance, excuses, statistics, validation, roles, backup, import
├── views/                  HTML templates (Jinja2)
├── assets/                 CSS, JavaScript, Chart.js
├── database/               seed.py, schema_postgresql.sql, sample_students.csv, backups/
├── reports/                Report notes and an exports/ folder
├── uploads/                Excuse attachments
├── tests/                  pytest unit, integration and system tests
└── documentation/          Lab reports, test reports, UAT form, user manual, deployment guide
```

## 4. Command reference

| Command | Purpose |
|---|---|
| `flask --app app init-db` | Create the tables, default settings and the active school year |
| `flask --app app seed` | Load demo data (`--days 0` loads no attendance) |
| `flask --app app create-admin` | Create an administrator account |
| `flask --app app import-students file.csv --class-code CODE` | Import students from a CSV file |
| `flask --app app backup` | Create and verify a backup, keeping the newest 30 |
| `flask --app app restore path\to\backup.json` | Restore a backup (a safety copy of the current data is saved first) |
| `python serve.py` | Run in production on port 8000 |

## 5. Key business rules

| Rule | Where it lives |
|---|---|
| Status codes P / A / L / E | `models/attendance.py` |
| One record per student, class and date; no inactive, not-enrolled, missing-status, future or weekend entries | `services/attendance_service.py`, `validate_entry` |
| Absent creates an absence record automatically | `sync_absence` |
| Absent plus an approved excuse becomes Excused | `review_excuse`, `sync_absence` |
| Attendance rate = (present days ÷ total school days) × 100, where present days = P + L | `services/stats_service.py` |
| Alert when unexcused absences ≥ 5 (you can change this in Settings) | `attendance_alerts` |
| Role access matrix | `services/permissions.py` |

See `documentation/` for the lab-by-lab mapping, test reports, user manual and deployment guide.
