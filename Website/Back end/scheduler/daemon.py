"""
scheduler/daemon.py
Background daemon that checks active schedules every minute.

Every tick it:
  1. Queries the DB for schedules active RIGHT NOW (today + current time window)
  2. Starts a recognition worker for each newly-active room
  3. Stops workers for rooms whose class has ended

Workers are stub placeholders until Step 5 (recognition worker) is wired in.
"""

import threading
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

# room_id -> worker info dict
_active_workers: dict = {}
_lock = threading.Lock()

_scheduler = BackgroundScheduler(timezone="Asia/Phnom_Penh")


# ── Internal helpers ──────────────────────────────────────────────────────────

def _get_active_schedules(app):
    """Query DB directly for schedules active right now."""
    from postgreSQL.models import Schedule

    now      = datetime.now()
    today    = now.strftime("%A")   # "Monday", "Tuesday", …
    now_time = now.time()

    with app.app_context():
        rows = Schedule.query.filter_by(day_of_week=today).all()
        return [s for s in rows if s.start_time <= now_time <= s.end_time]


def _start_worker(schedule):
    """
    Spin up a recognition worker for this room/schedule.
    Step 5 will replace the print with an actual RTSP thread.
    """
    info = {
        "schedule_id": schedule.id,
        "room_id":     schedule.room_id,
        "room_name":   schedule.room.room_name,
        "rtsp_url":    schedule.room.rtsp_url,
        "year":        schedule.year,
        "section":     schedule.section,
        "subject":     schedule.subject.subject_name if schedule.subject else "?",
        "started_at":  datetime.now().isoformat(),
        "thread":      None,   # will hold the worker thread in Step 5
    }
    _active_workers[schedule.room_id] = info
    print(
        f"[Daemon] START  room={info['room_name']}  "
        f"year={info['year']} section={info['section']}  "
        f"subject={info['subject']}"
    )


def _stop_worker(room_id):
    """Stop the recognition worker for a room."""
    info = _active_workers.pop(room_id, None)
    if info:
        # Step 5: signal the thread to stop here
        print(f"[Daemon] STOP   room={info['room_name']}")


# ── Tick (runs every minute) ──────────────────────────────────────────────────

def _tick(app):
    try:
        active_schedules = _get_active_schedules(app)
        active_room_ids  = {s.room_id for s in active_schedules}

        with _lock:
            # Stop workers whose class has ended
            for room_id in list(_active_workers):
                if room_id not in active_room_ids:
                    _stop_worker(room_id)

            # Start workers for newly active classes
            for schedule in active_schedules:
                if schedule.room_id not in _active_workers:
                    _start_worker(schedule)

        if active_schedules:
            print(f"[Daemon] Active rooms: {[s.room.room_name for s in active_schedules]}")
        else:
            print("[Daemon] No active classes right now.")

    except Exception as e:
        print(f"[Daemon] tick error: {e}")


# ── Public API ────────────────────────────────────────────────────────────────

def init_scheduler(app):
    """
    Start the background scheduler.
    Call this once after the Flask app is created.
    """
    _scheduler.add_job(
        _tick,
        trigger="interval",
        minutes=1,
        args=[app],
        id="schedule_tick",
        replace_existing=True,
    )
    _scheduler.start()

    # Run once immediately so we don't wait a full minute on startup
    _tick(app)
    print("[OK] Scheduler daemon started (checking every 60 s)")


def shutdown_scheduler():
    """Gracefully stop the scheduler (called on app teardown)."""
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        print("[Daemon] Scheduler stopped")


def get_active_workers() -> dict:
    """Return a snapshot of currently running workers (for status endpoint)."""
    with _lock:
        return {
            room_id: {k: v for k, v in info.items() if k != "thread"}
            for room_id, info in _active_workers.items()
        }
