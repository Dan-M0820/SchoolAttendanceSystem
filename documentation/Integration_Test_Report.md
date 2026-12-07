# Integration Test Report (Lab 27)

**Objective:** Check that the modules pass data to each other correctly.
**Test file:** `tests/test_integration.py` · **Command:** `python -m pytest tests/test_integration.py -v`
**Date executed:** October 12, 2026 · **Result:** 3 scenarios (20 checkpoints) passed, 0 failed

## Scenario IT-01: Complete attendance workflow (each step uses the web UI as the named role)

| Step | Action | Module(s) | Expected result | Result |
|---|---|---|---|---|
| 1 | Registrar registers student 2026-0005 Carlo Mendoza | Student | Student saved | Pass |
| 2 | Registrar assigns Carlo to Grade 8 - Rizal | Class / Enrollment | Carlo appears on the roster | Pass |
| 3 | Teacher opens the attendance sheet and records Carlo as Absent and the others as Present | Attendance | "Attendance saved for 5 student(s) … 1 absence record(s) created" | Pass |
| 4 | System creates the absence | Absence | Unexcused absence record exists and is listed in Absences | Pass |
| 5 | Teacher submits an excuse (Medical Appointment) | Excuse | Excuse saved as Pending | Pass |
| 6 | Adviser approves the excuse | Excuse approval | "…absence … is now Excused" | Pass |
| 7 | Attendance update | Attendance ↔ Excuse | Attendance status E; absence status Excused | Pass |
| 8 | Student and class reports | Reports | Carlo shows Absent 1, Excused 1, Unexcused 0, Rate 0.0% | Pass |
| 9 | Principal opens the dashboard | Dashboard | Chart data updated (4 present, 1 excused) | Pass |

## Scenario IT-02: Rejected excuse and attendance alert
| Step | Expected result | Result |
|---|---|---|
| Record Pedro Reyes Absent on 5 school days | 5 absence records | Pass |
| Submit an excuse, then the adviser rejects it with remarks | Absence stays Unexcused | Pass |
| Open the dashboard | "⚠ Attendance Alerts: Pedro Reyes, 5 Unexcused Absences" | Pass |

## Scenario IT-03: Initial data import (deployment)
| Step | Expected result | Result |
|---|---|---|
| Upload a CSV with 1 valid row, 1 duplicate and 1 invalid student number, with enrollment in G8-RIZAL | 1 imported and enrolled; rows 3 and 4 reported with reasons | Pass |

## Failed test cases
None in the final run. Problems found earlier in development are listed in `Bug_Tracking_Report.md`.

**Conclusion:** The modules work as one integrated system.

Tested by: ______________________  Date: ____________
