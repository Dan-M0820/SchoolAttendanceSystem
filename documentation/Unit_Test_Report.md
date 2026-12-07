# Unit Test Report (Lab 26)

| Item | Detail |
|---|---|
| System | School Attendance System |
| Test file | `tests/test_unit.py` |
| Tool | pytest 9, Flask test client, in-memory SQLite (a fresh database for every test) |
| Command | `python -m pytest tests/test_unit.py -v` |
| Date executed | October 12, 2026 |
| Result | **44 test cases passed, 0 failed** (39 test IDs; UT-06 and UT-17 run with several inputs) |

| ID | Module | Test | Expected result | Result |
|---|---|---|---|---|
| UT-01 | Student | Add student through the registration form | Student saved with status Active | Pass |
| UT-02 | Student | Edit student | Changes saved | Pass |
| UT-03 | Student | Delete a student with no attendance | Record removed | Pass |
| UT-04 | Student | Delete a student who has attendance history | Record deactivated instead, history kept | Pass |
| UT-05 | Student | Duplicate student number | Rejected with a message | Pass |
| UT-06 | Student | Invalid student number ("", 26-1, 2026-01, abcd-efgh) | Validation error | Pass (4 inputs) |
| UT-07 | Student | Search by name | Only matching students listed | Pass |
| UT-08 | Class | Create class | Class saved; code converted to upper case | Pass |
| UT-09 | Class | Update class and assign adviser | Adviser saved | Pass |
| UT-10 | Class | Duplicate grade and section in the same school year | Rejected | Pass |
| UT-11 | Class | Enroll student | Student appears on the class roster | Pass |
| UT-12 | Attendance | Save attendance for a whole class | 4 records with the correct P/A/L statuses | Pass |
| UT-13 | Attendance | Duplicate attendance for the same student, date and class | "Attendance for Juan Dela Cruz on … has already been recorded." | Pass |
| UT-14 | Attendance | Inactive student | Blocked | Pass |
| UT-15 | Attendance | Student not enrolled in the class | Blocked | Pass |
| UT-16 | Attendance | No status selected | Blocked | Pass |
| UT-17 | Attendance | Invalid date (2026-13-45, text, future date) | Blocked | Pass (3 inputs) |
| UT-18 | Attendance | One invalid entry in a class sheet | Nothing saved (all-or-nothing) | Pass |
| UT-19 | Absence | Status A | Unexcused absence record created automatically | Pass |
| UT-20 | Absence | Status P or L | No absence record | Pass |
| UT-21 | Absence | Correct A to P | Absence record removed | Pass |
| UT-22 | Absence | Summary formula: 6 P, 2 L, 1 A, 1 E | 10 days, 2 absent, 1 excused, 1 unexcused, 80% rate | Pass |
| UT-23 | Excuse | Submit excuse | Status Pending | Pass |
| UT-24 | Excuse | Missing reason | Rejected | Pass |
| UT-25 | Excuse | Reason "Other" without remarks | Rejected | Pass |
| UT-26 | Excuse | Approve excuse | Attendance changes A → E; absence becomes Excused | Pass |
| UT-27 | Excuse | Reject without remarks / reject with remarks | Error / absence stays Unexcused | Pass |
| UT-28 | Excuse | Second excuse while one is pending | Rejected | Pass |
| UT-29 | Excuse | Review an excuse that was already reviewed | Rejected | Pass |
| UT-30 | Reports | Class report | Correct per-student counts and rates; most absences listed first | Pass |
| UT-31 | Reports | Rate with the late-counts-as-present option off | 8 P, 2 L → 80% | Pass |
| UT-32 | Dashboard | Today's statistics | Present 2, absent 1, late 1, rate 75% | Pass |
| UT-33 | Dashboard | Alert rule (5 unexcused absences) | Student listed with 5 unexcused absences | Pass |
| UT-34 | Login | Valid credentials | Redirected to the dashboard | Pass |
| UT-35 | Login | Wrong password | "Invalid username or password" (401) | Pass |
| UT-36 | Login | Deactivated account | Login refused (403) | Pass |
| UT-37 | Login | Password storage | Stored as a hash, not plain text | Pass |
| UT-38 | Backup | Back up, delete a record, restore | Record restored | Pass |
| UT-39 | Backup | Edited backup file | Checksum mismatch detected | Pass |

**Conclusion:** Every module works correctly on its own.

Tested by: ______________________  Checked by: ______________________  Date: ____________
