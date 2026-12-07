# Bug Tracking and System Refinement (Lab 30)

Problems found during development and testing, and how each was fixed. B001, B002 and B004 are design
risks that were handled during development and are covered by tests. B003, B005, B006, B007 and B008 are actual
defects found during testing. Add any issues found during UAT starting at B009.

| Bug ID | Problem | Found in | Severity | Action | Status |
|---|---|---|---|---|---|
| B001 | Duplicate attendance could be saved for the same student, date and class | Unit testing (UT-13) | High | Added `validate_entry()` and a UNIQUE(student_id, class_id, attendance_date) database constraint | Fixed |
| B002 | Attendance rate counted late students as absent, which did not match the lab examples (Pedro: 80 P + 6 L of 100 days = 86%) | Unit testing (UT-22) | High | Corrected the formula: present days = P + L; added the `late_counts_as_present` setting | Fixed |
| B003 | Saving attendance built from relationships failed with "NOT NULL constraint failed: absence_records.student_id" | Integration (seed / IT-01) | High | `sync_absence()` flushes the session so foreign keys are assigned before the absence record is created | Fixed |
| B004 | Changing a record from Absent back to Present left an orphan absence record | Unit testing (UT-21) | Medium | Absence removed automatically when the status becomes P or L | Fixed |
| B005 | Demo data gave a randomly generated "Pedro Pascual" the high-absence pattern meant for Pedro Reyes | System testing (dashboard review) | Low | Pattern now keyed by student number instead of first name | Fixed |
| B006 | Class report always highlighted 5+ unexcused absences, even after the alert threshold changed in Settings | System testing | Low | Report now reads the threshold from `attendance_settings` | Fixed |
| B007 | Legacy `Query.get()` warnings in the test output | Unit testing | Low | Replaced with `db.session.get()` | Fixed |
| B008 | Running `seed` after `init-db` failed with "UNIQUE constraint failed: school_years.name" | Deployment test (fresh install from the zip) | High | `seed` now reuses the school year created by `init-db` | Fixed |

## Refinements made after testing
- The attendance sheet lists already-recorded students separately, each with an **Edit** button, so teachers fix
  mistakes instead of hitting the duplicate error.
- "Mark all as" buttons make recording a whole class faster.
- Deleting a student who has attendance history deactivates the record instead of deleting it, to protect reports.
- The system refuses to demote or deactivate the last active administrator.
- Restoring a backup automatically saves a safety copy of the current data first.

Prepared by: ______________________  Date: ____________
