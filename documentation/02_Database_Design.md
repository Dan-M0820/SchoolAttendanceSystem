# Database Design (Lab 2)

The database is normalized to third normal form (3NF). Every table has a surrogate primary key.
Foreign keys link students, classes, attendance, absences and excuses. The SQL for PostgreSQL is in
`database/schema_postgresql.sql`. With SQLite, `flask --app app init-db` creates the same tables.

## Relationship diagram

```
SCHOOL_YEARS 1───* CLASSES *───1 USERS (adviser)
                      │
STUDENTS 1───* ENROLLMENTS *───1 CLASSES
    │
    └──1───* ATTENDANCE *───1 CLASSES          (unique: student + class + date)
                  │
                  └──1───0..1 ABSENCE_RECORDS  (created automatically when status = A or E)
                                   │
                                   └──1───* EXCUSES ───> USERS (submitted_by, reviewed_by)

ATTENDANCE_SETTINGS  (key/value rules: alert threshold, rate options)
```

## Tables

### students
| Field | Type | Description |
|---|---|---|
| student_id | INTEGER PK | Primary key |
| student_number | VARCHAR(20) UNIQUE | Unique student number (format YYYY-NNNN) |
| first_name / middle_name / last_name | VARCHAR(60) | Student name |
| gender | VARCHAR(10) | Male / Female |
| birth_date | DATE | Date of birth |
| contact_number | VARCHAR(20) | 11-digit mobile number (09XXXXXXXXX) |
| status | VARCHAR(10) | Active / Inactive |
| created_at | TIMESTAMP | Date the record was created |

### classes
| Field | Type | Description |
|---|---|---|
| class_id | INTEGER PK | Primary key |
| class_code | VARCHAR(20) UNIQUE | Class identifier |
| class_name | VARCHAR(100) | Name of the class |
| grade_level | VARCHAR(20) | Grade 1 to Grade 12 |
| section | VARCHAR(50) | Section |
| adviser_id | FK → users | Class adviser |
| school_year_id | FK → school_years | School year |

### school_years
`school_year_id` PK, `name` (e.g. 2026-2027) UNIQUE, `start_date`, `end_date`, `is_active` (only one active year at a time).

### enrollments
`enrollment_id` PK, `student_id` FK, `class_id` FK, `date_enrolled`, `status` (Enrolled / Dropped / Transferred).
UNIQUE(student_id, class_id). A student can be actively enrolled in only one class per school year.

### attendance
| Field | Type | Description |
|---|---|---|
| attendance_id | INTEGER PK | |
| student_id | FK → students | |
| class_id | FK → classes | |
| attendance_date | DATE (indexed) | School day |
| subject | VARCHAR(60) | Optional |
| period | VARCHAR(20) | Whole Day / Morning / Afternoon |
| status | CHAR(1) | P, A, L or E (CHECK constraint) |
| remarks | VARCHAR(255) | |
| recorded_by | FK → users | Teacher who recorded the entry |
| recorded_at / updated_at | TIMESTAMP | Audit times |

UNIQUE(student_id, class_id, attendance_date) prevents duplicate attendance at the database level.

### absence_records
`absence_id` PK, `attendance_id` FK UNIQUE, `student_id`, `class_id`, `absence_date`, `status` (Unexcused / Excused), `created_at`.

### excuses
`excuse_id` PK, `absence_id` FK, `student_id` FK, `reason`, `remarks`, `attachment`, `status` (Pending / Approved / Rejected),
`submitted_by`, `submitted_at`, `reviewed_by`, `reviewed_at`, `review_remarks`.

### users
`user_id` PK, `username` UNIQUE, `password_hash` (Werkzeug PBKDF2/scrypt; never plain text), `full_name`,
`role` (Administrator, Teacher, Adviser, Registrar, Principal), `is_active_user`, `last_login`, `created_at`.

### attendance_settings
`setting_id` PK, `key` UNIQUE, `value`, `description`.
Default keys: `alert_unexcused_threshold` = 5, `alert_rate_threshold` = 85, `late_counts_as_present` = 1.

## Normalization notes
- Student details are stored only in `students`. Attendance stores just `student_id`.
- Class labels such as "Grade 8 - Rizal" are built from `grade_level` and `section`, not stored twice.
- Totals (present, late, absent, attendance rate) are calculated with queries, not stored, so they always match the raw records.
