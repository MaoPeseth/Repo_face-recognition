"""
routes/students.py
Student CRUD — stores actual image bytes in PostgreSQL (LargeBinary).

Endpoints:
  POST   /api/students              — create student
  GET    /api/students              — list all (paginated)
  GET    /api/students/<id>         — get single student
  GET    /api/students/<id>/photo   — serve the student's photo
  PATCH  /api/students/<id>         — update fields + optional new photo
  DELETE /api/students/<id>         — delete student + face embedding

Field names match Student model:
  student_id, name_en, name_kh, year, contact, picture, picture_mime
"""

import os
from flask import Blueprint, request, jsonify, current_app, Response
from extensions import db
from postgreSQL.models import FaceEmbedding, Student, Attendance

students_bp = Blueprint("students", __name__, url_prefix="/api")

ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB


# ── Helper: serialize student to dict ────────────────────────────────────────
def _student_dict(s: Student) -> dict:
    """
    Serialize student to JSON-safe dict.
    picture field returns the URL to fetch the photo, not the raw bytes.
    Checks PostgreSQL first because Redis is only a rebuildable cache.
    """
    face_registered = bool(s.face_registered)
    try:
        face_registered = face_registered or bool(
            FaceEmbedding.query.filter_by(student_id=s.student_id).first()
        )
    except Exception:
        pass

    return {
        "student_id":      s.student_id,
        "name_en":         s.name_en,
        "name_kh":         s.name_kh,
        "year":            s.year,
        "section":         s.section,
        "contact":         s.contact,
        "picture":         f"/api/students/{s.student_id}/photo" if s.picture else None,
        "picture_mime":    s.picture_mime,
        "created_at":      str(s.created_at) if s.created_at else None,
        "face_registered": face_registered,
    }


# ── GET /api/students/<id>/photo ─────────────────────────────────────────────
@students_bp.route("/students/<student_id>/photo")
def student_photo(student_id):
    """
    Serve the student's profile photo directly from PostgreSQL bytes.
    Browser can use this URL in <img src="/api/students/STU-001/photo">
    """
    student = Student.query.filter_by(student_id=student_id).first()

    if not student or not student.picture:
        # Return a transparent 1x1 PNG as placeholder
        return Response(
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
            b'\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
            b'\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01'
            b'\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82',
            mimetype='image/png'
        )

    return Response(
        student.picture,
        mimetype=student.picture_mime or 'image/jpeg',
        headers={
            # Cache photo in browser for 1 day
            'Cache-Control': 'public, max-age=86400',
            'Content-Length': str(len(student.picture))
        }
    )


# ── POST /api/students ───────────────────────────────────────────────────────
@students_bp.route("/students", methods=["POST"])
def create_student():
    """
    Create a new student.
    Accepts multipart/form-data (with optional picture file) or JSON.
    """
    try:
        if request.content_type and "multipart/form-data" in request.content_type:
            student_id = request.form.get("student_id", "").strip()
            name_en    = request.form.get("name_en",    "").strip()
            name_kh    = request.form.get("name_kh",    "").strip() or None
            year_raw   = request.form.get("year",       "").strip()
            section    = request.form.get("section",    "").strip() or None
            contact    = request.form.get("contact",    "").strip() or None
            pic_file   = request.files.get("picture")
        else:
            data       = request.get_json(force=True)
            student_id = data.get("student_id", "").strip()
            name_en    = data.get("name_en",    "").strip()
            name_kh    = data.get("name_kh",    None)
            year_raw   = str(data.get("year",   "") or "")
            section    = data.get("section",    None)
            contact    = data.get("contact",    None)
            pic_file   = None

        # Validation
        if not student_id:
            return jsonify(success=False, message="student_id is required"), 400
        if not name_en:
            return jsonify(success=False, message="name_en is required"), 400

        year = None
        if year_raw:
            try:
                year = int(year_raw)
            except ValueError:
                return jsonify(success=False, message="year must be a number"), 400

        if Student.query.filter_by(student_id=student_id).first():
            return jsonify(
                success=False,
                message=f"student ID '{student_id}' already exists"
            ), 409

        # Read picture bytes
        picture_bytes = None
        picture_mime  = None
        if pic_file and pic_file.filename:
            mime = pic_file.mimetype or 'image/jpeg'
            if mime not in ALLOWED_MIMES:
                return jsonify(
                    success=False,
                    message="invalid image format — use jpeg, png, or webp"
                ), 400
            picture_bytes = pic_file.read()
            if len(picture_bytes) > MAX_FILE_BYTES:
                return jsonify(
                    success=False,
                    message="image too large — max 10 MB"
                ), 400
            picture_mime = mime

        # Save to PostgreSQL
        student = Student(
            student_id   = student_id,
            name_en      = name_en,
            name_kh      = name_kh,
            year         = year,
            section      = section,
            contact      = contact,
            picture      = picture_bytes,
            picture_mime = picture_mime
        )
        db.session.add(student)
        db.session.commit()

        return jsonify(
            success = True,
            message = f"student '{name_en}' registered successfully",
            student = _student_dict(student)
        ), 201

    except Exception as e:
        db.session.rollback()
        import traceback; traceback.print_exc()
        return jsonify(success=False, message=f"server error: {str(e)}"), 500


