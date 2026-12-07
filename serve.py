"""Production server (Lab 33). Works on Windows and Linux.

    set APP_ENV=production        (Windows)   |   export APP_ENV=production   (Linux)
    python serve.py
"""
import os

os.environ.setdefault("APP_ENV", "production")

from waitress import serve  # noqa: E402

from app import create_app  # noqa: E402

app = create_app(os.environ["APP_ENV"])

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    print(f"School Attendance System running on http://{host}:{port}")
    serve(app, host=host, port=port, threads=8)
