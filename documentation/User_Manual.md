# School Attendance System: User Manual (Lab 34)

## 1. System Overview
The School Attendance System records daily class attendance. It automatically identifies absences, manages excuse
letters, produces attendance reports and shows a dashboard with alerts for students who are absent often.

**Workflow:** Student → Class → Enrollment → Daily Attendance → Absence → Excuse Request → Excuse Approval → Attendance Update → Report → Dashboard

| Role | What you can use |
|---|---|
| Administrator | Everything, including Users, Settings and Backup & Recovery |
| Teacher | Students, Classes, Enrollment, Attendance, Absences, Excuses, Reports |
| Adviser | Attendance, Absences, Excuses (including approval), Reports |
| Registrar | Students, Classes, Enrollment |
| Principal | Dashboard, Reports |

The menu on the left shows only the modules your role can use.

## 2. Login
1. Open the system address given by your administrator (for example `http://192.168.1.10:8000`).
2. Enter your **USERNAME** and **PASSWORD**, then click **LOGIN**.
3. To change your password, open **Change Password** in the menu. Passwords need at least 8 characters with both letters and numbers.
4. Click **Logout** when you finish, especially on shared computers.

"Invalid username or password" means the details are wrong. "This account is deactivated" means you should contact the administrator.

## 3. Student Management
- **Add:** Students → **+ Add Student** → fill in Student Number (format `2026-0001`), names, gender, birth date and contact number (`09XXXXXXXXX`) → **SAVE**. **CLEAR** empties the form.
- **Search:** type a student number or name, then click **Search**. Filter by Active or Inactive.
- **View profile:** click a name to see the student's details, attendance summary, attendance history and absence history.
- **Edit:** open the profile and click **Edit**.
- **Deactivate or activate:** inactive students cannot be enrolled or marked present.
- **Delete:** works only for students with no attendance. Students who have attendance history are deactivated instead, so reports stay accurate.
- **Import CSV:** Students → **Import CSV** loads many students at once and can enroll them in a class.

## 4. Class Management
- Classes → **+ Add Class** → Class Code, Grade Level, Section, Adviser, School Year → **Save**.
- Click **Edit** to change the grade level, section or adviser.
- Use the School Year filter to see classes from other years.
- A class with attendance records cannot be deleted.

## 5. Enrollment
1. Open a class → **+ Enroll Students**.
2. Search for and tick the students (the box in the header ticks everyone) → **ENROLL**.
3. A student can be enrolled in only one class per school year.
4. To take a student off the roster, choose **Dropped** or **Transferred** and click **Remove**. Their history is kept.

## 6. Attendance Recording
1. **Attendance** → choose the **Date**, **Class**, Subject (optional) and **Period** → **Load Class**.
2. Every student starts as **P**. Click **A** (Absent), **L** (Late) or **E** (Excused) where needed. Use **Mark all as** to set the whole class at once.
3. Add remarks if needed, then click **SAVE ATTENDANCE**.
4. Students who already have attendance for that date appear under **Already Recorded**. Use **Edit** to correct one.

The system refuses to save when:
- the student already has attendance for that class and date
- the student is inactive or not enrolled in the class
- no status is selected
- the date is invalid, in the future, on a weekend or outside the active school year

If one entry is invalid, nothing on the sheet is saved. Fix the entry and save again.

## 7. Absence Management
- Marking a student **A** creates an **Unexcused** absence automatically.
- **Absences** lists every absence. Filter by student, date range, class or status (Excused/Unexcused).
- Click **Details** to see the attendance record and any excuse requests.
- **Absence Summary** shows a student's School Days, Present, Late, Absent, Excused, Unexcused and **Attendance Rate**.
  - Attendance Rate = (Present Days ÷ Total School Days) × 100, where Present Days = Present + Late.

## 8. Excuse Management
**Submit (Teacher or Adviser):**
1. From an absence, click **Submit Excuse**, or go to Excuses → **+ New Excuse Request** and pick the absence.
2. Choose a **Reason**, add **Remarks** (required for "Other") and attach a medical certificate or parent's letter (PDF/PNG/JPG, 5 MB maximum).
3. Click **SUBMIT**. The request becomes **Pending**.

**Review (Teacher, Adviser or Administrator):**
1. Excuses → **Pending** → **Review**.
2. Click **Approve** to change the attendance from Absent to **Excused**, or click **Reject** and enter a reason. The absence then stays Unexcused.
3. A reviewed request cannot be changed. If new documents arrive later, submit a new request.

## 9. Attendance Reports
All reports have **Print / Save as PDF** and **Download CSV** buttons.
| Report | How to use it |
|---|---|
| Daily Attendance Report | Choose a date and class. Shows a ✓ under Present, Late, Absent or Excused for each student |
| Student Attendance Report | Search for a student and set an optional date range. Shows totals, percentage and full history |
| Class Attendance Report | Choose a class and date range. Shows per-student statistics, most absences first |
| Custom Report | Filter by date range, school year, grade level, section, student and attendance status |

## 10. Dashboard
- **Cards:** total students, present, absent and late today, today's attendance rate and the school-year rate.
- **Charts:** present vs. absent, monthly attendance trend, absences by class, attendance rate by grade level.
- **⚠ Attendance Alerts:** students whose unexcused absences reach the threshold (default 5).
- **Students with Frequent Absences:** the top 5 students by number of absences.

## 11. User Management (Administrator)
- **Users → + Add User:** username, full name, role and password.
- **Edit:** change the role, deactivate the account or reset the password.
- The **Role Access Matrix** on the Users page shows which roles can open each module.
- The system always keeps at least one active Administrator.
- **Settings:** alert threshold, low-rate warning, whether late days count as present, and school years (add a year or set the active one).

## 12. Backup and Recovery (Administrator)
- **Backup & Recovery → Create Backup Now** makes a backup and verifies it automatically.
- **Verify** checks that a backup file is complete and unchanged.
- **Download** saves a copy to your computer. Keep weekly copies off the server.
- **Restore:** select or upload a backup, type `RESTORE` and confirm. The current data is saved as a safety copy first.
- Full procedure and schedule: `Backup_and_Recovery.md`.

## 13. Troubleshooting
| Problem | Solution |
|---|---|
| "Access denied" page | Your role cannot use that module. Ask the administrator if you need access |
| "…has already been recorded" | Attendance for that date was saved earlier. Use **Edit** under Already Recorded |
| "…is not enrolled in…" | Enroll the student in the class first (Classes → class → Enroll Students) |
| "…is a weekend" / "…outside school year" | Choose a school day inside the active school year (the administrator sets this under Settings) |
| "Your session expired" | Refresh the page and submit the form again |
| Upload rejected | Use a PDF, PNG or JPG under 5 MB |
| Forgot password | Ask the administrator to reset it under Users → Edit |
| Dashboard shows "—" for today | No attendance has been recorded yet today |
