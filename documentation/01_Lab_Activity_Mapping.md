# Laboratory Activity Mapping

This file shows where each of the 35 laboratory activities is implemented in the School Attendance System.

| Lab | Activity | Main output | Where it is implemented |
|---|---|---|---|
| 1 | Project Setup | Initial application | `app.py`, `config.py`, `extensions.py`, folder structure, navigation menu in `views/base.html` |
| 2 | Database Construction | Working database | `models/` (9 tables), `database/schema_postgresql.sql`, `02_Database_Design.md` |
| 3 | Student Registration | Student module | `controllers/students.py` (add, edit, view, delete/deactivate, search), `views/students/form.html` |
| 4 | Student Profile | Student history | `/students/<id>` with an attendance summary, attendance history and absence history |
| 5 | Class Management | Class module | `controllers/classes.py` (add and edit class; assign adviser, grade level, section and school year) |
| 6 | Student Enrollment | Class roster | `controllers/enrollments.py`, `ClassSection.roster` |
| 7 | Daily Attendance | Attendance module | `/attendance/` with date, class, subject and period, the class roster, and SAVE ATTENDANCE |
| 8 | Attendance Status | P/A/L/E | `STATUS_LABELS` in `models/attendance.py`, a database CHECK constraint, and the status buttons |
| 9 | Attendance Validation | Validated records | `validate_entry()` blocks duplicates, inactive students, students who are not enrolled, missing statuses, and invalid, future or weekend dates |
| 10 | Automatic Absence | Absence records | `sync_absence()` creates an `absence_records` row whenever the status is A |
| 11 | Absence Management | Absence module | `/absences/`: view, search, and filter by date, class, student and status; details page |
| 12 | Absence Summary | Attendance statistics | `/absences/summary`, `summarize_counts()` |
| 13 | Excuse Submission | Excuse requests | `/excuses/new` with reason, remarks and an attachment upload (PDF/PNG/JPG, 5 MB maximum) |
| 14 | Excuse Approval | Approval workflow | Pending → Approved/Rejected through `review_excuse()`; a rejection requires remarks |
| 15 | Excuse Integration | Excused attendance | Absent + Approved → attendance status E, absence status Excused |
| 16 | Daily Report | Daily report | `/reports/daily`: checkmark table, totals, print view and CSV |
| 17 | Student Report | Individual report | `/reports/student`: totals and percentage, with optional date range |
| 18 | Class Report | Class report | `/reports/class`: per-student statistics sorted by absences |
| 19 | Report Filtering | Custom reports | `/reports/custom`: date range, school year, grade level, section, student and status |
| 20 | Dashboard | Visual dashboard | `/dashboard`: KPI cards and four charts (present vs. absent, monthly trend, by class, by grade) |
| 21 | Attendance Alerts | Attendance warnings | IF unexcused ≥ threshold (default 5) THEN show an alert; the threshold can be set in Settings |
| 22 | Login | Authentication | `controllers/auth.py`: hashed passwords, deactivated-account check, logout, change password |
| 23 | User Roles | Access control | `services/permissions.py` MODULE_ROLES matrix; the menu and routes both use it |
| 24 | Module Integration | Complete system | Shared database and services; the flow is proven by integration test IT-01 |
| 25 | Validation/Error Handling | Reliable system | `services/validation.py`; 403/404/413/500/CSRF/IntegrityError handlers in `app.py` |
| 26 | Unit Testing | Unit test report | `tests/test_unit.py`, `Unit_Test_Report.md` |
| 27 | Integration Testing | Integration report | `tests/test_integration.py`, `Integration_Test_Report.md` |
| 28 | System Testing | System test report | `tests/test_system.py`, `System_Test_Report.md` |
| 29 | UAT | User acceptance | `UAT_Evaluation_Form.md` (to be signed by participants) |
| 30 | Bug Fixing | Refined system | `Bug_Tracking_Report.md` |
| 31 | Backup/Recovery | Recovery procedure | `services/backup_service.py`, `/backup/`, CLI `backup`/`restore`, `Backup_and_Recovery.md` |
| 32 | Deployment Preparation | Production-ready system | `.env.example`, `ProductionConfig`, `serve.py`, `Deployment_Guide.md` checklist |
| 33 | Deployment | Deployed system | `Deployment_Guide.md`, CSV import of initial data, `create-admin` |
| 34 | User Manual | Documentation | `User_Manual.md` (13 sections) |
| 35 | Final Demonstration | Complete system | `Final_Demonstration_Script.md` |
