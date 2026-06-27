"""
routes/scheduling.py
CRUD for Rooms, Subjects, and Schedules.

Endpoints:
  Rooms:
    GET    /api/rooms              — list all rooms
    POST   /api/rooms              — create room
    PATCH  /api/rooms/<id>         — update room
    DELETE /api/rooms/<id>         — delete room

  Subjects:
    GET    /api/subjects           — list all subjects
    POST   /api/subjects           — create subject
    PATCH  /api/subjects/<id>      — update subject
    DELETE /api/subjects/<id>      — delete subject

  Schedules:
    GET    /api/schedules                    — list all schedules
    GET    /api/schedules/active             — schedules active right now (for daemon)
    GET    /api/schedules/active/by-camera   — active schedule for a given RTSP URL
    POST   /api/schedules                    — create schedule
    PATCH  /api/schedules/<id>     — update schedule
    DELETE /api/schedules/<id>     — delete schedule
"""

import os
import threading
from collections import deque
from datetime import datetime
from flask import Blueprint, request, jsonify
from extensions import db
from postgreSQL.models import Room, Subject, Schedule, ExtraSession

scheduling_bp = Blueprint("scheduling", __name__, url_prefix="/api")

# In-memory store: room_id → deque of last 10 detection events
# Each entry: {student_id, name, status, timestamp}
_det_lock  = threading.Lock()
_room_dets: dict = {}

DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}


# ═══════════════════════════════════════════════════════════
# ROOMS
# ═══════════════════════════════════════════════════════════

@scheduling_bp.route("/rooms", methods=["GET"])
def list_rooms():
    rooms = Room.query.order_by(Room.room_name).all()
    return jsonify(success=True, rooms=[r.to_dict() for r in rooms])


@scheduling_bp.route("/rooms", methods=["POST"])
def create_room():
    data = request.get_json(force=True) or {}
    room_name = (data.get("room_name") or "").strip()
    rtsp_url  = (data.get("rtsp_url")  or "").strip()

    if not room_name:
        return jsonify(success=False, message="room_name is required"), 400
    if not rtsp_url:
        return jsonify(success=False, message="rtsp_url is required"), 400
    if Room.query.filter_by(room_name=room_name).first():
        return jsonify(success=False, message=f"room '{room_name}' already exists"), 409

    room = Room(room_name=room_name, rtsp_url=rtsp_url)
    db.session.add(room)
    db.session.commit()
    return jsonify(success=True, message="room created", room=room.to_dict()), 201


@scheduling_bp.route("/rooms/<int:room_id>", methods=["PATCH"])
def update_room(room_id):
    room = db.session.get(Room, room_id)
    if not room:
        return jsonify(success=False, message="room not found"), 404

    data = request.get_json(force=True) or {}
    if "room_name" in data:
        room.room_name = data["room_name"].strip()
    if "rtsp_url" in data:
        room.rtsp_url = data["rtsp_url"].strip()
    if "is_active" in data:
        room.is_active = bool(data["is_active"])

    db.session.commit()
    return jsonify(success=True, message="room updated", room=room.to_dict())


@scheduling_bp.route("/rooms/<int:room_id>", methods=["DELETE"])
def delete_room(room_id):
    room = db.session.get(Room, room_id)
    if not room:
        return jsonify(success=False, message="room not found"), 404
    db.session.delete(room)
    db.session.commit()
    return jsonify(success=True, message=f"room '{room.room_name}' deleted")


# ═══════════════════════════════════════════════════════════
# SUBJECTS
# ═══════════════════════════════════════════════════════════

@scheduling_bp.route("/subjects", methods=["GET"])
def list_subjects():
    subjects = Subject.query.order_by(Subject.subject_code).all()
    return jsonify(success=True, subjects=[s.to_dict() for s in subjects])


@scheduling_bp.route("/subjects", methods=["POST"])
def create_subject():
    data         = request.get_json(force=True) or {}
    subject_code = (data.get("subject_code") or "").strip().upper()
    subject_name = (data.get("subject_name") or "").strip()

    if not subject_code:
        return jsonify(success=False, message="subject_code is required"), 400
    if not subject_name:
        return jsonify(success=False, message="subject_name is required"), 400
    if Subject.query.filter_by(subject_code=subject_code).first():
        return jsonify(success=False, message=f"subject '{subject_code}' already exists"), 409

    subject = Subject(subject_code=subject_code, subject_name=subject_name)
    db.session.add(subject)
    db.session.commit()
    return jsonify(success=True, message="subject created", subject=subject.to_dict()), 201


