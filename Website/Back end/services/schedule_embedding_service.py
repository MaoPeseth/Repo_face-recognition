"""
services/schedule_embedding_service.py
Query schedules, students, and embeddings for edge device synchronization.

This service provides the foundation for schedule-based face recognition:
  - Get today's schedules with enrolled students
  - Get face embeddings filtered by schedule
  - Handle extra/one-off sessions
"""

from datetime import date as date_type
from extensions import db, get_redis
from postgreSQL.models import Schedule, Student, ExtraSession, FaceEmbedding
import numpy as np


def get_today_schedules():
    """
    Get all schedules for today, including enrolled student IDs.
    
    Returns:
        list[dict]: Each dict contains:
            {
                schedule_id, room_id, room_name, subject_code, subject_name,
                year, section, day_of_week, start_time, end_time,
                student_ids[], student_count
            }
    """
    from datetime import datetime
    
    today = date_type.today()
    day_name = today.strftime("%A")  # e.g., "Monday"
    
    schedules = Schedule.query.filter(
        Schedule.day_of_week == day_name
    ).all()
    
    result = []
    for schedule in schedules:
        # Find all students matching this schedule's year + section
        students = Student.query.filter(
            Student.year == schedule.year,
            Student.section == schedule.section
        ).all()
        
        student_ids = [s.student_id for s in students]
        
        result.append({
            "schedule_id": schedule.id,
            "room_id": schedule.room_id,
            "room_name": schedule.room.room_name if schedule.room else None,
            "subject_code": schedule.subject.subject_code if schedule.subject else None,
            "subject_name": schedule.subject.subject_name if schedule.subject else None,
            "year": schedule.year,
            "section": schedule.section,
            "day_of_week": schedule.day_of_week,
            "start_time": str(schedule.start_time),
            "end_time": str(schedule.end_time),
            "semester": schedule.semester,
            "academic_year": schedule.academic_year,
            "student_ids": student_ids,
            "student_count": len(student_ids),
        })
    
    return result


def get_today_extra_sessions():
    """
    Get all extra/one-off sessions for today.
    
    Returns:
        list[dict]: Each dict contains extra session details with student IDs
    """
    today = date_type.today()
    
    extra_sessions = ExtraSession.query.filter(
        ExtraSession.date == today
    ).all()
    
    result = []
    for session in extra_sessions:
        # If extra session specifies year+section, find matching students
        if session.year and session.section:
            students = Student.query.filter(
                Student.year == session.year,
                Student.section == session.section
            ).all()
            student_ids = [s.student_id for s in students]
        else:
            # No specific year/section — would need explicit enrollment
            student_ids = []
        
        result.append({
            "session_id": session.id,
            "date": str(session.date),
            "room_id": session.room_id,
            "room_name": session.room.room_name if session.room else None,
            "subject_code": session.subject.subject_code if session.subject else None,
            "subject_name": session.subject.subject_name if session.subject else None,
            "year": session.year,
            "section": session.section,
            "start_time": str(session.start_time),
            "end_time": str(session.end_time),
            "note": session.note,
            "student_ids": student_ids,
            "student_count": len(student_ids),
        })
    
    return result


def get_students_for_schedule(schedule_id):
    """
    Get all student IDs enrolled in a specific schedule.
    
    Args:
        schedule_id (int): Schedule ID
    
    Returns:
        list[str]: List of student IDs
    """
    schedule = db.session.get(Schedule, schedule_id)
    if not schedule:
        return []
    
    students = Student.query.filter(
        Student.year == schedule.year,
        Student.section == schedule.section
    ).all()
    
    return [s.student_id for s in students]


def get_embeddings_for_students(student_ids_list):
    """
    Retrieve face embeddings from PostgreSQL for a list of students.
    PostgreSQL is the master copy — avoids Redis key suffix confusion
    (person:TEE001:normal vs person:TEE001).

    Args:
        student_ids_list (list[str]): List of student IDs to retrieve

    Returns:
        list[dict]: Each dict contains {key, student_id, name, embedding (binary)}
    """
    if not student_ids_list:
        return []

    from postgreSQL.models import FaceEmbedding

    rows = FaceEmbedding.query.filter(
        FaceEmbedding.student_id.in_(student_ids_list)
    ).all()

    seen = set()
    embeddings = []
    for row in rows:
        if row.student_id not in seen:
            seen.add(row.student_id)
            embeddings.append({
                "key":        row.student_id,
                "student_id": row.student_id,
                "name":       row.name,
                "embedding":  row.embedding,
            })

    return embeddings


def get_embeddings_for_schedule(schedule_id):
    """
    Get all face embeddings for students in a specific schedule.
    
    This is the main endpoint called by edge device:
      GET /api/embeddings/for-schedule/{schedule_id}
    
    Args:
        schedule_id (int): Schedule ID
    
    Returns:
        list[dict]: Embeddings with student_id, name, embedding (binary)
    """
    student_ids = get_students_for_schedule(schedule_id)
    return get_embeddings_for_students(student_ids)


def get_schedule_with_embeddings(schedule_id):
    """
    Get complete schedule info + all student embeddings.
    
    Returns:
        dict: {
            schedule (dict with metadata),
            embeddings (list),
            student_count,
            embedding_count
        }
    """
    schedule = db.session.get(Schedule, schedule_id)
    if not schedule:
        return None
    
    student_ids = get_students_for_schedule(schedule_id)
    embeddings = get_embeddings_for_students(student_ids)
    
    return {
        "schedule_id": schedule.id,
        "room_id": schedule.room_id,
        "room_name": schedule.room.room_name if schedule.room else None,
        "subject_code": schedule.subject.subject_code if schedule.subject else None,
        "subject_name": schedule.subject.subject_name if schedule.subject else None,
        "year": schedule.year,
        "section": schedule.section,
        "day_of_week": schedule.day_of_week,
        "start_time": str(schedule.start_time),
        "end_time": str(schedule.end_time),
        "student_count": len(student_ids),
        "embedding_count": len(embeddings),
        "embeddings": embeddings,
    }


def get_server_timestamp():
    """
    Get current server timestamp for time sync with edge device.
    
    Returns:
        dict: {"timestamp": float (seconds since epoch), "success": True}
    """
    from datetime import datetime
    return {
        "timestamp": datetime.now().timestamp(),
        "success": True
    }
