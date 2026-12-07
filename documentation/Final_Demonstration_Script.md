# Final System Demonstration Script (Lab 35)

**Preparation (before the panel arrives):**
```bat
del database\attendance.db
flask --app app seed
flask --app app run
```
Open http://127.0.0.1:5000 in a browser. Grade 8 - Rizal has no attendance yet for today. Run the demo on a
weekday, or pick the most recent weekday in Step 5.

| # | Step | Account | What to do | What to point out |
|---|---|---|---|---|
| 1 | Login | `admin` / `admin12345` | Log in | Hashed passwords; a wrong password shows an error; role-based menu |
| 2 | Register Student | admin | Students → + Add Student: `2026-0050`, Mark Bautista, Male, 2012-05-05 → SAVE | Validation: try a duplicate number or a bad format first |
| 3 | Create Class | admin | Classes → + Add Class: `G8-MABINI-DEMO`, Grade 8, Section Mabini, adviser Ramon C. Villanueva | Duplicate class codes and sections are blocked |
| 4 | Enroll Student | admin | Open **Grade 8 - Rizal** → + Enroll Students → tick Mark Bautista → ENROLL | Roster updates; one class per school year |
| 5 | Record Attendance | `teacher` / `teacher12345` | Attendance → today → Grade 8 - Rizal → Load Class. Mark Mark Bautista **A**, Ana Garcia **L**, the rest **P** → SAVE ATTENDANCE | "1 absence record(s) created automatically"; saving again shows the duplicate error |
| 6 | Generate Absence | teacher | Absences → filter Grade 8 - Rizal | Mark Bautista listed as **Unexcused** automatically |
| 7 | Submit Excuse | teacher | Submit Excuse → Medical Appointment → attach a PDF → SUBMIT | Status **Pending** |
| 8 | Approve Excuse | `adviser` / `adviser12345` | Excuses → Pending → Review → Approve | Workflow: Pending → Approved |
| 9 | Update Attendance | adviser | Attendance → Grade 8 - Rizal → today | Mark's status changed automatically from Absent to **Excused** |
| 10 | Generate Attendance Report | adviser | Reports → Daily (today, Grade 8 - Rizal) → Print; Class report → Download CSV | Mark shown under Excused; totals and attendance rate |
| 11 | View Dashboard | `principal` / `principal12345` | Dashboard | KPIs, 4 charts, ⚠ alerts (Pedro Reyes / Ana Garcia); principal sees only Dashboard and Reports |
| 12 | Logout | principal | Logout | Protected pages redirect to the login page |

**Optional extras if time allows:** Backup & Recovery (create → verify), the Users role matrix,
`python -m pytest` (64 passed), and the Settings alert threshold changing the dashboard alerts.