@scheduling_bp.route("/subjects/<int:subject_id>", methods=["PATCH"])
def update_subject(subject_id):
    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify(success=False, message="subject not found"), 404

    data = request.get_json(force=True) or {}
    if "subject_code" in data:
        subject.subject_code = data["subject_code"].strip().upper()
    if "subject_name" in data:
        subject.subject_name = data["subject_name"].strip()

    db.session.commit()
    return jsonify(success=True, message="subject updated", subject=subject.to_dict())


@scheduling_bp.route("/subjects/<int:subject_id>", methods=["DELETE"])
def delete_subject(subject_id):
    subject = db.session.get(Subject, subject_id)
    if not subject:
        return jsonify(success=False, message="subject not found"), 404
    db.session.delete(subject)
    db.session.commit()
    return jsonify(success=True, message=f"subject '{subject.subject_code}' deleted")


# ═══════════════════════════════════════════════════════════
# SCHEDULES
# ═══════════════════════════════════════════════════════════

@scheduling_bp.route("/schedules/active", methods=["GET"])
def active_schedules():
    """
    Return all schedules that are currently active (right now).
    Used by the scheduler daemon to know which cameras to run.
    """
    now        = datetime.now()
    today      = now.strftime("%A")        # e.g. "Monday"
    now_time   = now.time()

    schedules = Schedule.query.filter_by(day_of_week=today).all()
    active = [
        s.to_dict() for s in schedules
        if s.start_time <= now_time <= s.end_time
    ]
    return jsonify(success=True, active=active, count=len(active))


@scheduling_bp.route("/schedules/active/by-camera", methods=["GET"])
def active_schedule_by_camera():
    """
    GET /api/schedules/active/by-camera?rtsp_url=rtsp://...
    Used by the edge server to look up which schedule is running
    in a specific room right now, identified by its RTSP stream URL.
    """
    rtsp_url = (request.args.get("rtsp_url") or "").strip()
    if not rtsp_url:
        return jsonify(success=False, message="rtsp_url query param is required"), 400

    room = Room.query.filter_by(rtsp_url=rtsp_url).first()
    if not room:
        return jsonify(success=True, found=False,
                       message="No room with that RTSP URL")

    now      = datetime.now()
    today    = now.strftime("%A")
    now_time = now.time()

    schedule = (
        Schedule.query
        .filter(
            Schedule.room_id     == room.id,
            Schedule.day_of_week == today,
            Schedule.start_time  <= now_time,
            Schedule.end_time    >= now_time,
        )
        .first()
    )

    if not schedule:
        return jsonify(success=True, found=False,
                       room_name=room.room_name,
                       message="No active schedule right now")

    return jsonify(
        success=True,
        found=True,
        schedule_id=schedule.id,
        room_id=room.id,
        room_name=room.room_name,
        year=schedule.year,
        section=schedule.section,
        day_of_week=schedule.day_of_week,
        start_time=str(schedule.start_time),
        end_time=str(schedule.end_time),
        subject_code=schedule.subject.subject_code if schedule.subject else None,
        subject_name=schedule.subject.subject_name if schedule.subject else None,
        grace_minutes=int(os.getenv("LATE_GRACE_MINUTES", "15")),
    )


@scheduling_bp.route("/schedules", methods=["GET"])
def list_schedules():
    day = request.args.get("day")          # optional filter: ?day=Monday
    year = request.args.get("year")        # optional filter: ?year=1
    section = request.args.get("section")  # optional filter: ?section=A

    query = Schedule.query
    if day:
        query = query.filter_by(day_of_week=day)
    if year:
        query = query.filter_by(year=int(year))
    if section:
        query = query.filter_by(section=section.upper())

    schedules = query.order_by(Schedule.day_of_week, Schedule.start_time).all()
    return jsonify(success=True, schedules=[s.to_dict() for s in schedules])


