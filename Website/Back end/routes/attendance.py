"""
routes/attendance.py
Attendance records — list, live feed, CSV export, edge recognition.

Endpoints:
  POST /api/attendance            — edge server sends {student_id, camera_id, …}; auto-finds schedule
  POST /api/attendance/recognize  — edge server sends embedding; Flask searches Redis + marks
  POST /api/attendance/mark       — direct mark (student_id already known)
  GET  /api/attendance            — records for a date, filtered by year+section or schedule_id
  GET  /api/attendance/live       — last N check-ins (for live feed panel)
  GET  /api/attendance/export     — download CSV
"""

import os
import numpy as np
from datetime import date as date_type, datetime, timedelta
from flask import Blueprint, request, jsonify, Response
from extensions import db
from postgreSQL.models import Attendance, Schedule, Student

LATE_GRACE_MINUTES = int(os.getenv("LATE_GRACE_MINUTES", "15"))

attendance_bp = Blueprint("attendance", __name__, url_prefix="/api")


def _determine_status(start_time) -> str:
    """'present' if now <= start_time + LATE_GRACE_MINUTES, else 'late'."""
    try:
        start_dt = datetime.combine(date_type.today(), start_time)
        cutoff   = start_dt + timedelta(minutes=LATE_GRACE_MINUTES)
        return "late" if datetime.now() > cutoff else "present"
    except Exception:
        return "present"


@attendance_bp.route("/attendance/recognize", methods=["POST"])
def recognize_and_mark():
    """
    Called by the edge server every time a real face is detected.
    Body: { "embedding": [512 floats], "schedule_id": int }

    Flask does:
      1. Redis HNSW search → find student
      2. Duplicate check (same student + schedule + today)
      3. Write Attendance row if new

    Returns:
      { success, student_id, name, status, already_marked, distance }
    """
    from redis_cache.redis_db import search_similar_faces

    data        = request.get_json(force=True) or {}
    emb_list    = data.get("embedding")
    schedule_id = data.get("schedule_id")

    if not emb_list or not schedule_id:
        return jsonify(success=False, message="embedding and schedule_id required"), 400

    threshold = float(os.getenv("SIMILARITY_THRESHOLD", "0.40"))
    emb       = np.array(emb_list, dtype=np.float32)

    matches = search_similar_faces(emb, threshold=threshold, limit=1)
    if not matches:
        return jsonify(success=False, message="unknown"), 200

    student_id = str(matches[0]["student_id"])
    name       = matches[0]["name"]
    distance   = float(matches[0]["distance"])

    schedule = db.session.get(Schedule, int(schedule_id))
    status   = _determine_status(schedule.start_time) if schedule else "present"

    today    = date_type.today()
    existing = Attendance.query.filter(
        Attendance.student_id  == student_id,
        Attendance.schedule_id == int(schedule_id),
        db.func.date(Attendance.check_in_time) == today,
    ).first()

    if existing:
        return jsonify(
            success=True, already_marked=True,
            student_id=student_id, name=name,
            status=existing.status, distance=distance,
        ), 200

    record = Attendance(
        student_id    = student_id,
        schedule_id   = int(schedule_id),
        status        = status,
        check_in_time = datetime.now(),
    )
    db.session.add(record)
    db.session.commit()

    return jsonify(
        success=True, already_marked=False,
        student_id=student_id, name=name,
        status=status, distance=distance,
    ), 201


