"""
core/poster.py
Non-blocking HTTP POSTs to the cloud Flask server.
Every attendance event is written to local SQLite first (offline safety),
then POSTed immediately.  A background retry loop resends anything that
failed every 60 seconds, ensuring no record is lost during cloud outages.
"""

import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

import config as cfg

_DB_PATH = Path(__file__).parent.parent / "pending_attendance.db"


def _init_db() -> None:
    with sqlite3.connect(_DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id  TEXT    NOT NULL,
                schedule_id INTEGER NOT NULL,
                status      TEXT    NOT NULL DEFAULT 'present',
                created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'utc')),
                attempts    INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.commit()


def _headers() -> dict:
    h: dict = {"Content-Type": "application/json"}
    if cfg.API_KEY:
        h["X-API-Key"] = cfg.API_KEY
    return h


class AttendancePoster:
    def __init__(self) -> None:
        _init_db()
        self._pool  = ThreadPoolExecutor(max_workers=4, thread_name_prefix="poster")
        self._stop  = threading.Event()
        self._retry = threading.Thread(
            target=self._retry_loop, daemon=True, name="PosterRetry"
        )
        self._retry.start()

    def post_attendance(self, student_id: str, schedule_id: int, status: str = "present") -> None:
        self._pool.submit(self._do_post, student_id, schedule_id, status)

    # ── internal ──────────────────────────────────────────────────────────────

    def _do_post(self, student_id: str, schedule_id: int, status: str) -> None:
        row_id = self._save_pending(student_id, schedule_id, status)
        if self._send(student_id, schedule_id, status):
            self._delete_pending(row_id)

    def _send(self, student_id: str, schedule_id: int, status: str) -> bool:
        try:
            resp = requests.post(
                f"{cfg.FLASK_BASE_URL}/api/attendance",
                json={"student_id": student_id, "schedule_id": schedule_id, "status": status},
                headers=_headers(),
                timeout=10,
            )
            data = resp.json()
            if data.get("success"):
                print(f"[Poster] {student_id} marked {status} (schedule {schedule_id})")
                return True
            print(f"[Poster] Server rejected {student_id}: {data.get('message')}")
            return False
        except requests.RequestException as e:
            print(f"[Poster] POST failed for {student_id}: {e}")
            return False

    def _save_pending(self, student_id: str, schedule_id: int, status: str) -> int:
        with sqlite3.connect(_DB_PATH) as conn:
            cur = conn.execute(
                "INSERT INTO pending (student_id, schedule_id, status) VALUES (?,?,?)",
                (student_id, schedule_id, status),
            )
            conn.commit()
            return cur.lastrowid

    def _delete_pending(self, row_id: int) -> None:
        with sqlite3.connect(_DB_PATH) as conn:
            conn.execute("DELETE FROM pending WHERE id=?", (row_id,))
            conn.commit()

    def _retry_loop(self) -> None:
        while not self._stop.wait(60):
            try:
                with sqlite3.connect(_DB_PATH) as conn:
                    rows = conn.execute(
                        "SELECT id, student_id, schedule_id, status FROM pending ORDER BY id LIMIT 50"
                    ).fetchall()
                for row_id, student_id, schedule_id, status in rows:
                    if self._send(student_id, schedule_id, status):
                        self._delete_pending(row_id)
                    else:
                        with sqlite3.connect(_DB_PATH) as conn:
                            conn.execute(
                                "UPDATE pending SET attempts=attempts+1 WHERE id=?", (row_id,)
                            )
                            conn.commit()
            except Exception as e:
                print(f"[Poster] Retry loop error: {e}")

    def shutdown(self) -> None:
        self._stop.set()
        self._pool.shutdown(wait=False)