@scheduling_bp.route("/schedules", methods=["POST"])
def create_schedule():
    data = request.get_json(force=True) or {}

    # Required fields
    room_id     = data.get("room_id")
    subject_id  = data.get("subject_id")
    year        = data.get("year")
    section     = (data.get("section") or "").strip().upper()
    day_of_week = (data.get("day_of_week") or "").strip().capitalize()
    start_time  = data.get("start_time")   # "07:00"
    end_time    = data.get("end_time")     # "09:00"

    # Optional fields
    lecturer_id   = data.get("lecturer_id")
    semester      = data.get("semester", 1)
    academic_year = data.get("academic_year", "2025-2026")

    # Validation
    errors = []
    if not room_id:       errors.append("room_id is required")
    if not subject_id:    errors.append("subject_id is required")
    if not year:          errors.append("year is required")
    if not section:       errors.append("section is required")
    if day_of_week not in DAYS:
        errors.append(f"day_of_week must be one of: {', '.join(sorted(DAYS))}")
    if not start_time:    errors.append("start_time is required (HH:MM)")
    if not end_time:      errors.append("end_time is required (HH:MM)")
    if errors:
        return jsonify(success=False, message="; ".join(errors)), 400

    if not db.session.get(Room, room_id):
        return jsonify(success=False, message="room not found"), 404
    if not db.session.get(Subject, subject_id):
        return jsonify(success=False, message="subject not found"), 404

    try:
        start = datetime.strptime(start_time, "%H:%M").time()
        end   = datetime.strptime(end_time,   "%H:%M").time()
    except ValueError:
        return jsonify(success=False, message="time must be in HH:MM format"), 400

    if start >= end:
        return jsonify(success=False, message="start_time must be before end_time"), 400

    schedule = Schedule(
        room_id       = room_id,
        subject_id    = subject_id,
        lecturer_id   = lecturer_id,
        year          = int(year),
        section       = section,
        day_of_week   = day_of_week,
        start_time    = start,
        end_time      = end,
        semester      = semester,
        academic_year = academic_year,
    )
    db.session.add(schedule)
    db.session.commit()
    return jsonify(success=True, message="schedule created", schedule=schedule.to_dict()), 201


@scheduling_bp.route("/schedules/<int:schedule_id>", methods=["GET"])
def get_schedule(schedule_id):
    """GET /api/schedules/<id> — used by edge server on startup for start_time."""
    schedule = db.session.get(Schedule, schedule_id)
    if not schedule:
        return jsonify(success=False, message="schedule not found"), 404
    return jsonify(success=True, schedule=schedule.to_dict())


@scheduling_bp.route("/schedules/<int:schedule_id>", methods=["PATCH"])
def update_schedule(schedule_id):
    schedule = db.session.get(Schedule, schedule_id)
    if not schedule:
        return jsonify(success=False, message="schedule not found"), 404

    data = request.get_json(force=True) or {}

    if "room_id" in data:
        if not db.session.get(Room, data["room_id"]):
            return jsonify(success=False, message="room not found"), 404
        schedule.room_id = data["room_id"]

    if "subject_id" in data:
        if not db.session.get(Subject, data["subject_id"]):
            return jsonify(success=False, message="subject not found"), 404
        schedule.subject_id = data["subject_id"]

    if "lecturer_id"   in data: schedule.lecturer_id   = data["lecturer_id"]
    if "year"          in data: schedule.year          = int(data["year"])
    if "section"       in data: schedule.section       = data["section"].strip().upper()
    if "day_of_week"   in data: schedule.day_of_week   = data["day_of_week"].strip().capitalize()
    if "semester"      in data: schedule.semester      = data["semester"]
    if "academic_year" in data: schedule.academic_year = data["academic_year"]

    if "start_time" in data:
        schedule.start_time = datetime.strptime(data["start_time"], "%H:%M").time()
    if "end_time" in data:
        schedule.end_time = datetime.strptime(data["end_time"], "%H:%M").time()

    if schedule.start_time >= schedule.end_time:
        return jsonify(success=False, message="start_time must be before end_time"), 400

    db.session.commit()
    return jsonify(success=True, message="schedule updated", schedule=schedule.to_dict())


@scheduling_bp.route("/schedules/<int:schedule_id>", methods=["DELETE"])
def delete_schedule(schedule_id):
    schedule = db.session.get(Schedule, schedule_id)
    if not schedule:
        return jsonify(success=False, message="schedule not found"), 404
    db.session.delete(schedule)
    db.session.commit()
    return jsonify(success=True, message=f"schedule #{schedule_id} deleted")


# ═══════════════════════════════════════════════════════════
# EXTRA / OVERRIDE SESSIONS
# ═══════════════════════════════════════════════════════════