@attendance_bp.route("/attendance/mark", methods=["POST"])
def mark_attendance():
    """
    POST /api/attendance/mark
    Body: {student_id, schedule_id, status}
    Returns 201 on new record, 200 if already marked today.
    """
    data        = request.get_json(force=True) or {}
    student_id  = (data.get("student_id") or "").strip()
    schedule_id = data.get("schedule_id")
    status      = (data.get("status") or "present").strip().lower()

    if not student_id:
        return jsonify(success=False, message="student_id is required"), 400
    if not schedule_id:
        return jsonify(success=False, message="schedule_id is required"), 400
    if status not in ("present", "late", "absent", "permission"):
        status = "present"

    if not db.session.get(Schedule, schedule_id):
        return jsonify(success=False, message="schedule not found"), 404

    today = date_type.today()
    existing = Attendance.query.filter(
        Attendance.student_id  == student_id,
        Attendance.schedule_id == schedule_id,
        db.func.date(Attendance.check_in_time) == today,
    ).first()

    if existing:
        return jsonify(success=True, message="already marked", attendance=existing.to_dict()), 200

    record = Attendance(
        student_id    = student_id,
        schedule_id   = int(schedule_id),
        status        = status,
        check_in_time = datetime.now(),
    )
    db.session.add(record)
    db.session.commit()
    return jsonify(success=True, message="attendance marked", attendance=record.to_dict()), 201


@attendance_bp.route("/attendance", methods=["POST"])
def edge_mark_attendance():
    """
    POST /api/attendance
    Called by the edge desktop app after it recognises a face locally.
    Body: { student_id, schedule_id, status, confidence, distance }

    Uses schedule_id from the request body (edge already knows which class).
    Falls back to auto-detection by time only if schedule_id is not provided.
    """
    data        = request.get_json(force=True) or {}
    student_id  = (data.get("student_id") or "").strip()
    confidence  = float(data.get("confidence", 0))
    distance    = float(data.get("distance", 1))

    if not student_id:
        return jsonify(success=False, message="student_id required"), 400

    now      = datetime.now()
    day_name = now.strftime("%A")
    t_now    = now.time()

    # Use schedule_id from edge if provided (preferred — edge knows exactly which class)
    schedule_id_from_edge = data.get("schedule_id")
    if schedule_id_from_edge:
        active_schedule = db.session.get(Schedule, int(schedule_id_from_edge))
        if not active_schedule:
            return jsonify(success=False, message=f"schedule {schedule_id_from_edge} not found"), 404
    else:
        # Fallback: auto-detect by current time
        active_schedule = (
            Schedule.query
            .filter(
                Schedule.day_of_week == day_name,
                Schedule.start_time  <= t_now,
                Schedule.end_time    >= t_now,
            )
            .first()
        )
        if not active_schedule:
            active_schedule = Schedule.query.first()
        if not active_schedule:
            return jsonify(
                success=False,
                message="No schedule found. Create a schedule first."
            ), 404

    schedule_id = active_schedule.id
    status      = _determine_status(active_schedule.start_time)
    today       = now.date()

    existing = Attendance.query.filter(
        Attendance.student_id  == student_id,
        Attendance.schedule_id == schedule_id,
        db.func.date(Attendance.check_in_time) == today,
    ).first()

    if existing:
        return jsonify(
            success=True, already_marked=True,
            student_id=student_id, status=existing.status,
            schedule_id=schedule_id, confidence=confidence,
        ), 200

    record = Attendance(
        student_id    = student_id,
        schedule_id   = schedule_id,
        status        = status,
        check_in_time = now,
    )
    db.session.add(record)
    db.session.commit()

    return jsonify(
        success=True, already_marked=False,
        student_id=student_id, status=status,
        schedule_id=schedule_id, confidence=confidence,
    ), 201


@attendance_bp.route("/attendance/<int:att_id>", methods=["PATCH"])
def update_attendance_status(att_id):
    """PATCH /api/attendance/<id> — override the status of an existing record."""
    data   = request.get_json(force=True) or {}
    status = (data.get("status") or "").strip().lower()

    if status not in ("present", "late", "absent", "permission"):
        return jsonify(success=False, message="invalid status"), 400

    record = db.session.get(Attendance, att_id)
    if not record:
        return jsonify(success=False, message="record not found"), 404

    record.status = status
    db.session.commit()
    return jsonify(success=True, attendance=record.to_dict())


@attendance_bp.route("/attendance/<int:att_id>", methods=["DELETE"])
def delete_attendance(att_id):
    """DELETE /api/attendance/<id> — remove an attendance record entirely."""
    record = db.session.get(Attendance, att_id)
    if not record:
        return jsonify(success=False, message="record not found"), 404

    db.session.delete(record)
    db.session.commit()
    return jsonify(success=True, message="record deleted")


