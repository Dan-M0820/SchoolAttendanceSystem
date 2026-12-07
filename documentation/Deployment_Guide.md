# Deployment Guide (Labs 32–33)

## Part A: Prepare for deployment (Lab 32)

### A1. Server requirements
- Windows 10/11 or Ubuntu 22.04 or later; 2 GB RAM; Python 3.10 or later
- Database: SQLite (built in, fine for one school on a single server) **or** PostgreSQL 14 or later (recommended for many users)
- The school LAN, or a public host with HTTPS

### A2. Application files
Copy the whole `SchoolAttendanceSystem/` folder to the server (for example `C:\SchoolAttendanceSystem` or `/opt/SchoolAttendanceSystem`).
Do **not** copy `.venv/`, `database/attendance.db` or `database/backups/` from your development computer.

### A3. Configuration file
```bat
copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```
Edit `.env`:
```
APP_ENV=production
SECRET_KEY=<the long random value printed above>
SCHOOL_NAME=<official school name>
DATABASE_URL=postgresql://attendance_user:StrongPassword1@localhost:5432/school_attendance   # or leave empty for SQLite
SESSION_COOKIE_SECURE=1      # only if served over HTTPS
```

### A4. Production database (PostgreSQL)
```sql
CREATE DATABASE school_attendance;
CREATE USER attendance_user WITH PASSWORD 'StrongPassword1';
GRANT ALL PRIVILEGES ON DATABASE school_attendance TO attendance_user;
\c school_attendance
GRANT ALL ON SCHEMA public TO attendance_user;
```
Then run `flask --app app init-db`, or load `database/schema_postgresql.sql` with `psql`.

### A5. Security settings
- `APP_ENV=production` turns off debug mode and sets HttpOnly, SameSite cookies.
- Use a unique `SECRET_KEY`; never commit `.env`.
- CSRF protection is on for every form; passwords are hashed.
- Do **not** load demo data (`seed`) in production. Create real accounts instead.
- Allow port 8000 (or the reverse-proxy port) only on the school network, or put HTTPS in front.

### Deployment checklist
- [ ] Database finalized (`init-db` run, active school year set in **Settings**)
- [ ] Application tested (`python -m pytest`: 64 passed)
- [ ] User accounts created (administrator, teachers, advisers, registrar, principal)
- [ ] Reports tested (daily, student, class, custom, CSV and print)
- [ ] Backup tested (create → verify → restore on a copy)
- [ ] Security configured (`SECRET_KEY`, production mode, default passwords removed)
- [ ] Documentation completed (user manual, test reports, UAT signed)

## Part B: Deploy (Lab 33)

### B1. Install the application
```bat
cd C:\SchoolAttendanceSystem
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### B2. Configure the production database
```bat
flask --app app init-db
```

### B3. Import the initial student and class data
1. Log in as Administrator → **Settings** → check or add the school year and set it as active.
2. **Classes** → add each class (grade level, section, adviser).
3. Import students per class:
   ```bat
   flask --app app import-students database\sample_students.csv --class-code G8-RIZAL-2026
   ```
   or use **Students → Import CSV** (the columns are described in `database/sample_students.csv`).
   The import report lists any rejected rows and the reason for each.

### B4. Configure user accounts
```bat
flask --app app create-admin
```
Then log in → **Users → + Add User** for every teacher, adviser, registrar and principal.

### B5. Start the server
```bat
python serve.py            :: http://<server-ip>:8000
```
Run at startup on Windows with Task Scheduler ("At startup", program `.venv\Scripts\python.exe`, argument `serve.py`).
On Linux, use a systemd service:
```ini
[Unit]
Description=School Attendance System
After=network.target
[Service]
WorkingDirectory=/opt/SchoolAttendanceSystem
ExecStart=/opt/SchoolAttendanceSystem/.venv/bin/python serve.py
Restart=always
User=www-data
[Install]
WantedBy=multi-user.target
```

### B6. Deployment testing
| Test | Expected result | Result |
|---|---|---|
| Open http://server:8000 from a teacher's computer | Login page loads | |
| Log in with each role | Correct menu shown | |
| Record attendance for one class | Saved; absences created | |
| Generate and print a daily report | Correct report | |
| Create and verify a backup | Integrity check passed | |
| Restart the server | System comes back automatically | |

### B7. Correct deployment problems
| Symptom | Fix |
|---|---|
| `ModuleNotFoundError` | Activate `.venv` and run `pip install -r requirements.txt` |
| `could not connect to server` (PostgreSQL) | Check that the service is running and that `DATABASE_URL` has the right user, password and host |
| Other computers cannot open the site | Allow port 8000 in the firewall; use the server's IP address, not 127.0.0.1 |
| "Session expired" on every form | `SESSION_COOKIE_SECURE=1` without HTTPS. Set it to 0 or enable HTTPS |
| Attendance date rejected | The date must be a weekday inside the **active** school year (Settings) |