@scheduling_bp.route("/extra-sessions", methods=["GET"])
def list_extra_sessions():
    """
    GET /api/extra-sessions?date=2026-04-28
    Returns all one-time extra sessions for a specific date.
    """
    date_str = request.args.get("date")
    if not date_str:
        return jsonify(success=False, message="date query param required (YYYY-MM-DD)"), 400
    try:
        from datetime import date as date_type
        target_date = date_type.fromisoformat(date_str)
    except ValueError:
        return jsonify(success=False, message="date must be YYYY-MM-DD"), 400

    sessions = ExtraSession.query.filter_by(date=target_date).order_by(ExtraSession.start_time).all()
    return jsonify(success=True, sessions=[s.to_dict() for s in sessions])


@scheduling_bp.route("/extra-sessions", methods=["POST"])
def create_extra_session():
    """
    POST /api/extra-sessions
    Book a one-time room use for a specific date.
    """
    data = request.get_json(force=True) or {}

    date_str   = (data.get("date")       or "").strip()
    room_id    = data.get("room_id")
    start_time = (data.get("start_time") or "").strip()
    end_time   = (data.get("end_time")   or "").strip()

    # Optional
    subject_id = data.get("subject_id")
    year       = data.get("year")
    section    = (data.get("section") or "").strip().upper() or None
    note       = (data.get("note")    or "").strip() or None
    created_by = data.get("created_by")

    errors = []
    if not date_str:   errors.append("date is required (YYYY-MM-DD)")
    if not room_id:    errors.append("room_id is required")
    if not start_time: errors.append("start_time is required (HH:MM)")
    if not end_time:   errors.append("end_time is required (HH:MM)")
    if errors:
        return jsonify(success=False, message="; ".join(errors)), 400

    try:
        from datetime import date as date_type
        target_date = date_type.fromisoformat(date_str)
    except ValueError:
        return jsonify(success=False, message="date must be YYYY-MM-DD"), 400

    if not db.session.get(Room, room_id):
        return jsonify(success=False, message="room not found"), 404

    try:
        start = datetime.strptime(start_time, "%H:%M").time()
        end   = datetime.strptime(end_time,   "%H:%M").time()
    except ValueError:
        return jsonify(success=False, message="time must be HH:MM"), 400

    if start >= end:
        return jsonify(success=False, message="start_time must be before end_time"), 400

    session = ExtraSession(
        date       = target_date,
        room_id    = room_id,
        subject_id = subject_id,
        year       = int(year) if year else None,
        section    = section,
        start_time = start,
        end_time   = end,
        note       = note,
        created_by = created_by,
    )
    db.session.add(session)
    db.session.commit()
    return jsonify(success=True, message="extra session created", session=session.to_dict()), 201


@scheduling_bp.route("/extra-sessions/<int:session_id>", methods=["DELETE"])
def delete_extra_session(session_id):
    session = db.session.get(ExtraSession, session_id)
    if not session:
        return jsonify(success=False, message="session not found"), 404
    db.session.delete(session)
    db.session.commit()
    return jsonify(success=True, message=f"extra session #{session_id} deleted")


# ═══════════════════════════════════════════════════════════
# LIVE DETECTION EVENTS  (edge → Flask → browser)
# ═══════════════════════════════════════════════════════════

@scheduling_bp.route("/rooms/<int:room_id>/detection", methods=["POST"])
def report_detection(room_id):
    """
    POST /api/rooms/<id>/detection
    Edge server calls this after recognising a student.
    Body: {student_id, name, status, timestamp?}
    Stores the event in-memory so monitor.html can poll it.
    """
    data = request.get_json(force=True) or {}
    entry = {
        "student_id": (data.get("student_id") or "").strip(),
        "name":       (data.get("name")       or "").strip(),
        "status":     (data.get("status")     or "present").strip(),
        "timestamp":  data.get("timestamp")   or datetime.now().isoformat(),
    }
    with _det_lock:
        if room_id not in _room_dets:
            _room_dets[room_id] = deque(maxlen=10)
        _room_dets[room_id].appendleft(entry)
    return jsonify(success=True)


@scheduling_bp.route("/rooms/<int:room_id>/latest_detection", methods=["GET"])
def latest_detection(room_id):
    """
    GET /api/rooms/<id>/latest_detection
    Browser polls this every 3 s to get recent detections for a room.
    Returns up to 5 most recent events.
    """
    with _det_lock:
        dets = list(_room_dets.get(room_id, []))
    return jsonify(success=True, detections=dets[:5])


# ═══════════════════════════════════════════════════════════
# EDGE DEVICE — SCHEDULE-BASED SYNCHRONIZATION ENDPOINTS
# ═══════════════════════════════════════════════════════════

