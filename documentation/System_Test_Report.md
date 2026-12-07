# System Test Report (Lab 28)

**Scope:** The whole School Attendance System, tested through the web interface.
**Automated tests:** `tests/test_system.py` (Lab 25 validation and Lab 28 system tests) · **Command:** `python -m pytest -v`
**Full suite on October 12, 2026:** 64 passed, 0 failed (≈36 s)

| Test area | ID | Test | Expected result | Result |
|---|---|---|---|---|
| Security | ST-01 | Each of the 5 roles opens all 18 main pages | 200 for allowed modules, 403 for all others, as in the access matrix | Pass (5 roles × 18 pages) |
| Navigation | ST-02 | Menu for Principal | Shows Dashboard and Reports only | Pass |
| Security | ST-03 | Open any page without logging in | Redirected to the login page | Pass |
| Security | ST-04 | Logout | Session ended; protected pages redirect | Pass |
| Security | ST-05 | Login with `?next=https://evil…` | No redirect to an external site | Pass |
| Error handling | ST-06 | Empty fields (student, login, excuse, user forms) | Clear messages; nothing saved | Pass |
| Database integrity | ST-07 | Submit the same attendance twice | "…has already been recorded" | Pass |
| Error handling | ST-08 | Invalid date (Feb 30) | "…is not a valid date" | Pass |
| Error handling | ST-09 | Record that does not exist | Friendly 404 page | Pass |
| Database integrity | ST-10 | Demote or deactivate the last administrator | Blocked | Pass |
| Report accuracy | ST-11 | CSV export of all 4 reports | Valid text/csv downloads | Pass |
| Security | ST-12 | Upload an .exe as an excuse attachment | Rejected (PDF/PNG/JPG only) | Pass |
| Performance | ST-13 | Dashboard, class report and absences with about 1,600 attendance rows | Each responds in under 2 seconds | Pass |

## Manual checks
| Area | Check | Result |
|---|---|---|
| Usability | Attendance sheet: every student defaults to P, a "Mark all as" button sets the whole class, color-coded P/A/L/E | Pass |
| Usability | Layout on a 1366×768 laptop and on a phone-width screen (sidebar moves above the content) | Pass |
| Report accuracy | Class report totals checked by hand against the student reports | Pass |
| Printing | Print / Save as PDF hides the menu, filters and buttons | Pass |
| Security | All forms carry CSRF tokens (CSRF is on in development and production) | Pass |
| Security | Passwords hashed; session cookies HttpOnly and SameSite=Lax in production | Pass |

**Conclusion:** The system meets its functional, security and performance requirements and is ready for user acceptance testing.

Tested by: ______________________  Date: ____________