@attendance_bp.route("/attendance/today/summary", methods=["GET"])
def today_summary():
    """
    GET /api/attendance/today/summary
    Used by dashboard stat cards.
    Returns present_count (all statuses), late_count, date, and recent feed.
    """
    today = date_type.today()

    records = (
        Attendance.query
        .filter(db.func.date(Attendance.check_in_time) == today)
        .order_by(Attendance.check_in_time.desc())
        .all()
    )

    present_count = sum(1 for r in records if r.status in ("present", "late"))
    late_count    = sum(1 for r in records if r.status == "late")

    student_ids = list({r.student_id for r in records[:20]})
    students    = {
        s.student_id: s
        for s in Student.query.filter(Student.student_id.in_(student_ids)).all()
    }

    recent = []
    for r in records[:20]:
        s = students.get(r.student_id)
        recent.append({
            "student_id": r.student_id,
            "name_en":    s.name_en if s else r.student_id,
            "status":     r.status,
            "timestamp":  str(r.check_in_time),
        })

    return jsonify(
        success=True,
        present_count=present_count,
        late_count=late_count,
        date=str(today),
        recent=recent,
    )


# ── live feed must come before the parameterless /attendance route ────────────
@attendance_bp.route("/attendance/live", methods=["GET"])
def live_attendance():
    """GET /api/attendance/live?limit=20 — newest check-ins first."""
    limit   = request.args.get("limit", 20, type=int)
    records = (
        Attendance.query
        .order_by(Attendance.check_in_time.desc())
        .limit(limit)
        .all()
    )

    student_ids = list({r.student_id for r in records})
    students    = {
        s.student_id: s
        for s in Student.query.filter(Student.student_id.in_(student_ids)).all()
    }

    feed = []
    for r in records:
        s     = students.get(r.student_id)
        sched = db.session.get(Schedule, r.schedule_id)
        feed.append({
            "id":          r.id,
            "student_id":  r.student_id,
            "name_en":     s.name_en if s else r.student_id,
            "picture_url": f"/api/students/{r.student_id}/photo" if s and s.picture else None,
            "status":      r.status,
            "timestamp":   str(r.check_in_time),
            "room_name":   sched.room.room_name if sched and sched.room else None,
        })

    return jsonify(success=True, feed=feed)


@attendance_bp.route("/attendance", methods=["GET"])
def list_attendance():
    """
    GET /api/attendance?date=YYYY-MM-DD&year=1&section=A
    GET /api/attendance?date=YYYY-MM-DD&schedule_id=5
    Returns attendance records + which schedules ran that day.
    """
    date_str    = request.args.get("date") or str(date_type.today())
    schedule_id = request.args.get("schedule_id", type=int)
    year        = request.args.get("year",         type=int)
    section     = (request.args.get("section") or "").strip().upper() or None

    try:
        target_date = date_type.fromisoformat(date_str)
    except ValueError:
        return jsonify(success=False, message="date must be YYYY-MM-DD"), 400

    day_name = target_date.strftime("%A")

    # ── resolve which schedules we care about ────────────────────────────────
    if schedule_id:
        scheds    = [db.session.get(Schedule, schedule_id)]
        sched_ids = [schedule_id]
    elif year:
        q = Schedule.query.filter_by(year=year, day_of_week=day_name)
        if section:
            q = q.filter_by(section=section)
        scheds    = q.all()
        sched_ids = [s.id for s in scheds]
    else:
        return jsonify(success=False, message="provide schedule_id or year"), 400

    sched_map = {s.id: s for s in scheds if s}

    if not sched_ids:
        return jsonify(success=True, attendance=[], schedules=[], count=0)

    # ── attendance records for those schedules on that date ──────────────────
    records = (
        Attendance.query
        .filter(
            Attendance.schedule_id.in_(sched_ids),
            db.func.date(Attendance.check_in_time) == target_date,
        )
        .order_by(Attendance.check_in_time)
        .all()
    )

    student_ids = list({r.student_id for r in records})
    students    = {
        s.student_id: s
        for s in Student.query.filter(Student.student_id.in_(student_ids)).all()
    }

    result = []
    for r in records:
        s     = students.get(r.student_id)
        sched = sched_map.get(r.schedule_id)
        result.append({
            "id":            r.id,
            "schedule_id":   r.schedule_id,
            "student_id":    r.student_id,
            "name_en":       s.name_en  if s     else r.student_id,
            "name_kh":       s.name_kh  if s     else None,
            "picture_url":   f"/api/students/{r.student_id}/photo" if s and s.picture else None,
            "check_in_time": str(r.check_in_time),
            "status":        r.status,
            "room_name":     sched.room.room_name      if sched and sched.room    else None,
            "subject_code":  sched.subject.subject_code if sched and sched.subject else None,
            "subject_name":  sched.subject.subject_name if sched and sched.subject else None,
        })

    sched_info = [
        {
            "id":           s.id,
            "subject_code": s.subject.subject_code if s.subject else None,
            "subject_name": s.subject.subject_name if s.subject else None,
            "room_name":    s.room.room_name        if s.room    else None,
            "start_time":   str(s.start_time),
            "end_time":     str(s.end_time),
            "section":      s.section,
            "year":         s.year,
        }
        for s in sched_map.values() if s
    ]

    return jsonify(success=True, attendance=result, schedules=sched_info, count=len(result))


