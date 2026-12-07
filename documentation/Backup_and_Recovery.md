# Backup and Recovery Procedure (Lab 31)

## 1. What a backup contains
Each backup is a JSON file in `database/backups/` named `attendance_backup_YYYYMMDD_HHMMSS.json`. It holds:
- every row of all 9 tables (users, school years, students, classes, enrollments, attendance, absences, excuses, settings)
- the row count for each table
- a **SHA-256 checksum** of the data, used to detect damaged or edited files

The same file works for SQLite and PostgreSQL, so a backup can also move data between them.
Excuse attachments are files in `uploads/`. Copy that folder together with the backups.

## 2. Create a backup
**From the system:** log in as Administrator → **Backup & Recovery** → **Create Backup Now**. The file is verified as soon as it is created.

**From the command line:**
```bat
flask --app app backup            :: creates, verifies, and keeps the newest 30 backups
flask --app app backup --keep 60
```

## 3. Test backup integrity
- In the system, click **Verify** next to a backup. The check reads the file, compares each table's row count and recalculates the checksum.
- Automated tests UT-38 (backup → delete → restore) and UT-39 (an edited file is detected) prove the procedure works.

## 4. Restore the database
1. Tell users the system will be unavailable for a few minutes.
2. **Backup & Recovery** → select a backup from the server (or upload a .json file) → type `RESTORE` → **Restore**.
   From the command line: `flask --app app restore database\backups\attendance_backup_20261012_170000.json`
3. Before restoring, the system verifies the file and saves the current data as `…_before_restore.json`.
   If anything fails, the restore is rolled back and the database is left unchanged.
4. Log in again and check the dashboard totals.

## 5. Backup schedule
| Backup | When | Kept | Where |
|---|---|---|---|
| Daily automatic | 6:00 PM, school days | 30 most recent | `database/backups/` on the server |
| Weekly copy | Friday after classes | 12 weeks | External drive or cloud folder (with `uploads/`) |
| Before changes | Before an update, import or restore | Until the next end-of-term backup | `database/backups/` |
| End of term | Last school day of each quarter | Permanently | External drive, stored off-site |

**Windows Task Scheduler (daily):**
- Program: `C:\SchoolAttendanceSystem\.venv\Scripts\flask.exe`
- Arguments: `--app app backup --keep 30`
- Start in: `C:\SchoolAttendanceSystem`
- Trigger: Daily at 6:00 PM

**Linux cron:**
```
0 18 * * 1-5 cd /opt/SchoolAttendanceSystem && .venv/bin/flask --app app backup --keep 30 >> backup.log 2>&1
```

## 6. PostgreSQL native backup (optional, in addition to the above)
```bash
pg_dump -U attendance_user -F c -d school_attendance -f school_attendance_2026-10-12.dump
pg_restore -U attendance_user -d school_attendance --clean school_attendance_2026-10-12.dump
```

## 7. Responsibilities
- **Administrator:** checks once a week that new backups exist and verifies one of them; keeps the weekly and end-of-term copies.
- **Principal:** keeps custody of the end-of-term copies.
