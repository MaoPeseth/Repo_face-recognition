"""
core/sync_schedules.py
Syncs class schedules from cloud to edge device local cache.

On startup:
  1. Fetch today's schedules from /api/schedules/today
  2. Optionally fetch extra sessions from /api/schedules/today/with-extra-sessions
  3. Cache them locally in SQLite for offline fallback
  4. Resync every 30 minutes to pick up changes (new classes, cancellations)
"""

import threading
import time
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional

import requests

import config as cfg

_SYNC_INTERVAL = cfg.SCHEDULE_SYNC_INTERVAL
_DB_PATH = Path(__file__).parent.parent / "cached_schedules.db"


def _init_db() -> None:
    """Initialize local SQLite for schedule caching."""
    with sqlite3.connect(_DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schedules (
                schedule_id INTEGER PRIMARY KEY,
                room_id INTEGER NOT NULL,
                room_name TEXT,
                subject_code TEXT,
                subject_name TEXT,
                year INTEGER NOT NULL,
                section TEXT NOT NULL,
                day_of_week TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                semester INTEGER DEFAULT 1,
                academic_year TEXT,
                student_count INTEGER,
                synced_at TEXT DEFAULT (datetime('now', 'utc'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schedule_students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_id INTEGER NOT NULL,
                student_id TEXT NOT NULL,
                FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS extra_sessions (
                session_id INTEGER PRIMARY KEY,
                date TEXT NOT NULL,
                room_id INTEGER NOT NULL,
                room_name TEXT,
                subject_code TEXT,
                subject_name TEXT,
                year INTEGER,
                section TEXT,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                note TEXT,
                student_count INTEGER,
                synced_at TEXT DEFAULT (datetime('now', 'utc'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS extra_session_students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                student_id TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES extra_sessions(session_id)
            )
        """)
        conn.commit()


def _headers() -> Dict[str, str]:
    """Build request headers with API key if configured."""
    h: Dict = {"Content-Type": "application/json"}
    if cfg.API_KEY:
        h["X-API-Key"] = cfg.API_KEY
    return h


def fetch_today_schedules() -> Tuple[List[Dict[str, Any]], Optional[float]]:
    """
    GET /api/schedules/today from cloud.
    
    Returns:
        (schedules list, server_timestamp) or (None, None) on error
        
    Each schedule contains:
        {schedule_id, room_id, room_name, year, section, day_of_week,
         start_time, end_time, subject_code, subject_name, student_ids, student_count}
    """
    try:
        resp = requests.get(
            f"{cfg.FLASK_BASE_URL}/api/schedules/today",
            headers=_headers(),
            timeout=30
        )
        resp.raise_for_status()
        data = resp.json()
        
        if not data.get("success"):
            print(f"[Sync] Cloud error: {data.get('message')}")
            return None, None
        
        schedules = data.get("schedules", [])
        server_ts = data.get("timestamp", time.time())
        
        print(f"[Sync] Fetched {len(schedules)} schedules for today")
        return schedules, server_ts
    
    except Exception as e:
        print(f"[Sync] Cloud unreachable: {e}")
        return None, None


def fetch_extra_sessions() -> Tuple[List[Dict[str, Any]], Optional[float]]:
    """
    GET /api/schedules/today/with-extra-sessions from cloud.
    
    Returns:
        (extra_sessions list, server_timestamp) or (None, None) on error
    """
    try:
        resp = requests.get(
            f"{cfg.FLASK_BASE_URL}/api/schedules/today/with-extra-sessions",
            headers=_headers(),
            timeout=30
        )
        resp.raise_for_status()
        data = resp.json()
        
        if not data.get("success"):
            return None, None
        
        extra_sessions = data.get("extra_sessions", [])
        server_ts = data.get("timestamp", time.time())
        
        print(f"[Sync] Fetched {len(extra_sessions)} extra sessions for today")
        return extra_sessions, server_ts
    
    except Exception as e:
        print(f"[Sync] Extra sessions fetch failed: {e}")
        return None, None


def cache_schedules_locally(schedules: List[Dict[str, Any]]) -> int:
    """
    Save schedules to local SQLite cache.
    
    Args:
        schedules: List of schedule dicts
    
    Returns:
        Number of schedules cached
    """
    with sqlite3.connect(_DB_PATH) as conn:
        # Clear old cached schedules
        conn.execute("DELETE FROM schedules")
        conn.execute("DELETE FROM schedule_students")
        
        for schedule in schedules:
            schedule_id = schedule["schedule_id"]
            student_ids = schedule.get("student_ids", [])
            
            # Store schedule metadata
            conn.execute(
                """INSERT INTO schedules
                   (schedule_id, room_id, room_name, subject_code, subject_name,
                    year, section, day_of_week, start_time, end_time, student_count)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    schedule_id,
                    schedule.get("room_id"),
                    schedule.get("room_name"),
                    schedule.get("subject_code"),
                    schedule.get("subject_name"),
                    schedule.get("year"),
                    schedule.get("section"),
                    schedule.get("day_of_week"),
                    schedule.get("start_time"),
                    schedule.get("end_time"),
                    len(student_ids)
                )
            )
            
            # Store student IDs for this schedule
            for student_id in student_ids:
                conn.execute(
                    "INSERT INTO schedule_students (schedule_id, student_id) VALUES (?, ?)",
                    (schedule_id, student_id)
                )
        
        conn.commit()
        print(f"[Sync] Cached {len(schedules)} schedules locally")
        return len(schedules)


def cache_extra_sessions_locally(sessions: List[Dict[str, Any]]) -> int:
    """Save extra sessions to local SQLite cache."""
    with sqlite3.connect(_DB_PATH) as conn:
        conn.execute("DELETE FROM extra_sessions")
        conn.execute("DELETE FROM extra_session_students")
        
        for session in sessions:
            session_id = session["session_id"]
            student_ids = session.get("student_ids", [])
            
            conn.execute(
                """INSERT INTO extra_sessions
                   (session_id, date, room_id, room_name, subject_code, subject_name,
                    year, section, start_time, end_time, note, student_count)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    session_id,
                    session.get("date"),
                    session.get("room_id"),
                    session.get("room_name"),
                    session.get("subject_code"),
                    session.get("subject_name"),
                    session.get("year"),
                    session.get("section"),
                    session.get("start_time"),
                    session.get("end_time"),
                    session.get("note"),
                    len(student_ids)
                )
            )
            
            for student_id in student_ids:
                conn.execute(
                    "INSERT INTO extra_session_students (session_id, student_id) VALUES (?, ?)",
                    (session_id, student_id)
                )
        
        conn.commit()
        print(f"[Sync] Cached {len(sessions)} extra sessions locally")
        return len(sessions)


def get_cached_schedules() -> List[Dict[str, Any]]:
    """
    Retrieve schedules from local SQLite cache.
    Used if cloud is unreachable.
    
    Returns:
        List of schedule dicts (empty if cache is empty)
    """
    schedules = []
    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM schedules").fetchall()
        
        for row in rows:
            schedule_id = row["schedule_id"]
            students = conn.execute(
                "SELECT student_id FROM schedule_students WHERE schedule_id = ?",
                (schedule_id,)
            ).fetchall()
            student_ids = [s["student_id"] for s in students]
            
            schedules.append({
                "schedule_id": row["schedule_id"],
                "room_id": row["room_id"],
                "room_name": row["room_name"],
                "subject_code": row["subject_code"],
                "subject_name": row["subject_name"],
                "year": row["year"],
                "section": row["section"],
                "day_of_week": row["day_of_week"],
                "start_time": row["start_time"],
                "end_time": row["end_time"],
                "student_ids": student_ids,
                "student_count": len(student_ids),
            })
    
    if schedules:
        print(f"[Sync] Retrieved {len(schedules)} schedules from local cache")
    return schedules


class ScheduleSync:
    """
    Manage schedule synchronization with the cloud.
    
    Usage:
        sync = ScheduleSync()
        sync.start()        # Sync immediately + background thread
        ...
        sync.stop()         # Cleanup on shutdown
    """
    
    def __init__(self) -> None:
        _init_db()
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="ScheduleSync"
        )
        self._schedules: List[Dict[str, Any]] = []
        self._extra_sessions: List[Dict[str, Any]] = []
        self._last_sync_time: Optional[float] = None
    
    def start(self) -> None:
        """Start sync immediately + background thread."""
        self._sync_once()
        self._thread.start()
        print("[Sync] ScheduleSync started")
    
    def stop(self) -> None:
        """Stop background sync thread."""
        self._stop.set()
        print("[Sync] ScheduleSync stopped")
    
    def get_schedules(self) -> List[Dict[str, Any]]:
        """Get currently cached schedules."""
        return self._schedules
    
    def get_extra_sessions(self) -> List[Dict[str, Any]]:
        """Get currently cached extra sessions."""
        return self._extra_sessions
    
    def _sync_once(self) -> bool:
        """Fetch from cloud, cache locally. Returns True if successful."""
        # Try to fetch schedules
        schedules, server_ts = fetch_today_schedules()
        
        if schedules is None:
            # Cloud unreachable, use local cache
            schedules = get_cached_schedules()
            print(f"[Sync] Using {len(schedules)} schedules from local cache")
        else:
            # Cloud reachable, cache the results
            cache_schedules_locally(schedules)
            self._last_sync_time = server_ts
        
        extra_sessions = []
        if cfg.FETCH_EXTRA_SESSIONS:
            extra_sessions, _ = fetch_extra_sessions()
            if extra_sessions is not None:
                cache_extra_sessions_locally(extra_sessions)
            else:
                # Fall back to local cache
                extra_sessions = self._get_cached_extra_sessions()
        
        self._schedules = schedules or []
        self._extra_sessions = extra_sessions or []
        
        total = len(self._schedules) + len(self._extra_sessions)
        print(f"[Sync] Schedules available: {len(self._schedules)} regular + {len(self._extra_sessions)} extra")
        
        return schedules is not None
    
    def _run(self) -> None:
        """Background loop: resync every _SYNC_INTERVAL."""
        while not self._stop.wait(_SYNC_INTERVAL):
            self._sync_once()
    
    @staticmethod
    def _get_cached_extra_sessions() -> List[Dict[str, Any]]:
        """Helper to retrieve extra sessions from cache."""
        sessions = []
        with sqlite3.connect(_DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM extra_sessions").fetchall()
            for row in rows:
                session_id = row["session_id"]
                students = conn.execute(
                    "SELECT student_id FROM extra_session_students WHERE session_id = ?",
                    (session_id,)
                ).fetchall()
                student_ids = [s["student_id"] for s in students]
                sessions.append({
                    "session_id": row["session_id"],
                    "date": row["date"],
                    "room_id": row["room_id"],
                    "room_name": row["room_name"],
                    "subject_code": row["subject_code"],
                    "subject_name": row["subject_name"],
                    "year": row["year"],
                    "section": row["section"],
                    "start_time": row["start_time"],
                    "end_time": row["end_time"],
                    "note": row["note"],
                    "student_ids": student_ids,
                    "student_count": len(student_ids),
                })
        return sessions