@attendance_bp.route("/attendance/analytics", methods=["GET"])
def attendance_analytics():
    """
    GET /api/attendance/analytics?year=4&section=A&date_start=YYYY-MM-DD&date_end=YYYY-MM-DD

    Returns per-student attendance summary over a date range with warning flags.
    Total sessions = distinct dates where any attendance record exists for the class.
    """
    year    = request.args.get("year",    type=int)
    section = (request.args.get("section") or "").strip().upper() or None

    if not year or not section:
        return jsonify(success=False, message="year and section are required"), 400

    date_start_str = request.args.get("date_start")
    date_end_str   = request.args.get("date_end")
    try:
        start = date_type.fromisoformat(date_start_str) if date_start_str else date_type(date_type.today().year, 1, 1)
        end   = date_type.fromisoformat(date_end_str)   if date_end_str   else date_type.today()
    except ValueError:
        return jsonify(success=False, message="dates must be YYYY-MM-DD"), 400

    students = Student.query.filter(
        Student.year    == year,
        Student.section == section,
    ).order_by(Student.name_en).all()

    if not students:
        return jsonify(success=True, analytics=[], total_sessions=0,
                       date_start=str(start), date_end=str(end), year=year, section=section)

    student_ids = [s.student_id for s in students]

    records = (
        Attendance.query
        .filter(
            Attendance.student_id.in_(student_ids),
            db.func.date(Attendance.check_in_time) >= start,
            db.func.date(Attendance.check_in_time) <= end,
        )
        .all()
    )

    # Distinct class session dates = dates where any record exists for this group
    session_dates  = sorted({r.check_in_time.date() for r in records})
    total_sessions = len(session_dates)

    from collections import defaultdict
    by_student = defaultdict(list)
    for r in records:
        by_student[r.student_id].append(r)

    analytics = []
    for stu in students:
        recs       = by_student[stu.student_id]
        present    = sum(1 for r in recs if r.status == "present")
        late       = sum(1 for r in recs if r.status == "late")
        permission = sum(1 for r in recs if r.status == "permission")
        explicit_absent = sum(1 for r in recs if r.status == "absent")
        # sessions with no record at all count as absent
        attended_dates   = {r.check_in_time.date() for r in recs if r.status in ("present", "late", "permission")}
        virtual_absent   = sum(1 for d in session_dates if d not in attended_dates) - explicit_absent
        absent           = explicit_absent + max(0, virtual_absent)

        attended        = present + late
        attendance_rate = round(attended / total_sessions * 100, 1) if total_sessions else 0
        late_rate       = round(late    / attended      * 100, 1) if attended        else 0

        # Consecutive absences from the most recent session backwards
        consecutive_absent = 0
        for d in reversed(session_dates):
            if d not in attended_dates:
                consecutive_absent += 1
            else:
                break

        if   attendance_rate < 70 or absent >= 6 or consecutive_absent >= 3:
            warning = "critical"
        elif attendance_rate < 80 or absent >= 3 or late_rate > 30:
            warning = "warning"
        else:
            warning = "ok"

        analytics.append({
            "student_id":         stu.student_id,
            "name_en":            stu.name_en,
            "name_kh":            stu.name_kh,
            "picture_url":        f"/api/students/{stu.student_id}/photo" if stu.picture else None,
            "present":            present,
            "late":               late,
            "absent":             absent,
            "permission":         permission,
            "total_sessions":     total_sessions,
            "attendance_rate":    attendance_rate,
            "late_rate":          late_rate,
            "consecutive_absent": consecutive_absent,
            "warning":            warning,
        })

    # Sort: critical → warning → ok, then by attendance_rate ascending (worst first)
    order = {"critical": 0, "warning": 1, "ok": 2}
    analytics.sort(key=lambda x: (order[x["warning"]], x["attendance_rate"]))

    return jsonify(
        success        = True,
        analytics      = analytics,
        total_sessions = total_sessions,
        date_start     = str(start),
        date_end       = str(end),
        year           = year,
        section        = section,
    )


