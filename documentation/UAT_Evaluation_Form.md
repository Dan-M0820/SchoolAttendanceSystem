# User Acceptance Testing (UAT) Evaluation Form (Lab 29)

**System:** School Attendance System    **Version:** 1.0    **Date:** ____________
**Venue:** ______________________    **Facilitator (student developer):** ______________________

## Participants
| Role | Name | Signature |
|---|---|---|
| Teacher | | |
| Class Adviser | | |
| Registrar | | |
| School Administrator | | |

## Instructions
Each participant logs in with an account for their role and performs the tasks below. Mark **Pass** if the actual
result matches the expected result. Otherwise, mark **Fail** and describe the problem in Remarks.

| # | Requirement | Performed by | Steps | Expected result | Result (Pass/Fail) | Remarks |
|---|---|---|---|---|---|---|
| 1 | Log in | All | Enter username and password → LOGIN | Dashboard opens; menu matches the role | | |
| 2 | Register student | Registrar | Students → + Add Student → fill in the form → SAVE | "Student … registered"; profile shown | | |
| 3 | Create class | Registrar | Classes → + Add Class → SAVE | Class created and listed | | |
| 4 | Enroll student | Registrar | Class → + Enroll Students → tick → ENROLL | Student appears on the roster | | |
| 5 | Record attendance | Teacher | Attendance → date and class → mark P/A/L/E → SAVE ATTENDANCE | Attendance saved; absences created for A | | |
| 6 | Prevent duplicate attendance | Teacher | Save the same class and date again | Already-recorded students listed separately; no duplicates | | |
| 7 | View absences | Teacher | Absences → filter by class or date | Correct absence list | | |
| 8 | Submit excuse | Teacher | Absence → Submit Excuse → reason → SUBMIT | Request saved as Pending | | |
| 9 | Approve excuse | Adviser | Excuses → Review → Approve | Status updated; attendance becomes Excused | | |
| 10 | Generate report | Adviser / Principal | Reports → Daily / Student / Class → Generate → Print / CSV | Correct, printable report | | |
| 11 | Dashboard | Principal | Open Dashboard | Correct statistics, charts and alerts | | |
| 12 | Manage users | Administrator | Users → + Add User | User can log in with the assigned role only | | |
| 13 | Backup | Administrator | Backup & Recovery → Create Backup Now → Verify | Backup created; integrity check passed | | |
| 14 | Log out | All | Logout | Returned to the login page | | |

## Overall evaluation (1 = Poor, 5 = Excellent)
| Criterion | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Meets school attendance requirements | | | | | |
| Ease of use | | | | | |
| Accuracy of reports | | | | | |
| Speed / responsiveness | | | | | |

Comments / requested changes:
____________________________________________________________________________
____________________________________________________________________________

**Decision:** ☐ Accepted  ☐ Accepted with minor changes  ☐ Not accepted

Approved by: ______________________________  Position: ____________________  Date: ____________
