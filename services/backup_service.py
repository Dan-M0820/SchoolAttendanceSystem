"""Database backup and recovery (Lab 31).

Backups are portable JSON files that work for both SQLite and PostgreSQL:

    {
      "meta":  {"created_at", "database", "tables": {name: row_count}, "checksum"},
      "data":  {table_name: [ {column: value, ...}, ... ]}
    }

The checksum is a SHA-256 of the "data" section, so a damaged or edited file
is detected before anything is restored.
"""
import hashlib
import json
import os
from datetime import date, datetime

from flask import current_app
from sqlalchemy import Date, DateTime, text

from extensions import db

# Parent tables first so foreign keys are satisfied on restore
TABLE_ORDER = ["school_years", "users", "students", "classes", "enrollments", "attendance",
               "absence_records", "excuses", "attendance_settings"]


class BackupError(Exception):
    pass


def _tables():
    meta = db.metadata
    return [meta.tables[name] for name in TABLE_ORDER]


def _serialize(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _checksum(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def create_backup(folder=None, label=None):
    folder = folder or current_app.config["BACKUP_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    data = {}
    for table in _tables():
        rows = db.session.execute(table.select().order_by(*table.primary_key.columns)).mappings().all()
        data[table.name] = [{k: _serialize(v) for k, v in row.items()} for row in rows]
    payload = {
        "meta": {
            "system": "School Attendance System",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "database": db.engine.dialect.name,
            "tables": {name: len(rows) for name, rows in data.items()},
            "checksum": _checksum(data),
        },
        "data": data,
    }
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{label}" if label else ""
    path = os.path.join(folder, f"attendance_backup_{stamp}{suffix}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    return path


def verify_backup(path):
    """Check that the file is readable and its checksum matches (backup integrity test)."""
    try:
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise BackupError(f"Backup file cannot be read: {exc}")
    meta, data = payload.get("meta", {}), payload.get("data")
    if not isinstance(data, dict) or set(data) != set(TABLE_ORDER):
        raise BackupError("Backup file is missing one or more tables.")
    if meta.get("checksum") != _checksum(data):
        raise BackupError("Checksum mismatch - the backup file is damaged or was modified.")
    for name, count in meta.get("tables", {}).items():
        if len(data.get(name, [])) != count:
            raise BackupError(f"Row count mismatch in table {name}.")
    return payload


def _deserialize(table, row):
    out = {}
    for col in table.columns:
        if col.name not in row:
            continue
        value = row[col.name]
        if value is not None and isinstance(col.type, DateTime):
            value = datetime.fromisoformat(value)
        elif value is not None and isinstance(col.type, Date):
            value = date.fromisoformat(value)
        out[col.name] = value
    return out


def restore_backup(path):
    """Replace all data with the contents of a verified backup file."""
    payload = verify_backup(path)
    data = payload["data"]
    tables = _tables()
    try:
        for table in reversed(tables):
            db.session.execute(table.delete())
        for table in tables:
            rows = [_deserialize(table, r) for r in data[table.name]]
            if rows:
                db.session.execute(table.insert(), rows)
        db.session.commit()
    except Exception as exc:  # roll back so the database is never left half-restored
        db.session.rollback()
        raise BackupError(f"Restore failed and was rolled back: {exc}")

    if db.engine.dialect.name == "postgresql":
        for table in tables:
            pk = list(table.primary_key.columns)[0].name
            db.session.execute(text(
                f"SELECT setval(pg_get_serial_sequence('{table.name}', '{pk}'), "
                f"COALESCE((SELECT MAX({pk}) FROM {table.name}), 0) + 1, false)"))
        db.session.commit()
    return payload["meta"]


def list_backups(folder=None):
    folder = folder or current_app.config["BACKUP_FOLDER"]
    if not os.path.isdir(folder):
        return []
    items = []
    for name in sorted(os.listdir(folder), reverse=True):
        if name.endswith(".json"):
            path = os.path.join(folder, name)
            items.append({"name": name, "size_kb": round(os.path.getsize(path) / 1024, 1),
                          "modified": datetime.fromtimestamp(os.path.getmtime(path))})
    return items


def prune_backups(keep=30, folder=None):
    """Keep only the newest `keep` backups (used by the scheduled backup)."""
    folder = folder or current_app.config["BACKUP_FOLDER"]
    removed = []
    for item in list_backups(folder)[keep:]:
        os.remove(os.path.join(folder, item["name"]))
        removed.append(item["name"])
    return removed