@attendance_bp.route("/attendance/export", methods=["GET"])
def export_attendance():
    """
    GET /api/attendance/export?date_start=YYYY-MM-DD&date_end=YYYY-MM-DD&year=1&section=A
    Downloads a formatted Excel file with colour-coded attendance status.
    """
    from io import BytesIO
    import openpyxl
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    date_start = request.args.get("date_start") or str(date_type.today())
    date_end   = request.args.get("date_end")   or str(date_type.today())
    year       = request.args.get("year",    type=int)
    section    = (request.args.get("section") or "").strip().upper() or None

    try:
        d_start = date_type.fromisoformat(date_start)
        d_end   = date_type.fromisoformat(date_end)
    except ValueError:
        return jsonify(success=False, message="dates must be YYYY-MM-DD"), 400

    q = Schedule.query
    if year:    q = q.filter_by(year=year)
    if section: q = q.filter_by(section=section)
    scheds    = q.all()
    sched_ids = [s.id for s in scheds]
    sched_map = {s.id: s for s in scheds}

    records = []
    if sched_ids:
        records = (
            Attendance.query
            .filter(
                Attendance.schedule_id.in_(sched_ids),
                db.func.date(Attendance.check_in_time) >= d_start,
                db.func.date(Attendance.check_in_time) <= d_end,
            )
            .order_by(Attendance.check_in_time)
            .all()
        )

    student_ids = list({r.student_id for r in records})
    students = {}
    if student_ids:
        students = {
            s.student_id: s
            for s in Student.query.filter(Student.student_id.in_(student_ids)).all()
        }

    # ── Workbook setup ────────────────────────────────────────────────────
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance"

    HEADERS    = ["Student ID", "Name (EN)", "Name (KH)", "Year", "Section",
                  "Subject", "Room", "Check-in Time", "Status"]
    COL_WIDTHS = [14, 22, 22, 8, 10, 22, 15, 22, 13]
    N = len(HEADERS)

    # ── Shared style pieces ───────────────────────────────────────────────
    thin   = Side(style="thin", color="D0D7DE")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    status_styles = {
        "present":    (PatternFill("solid", fgColor="D4EDDA"), Font(name="Calibri", size=10, color="155724", bold=True)),
        "late":       (PatternFill("solid", fgColor="FFF3CD"), Font(name="Calibri", size=10, color="856404", bold=True)),
        "absent":     (PatternFill("solid", fgColor="F8D7DA"), Font(name="Calibri", size=10, color="721C24", bold=True)),
        "permission": (PatternFill("solid", fgColor="D1ECF1"), Font(name="Calibri", size=10, color="0C5460", bold=True)),
    }
    fill_white = PatternFill("solid", fgColor="FFFFFF")
    fill_alt   = PatternFill("solid", fgColor="F6F8FA")
    font_data  = Font(name="Calibri", size=10)
    align_mid  = Alignment(vertical="center")
    align_ctr  = Alignment(horizontal="center", vertical="center")

    # ── Row 1: Report title ───────────────────────────────────────────────
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=N)
    c = ws.cell(row=1, column=1, value="FACETRACK — ATTENDANCE REPORT")
    c.font      = Font(name="Calibri", bold=True, size=15, color="FFFFFF")
    c.fill      = PatternFill("solid", fgColor="1E3A5F")
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 34

    # ── Row 2: Filter summary ─────────────────────────────────────────────
    parts = [f"Date: {date_start} → {date_end}"]
    if year:    parts.append(f"Year {year}")
    if section: parts.append(f"Section {section}")
    parts.append(f"Records: {len(records)}")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=N)
    c = ws.cell(row=2, column=1, value="   " + "   |   ".join(parts))
    c.font      = Font(name="Calibri", size=10, color="424A54")
    c.fill      = PatternFill("solid", fgColor="EEF2F7")
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 20

    # ── Row 3: Spacer ─────────────────────────────────────────────────────
    ws.row_dimensions[3].height = 5

    # ── Row 4: Column headers ─────────────────────────────────────────────
    for col, header in enumerate(HEADERS, 1):
        c = ws.cell(row=4, column=col, value=header)
        c.font      = Font(name="Calibri", bold=True, size=11, color="FFFFFF")
        c.fill      = PatternFill("solid", fgColor="2E5FA3")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border    = border
    ws.row_dimensions[4].height = 28

    # ── Data rows ─────────────────────────────────────────────────────────
    for i, r in enumerate(records):
        row_num = i + 5
        s     = students.get(r.student_id)
        sched = sched_map.get(r.schedule_id)
        status_key = (r.status or "").lower()

        if status_key in status_styles:
            row_fill, status_font = status_styles[status_key]
        else:
            row_fill   = fill_white if i % 2 == 0 else fill_alt
            status_font = font_data

        row_values = [
            r.student_id,
            (s.name_en if s else "") or "",
            (s.name_kh if s else "") or "",
            str(s.year    if s and s.year    else ""),
            str(s.section if s and s.section else ""),
            (sched.subject.subject_code if sched and sched.subject else "") or "",
            (sched.room.room_name       if sched and sched.room    else "") or "",
            str(r.check_in_time),
            (r.status or "").capitalize(),
        ]

        for col, value in enumerate(row_values, 1):
            c = ws.cell(row=row_num, column=col, value=value)
            c.fill      = row_fill
            c.font      = status_font if col == N else font_data
            c.alignment = align_ctr  if col == N else align_mid
            c.border    = border
        ws.row_dimensions[row_num].height = 18

    # ── Column widths + freeze ────────────────────────────────────────────
    for col, width in enumerate(COL_WIDTHS, 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A5"

    # ── Legend sheet ──────────────────────────────────────────────────────
    wl = wb.create_sheet("Legend")
    legend = [
        ("Status",     "Meaning",                        "1E3A5F", "FFFFFF"),
        ("Present",    "Arrived on time",                "D4EDDA", "155724"),
        ("Late",       "Arrived after grace period",     "FFF3CD", "856404"),
        ("Absent",     "Did not attend",                 "F8D7DA", "721C24"),
        ("Permission", "Approved absence",               "D1ECF1", "0C5460"),
    ]
    for row_i, (status, meaning, bg, fg) in enumerate(legend, 1):
        for col_i, val in enumerate([status, meaning], 1):
            c = wl.cell(row=row_i, column=col_i, value=val)
            c.fill      = PatternFill("solid", fgColor=bg)
            c.font      = Font(name="Calibri", bold=(row_i == 1), size=10, color=fg)
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border    = border
        wl.row_dimensions[row_i].height = 22
    wl.column_dimensions["A"].width = 16
    wl.column_dimensions["B"].width = 30

    # ── Stream response ───────────────────────────────────────────────────
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"attendance_{date_start}_to_{date_end}.xlsx"
    return Response(
        output.read(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