@scheduling_bp.route("/schedules/today", methods=["GET"])
def schedules_today():
    """
    GET /api/schedules/today
    
    Called by edge device on startup to fetch all schedules for today
    with enrolled student IDs, organized by schedule.
    
    Response:
        {
            success: True,
            schedules: [
                {
                    schedule_id, room_id, room_name, subject_code, subject_name,
                    year, section, day_of_week, start_time, end_time,
                    student_ids[], student_count
                }, ...
            ],
            timestamp: float (server time for sync)
        }
    """
    from services.schedule_embedding_service import (
        get_today_schedules,
        get_server_timestamp
    )
    
    try:
        schedules = get_today_schedules()
        server_ts = get_server_timestamp()
        
        return jsonify(
            success=True,
            schedules=schedules,
            schedule_count=len(schedules),
            timestamp=server_ts["timestamp"]
        ), 200
    except Exception as e:
        print(f"[ERROR] /api/schedules/today failed: {e}")
        return jsonify(success=False, message=str(e)), 500


@scheduling_bp.route("/schedules/today/with-extra-sessions", methods=["GET"])
def schedules_today_with_extra():
    """
    GET /api/schedules/today/with-extra-sessions
    
    Like /schedules/today but also includes one-off sessions scheduled for today.
    Used if you need to handle makeup classes, ad-hoc lectures, etc.
    
    Response:
        {
            success: True,
            regular_schedules: [...],
            extra_sessions: [...],
            timestamp: float
        }
    """
    from services.schedule_embedding_service import (
        get_today_schedules,
        get_today_extra_sessions,
        get_server_timestamp
    )
    
    try:
        schedules = get_today_schedules()
        extra_sessions = get_today_extra_sessions()
        server_ts = get_server_timestamp()
        
        return jsonify(
            success=True,
            regular_schedules=schedules,
            extra_sessions=extra_sessions,
            schedule_count=len(schedules),
            extra_session_count=len(extra_sessions),
            timestamp=server_ts["timestamp"]
        ), 200
    except Exception as e:
        print(f"[ERROR] /api/schedules/today/with-extra-sessions failed: {e}")
        return jsonify(success=False, message=str(e)), 500


@scheduling_bp.route("/embeddings/for-schedule/<int:schedule_id>", methods=["GET"])
def embeddings_for_schedule(schedule_id):
    """
    GET /api/embeddings/for-schedule/<schedule_id>
    
    Called by edge device for each schedule to fetch only the students
    enrolled in that class (year + section match).
    
    Query params:
        ?student_ids=STU001,STU002,STU003  (optional: filter to specific students)
    
    Response:
        {
            success: True,
            schedule_id: int,
            embeddings: [
                {
                    key: "STU001",
                    student_id: "STU001",
                    name: "Piseth Mao",
                    embedding: "base64_encoded_512dim_vector"
                }, ...
            ],
            embedding_count: int,
            timestamp: float
        }
    """
    from services.schedule_embedding_service import (
        get_embeddings_for_schedule,
        get_server_timestamp
    )
    import base64
    
    schedule = db.session.get(Schedule, schedule_id)
    if not schedule:
        return jsonify(success=False, message=f"schedule {schedule_id} not found"), 404
    
    try:
        embeddings = get_embeddings_for_schedule(schedule_id)
        server_ts = get_server_timestamp()
        
        # Convert binary embeddings to base64 for JSON transmission
        for emb in embeddings:
            if isinstance(emb["embedding"], bytes):
                emb["embedding"] = base64.b64encode(emb["embedding"]).decode()
        
        return jsonify(
            success=True,
            schedule_id=schedule_id,
            embeddings=embeddings,
            embedding_count=len(embeddings),
            timestamp=server_ts["timestamp"]
        ), 200
    except Exception as e:
        print(f"[ERROR] /api/embeddings/for-schedule/{schedule_id} failed: {e}")
        return jsonify(success=False, message=str(e)), 500


@scheduling_bp.route("/server-time", methods=["GET"])
def server_time():
    """
    GET /api/server-time
    
    Called by edge device to synchronize its local clock with the server.
    Edge calculates: offset = server_time - local_time
    Edge uses this offset when recording attendance timestamps.
    
    Response:
        {
            success: True,
            timestamp: float (seconds since epoch),
            iso_format: string (for debugging)
        }
    """
    from services.schedule_embedding_service import get_server_timestamp
    from datetime import datetime
    
    ts = get_server_timestamp()
    
    return jsonify(
        success=True,
        timestamp=ts["timestamp"],
        iso_format=datetime.now().isoformat()
    ), 200