# ── GET /api/students ────────────────────────────────────────────────────────
@students_bp.route("/students", methods=["GET"])
def list_students():
    """
    Return all students paginated.
    NOTE: picture bytes are NOT included in list — use /photo endpoint instead.
    """
    try:
        page     = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 200, type=int)

        # Exclude picture bytes from list query for performance
        pagination = Student.query.order_by(
            Student.created_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)

        return jsonify(
            success  = True,
            total    = pagination.total,
            page     = page,
            pages    = pagination.pages,
            students = [_student_dict(s) for s in pagination.items]
        )
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify(success=False, message=str(e)), 500


# ── GET /api/students/<id> ───────────────────────────────────────────────────
@students_bp.route("/students/<student_id>", methods=["GET"])
def get_student(student_id):
    student = Student.query.filter_by(student_id=student_id).first()
    if not student:
        return jsonify(success=False, message="student not found"), 404
    return jsonify(success=True, student=_student_dict(student))


# ── PATCH /api/students/<id> ─────────────────────────────────────────────────
@students_bp.route("/students/<student_id>", methods=["PATCH"])
def update_student(student_id):
    """
    Partial update — only updates fields that are sent.
    Accepts multipart/form-data (supports picture upload) or JSON.
    """
    try:
        student = Student.query.filter_by(student_id=student_id).first()
        if not student:
            return jsonify(success=False, message="student not found"), 404

        if request.content_type and "multipart/form-data" in request.content_type:
            form     = request.form
            pic_file = request.files.get("picture")
        else:
            form     = request.get_json(force=True) or {}
            pic_file = None

        if "name_en" in form:
            val = form.get("name_en", "").strip()
            if not val:
                return jsonify(success=False, message="name_en cannot be empty"), 400
            student.name_en = val
            # Sync updated name into all Redis variant hashes
            try:
                from extensions import get_redis
                r = get_redis()
                for variant in ("normal", "glasses", "mask"):
                    key = f"person:{student_id}:{variant}"
                    if r.exists(key):
                        r.hset(key, "name", val)
            except Exception:
                pass

        if "name_kh" in form:
            student.name_kh = form.get("name_kh", "").strip() or None

        if "year" in form:
            yr = form.get("year", "").strip()
            student.year = int(yr) if yr else None

        if "section" in form:
            student.section = form.get("section", "").strip() or None

        if "contact" in form:
            student.contact = form.get("contact", "").strip() or None

        # Handle new picture upload — replaces old bytes in DB
        if pic_file and pic_file.filename:
            mime = pic_file.mimetype or 'image/jpeg'
            if mime not in ALLOWED_MIMES:
                return jsonify(success=False, message="invalid image format"), 400
            pic_bytes = pic_file.read()
            if len(pic_bytes) > MAX_FILE_BYTES:
                return jsonify(success=False, message="image too large — max 10 MB"), 400
            student.picture      = pic_bytes
            student.picture_mime = mime

        db.session.commit()
        return jsonify(
            success = True,
            message = "student updated successfully",
            student = _student_dict(student)
        )

    except Exception as e:
        db.session.rollback()
        import traceback; traceback.print_exc()
        return jsonify(success=False, message=f"server error: {str(e)}"), 500


# ── DELETE /api/students/<id> ────────────────────────────────────────────────
@students_bp.route("/students/<student_id>", methods=["DELETE"])
def delete_student(student_id):
    """
    Delete student from PostgreSQL.
    Also removes face embedding from Redis if it exists.
    Deletes all attendance records linked to the student first.
    No disk cleanup needed — image is stored in DB.
    """
    try:
        student = Student.query.filter_by(student_id=student_id).first()
        if not student:
            return jsonify(success=False, message="student not found"), 404

        # 1. Delete all attendance records for this student FIRST
        # (prevents NOT NULL constraint violation on attendance.student_id)
        Attendance.query.filter_by(student_id=student_id).delete()
        print(f"[Delete] Removed attendance records for {student_id}")

        # 2. Remove all face embeddings from Redis (normal/glasses/mask variants)
        try:
            from redis_cache.redis_db import delete_student_all_variants
            from postgreSQL.embedding_store import delete_persisted_embeddings
            delete_persisted_embeddings(student_id)
            delete_student_all_variants(student_id)
        except Exception:
            pass  # don't fail delete if Redis is unavailable

        # 3. Delete the student from PostgreSQL
        db.session.delete(student)
        db.session.commit()
        return jsonify(
            success = True,
            message = f"student '{student_id}' deleted successfully (with {student_id} attendance records)"
        )

    except Exception as e:
        db.session.rollback()
        import traceback; traceback.print_exc()
        return jsonify(success=False, message=str(e)), 500
