# reports/

Report logic lives in `services/stats_service.py` and `controllers/reports.py`; the printable
layouts are in `views/reports/`. Every report has a **Download CSV** button and a
**Print / Save as PDF** button (uses the browser's print dialog with a print-only stylesheet).

`exports/` is a working folder for any CSV files you save from the system.
