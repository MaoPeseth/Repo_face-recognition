import os

import numpy as np
from flask import Blueprint, request, jsonify

from extensions import db, get_redis
from postgreSQL.embedding_store import (
    delete_persisted_embeddings,
    embedding_entries_for_sync,
    persist_face_embedding,
)
from postgreSQL.models import FaceEmbedding, Student
from redis_cache.redis_db import delete_student_all_variants, upsert_embedding_variant

embedding_bp = Blueprint("embedding", __name__)


def _normalised_embedding(emb_list):
    emb = np.array(emb_list, dtype=np.float32)
    norm = np.linalg.norm(emb)
    if norm > 0:
        emb = emb / norm
    return emb


def _validate_embedding_payload(data, require_student=True):
    student_id = (data.get("student_id") or "").strip()
    name = (data.get("name_en") or data.get("name") or "").strip()
    emb_list = data.get("embedding")

    if require_student and not student_id:
        return None, None, None, ("student_id is required", 400)
    if not name:
        return None, None, None, ("name_en is required", 400)
    if not emb_list or len(emb_list) != 512:
        got = len(emb_list) if emb_list else 0
        return None, None, None, (f"embedding must be exactly 512 floats, got {got}", 400)

    return student_id, name, _normalised_embedding(emb_list), None


def _persist_and_cache(key_suffix, student_id, name, emb, variant="normal"):
    persist_face_embedding(key_suffix, student_id, name, emb, variant)
    db.session.commit()

    cache_warning = None
    try:
        upsert_embedding_variant(key_suffix, student_id, name, emb)
    except Exception as e:
        cache_warning = str(e)
        print(f"[WARN] Redis cache write failed for {student_id}: {e}")
    return cache_warning


@embedding_bp.route("/api/embeddings/register", methods=["POST"])
def register_embedding():
    """
    Register or refresh a student's normal face embedding.
    PostgreSQL is the permanent copy; Redis is updated as a fast cache.
    """
    data = request.get_json(force=True) or {}
    student_id, name, emb, error = _validate_embedding_payload(data)
    if error:
        message, status = error
        return jsonify(success=False, message=message), status

    key_suffix = f"{student_id}:normal"

    try:
        cache_warning = _persist_and_cache(key_suffix, student_id, name, emb, "normal")
    except Exception as e:
        db.session.rollback()
        return jsonify(success=False, message=f"PostgreSQL error: {e}"), 500

    resp = {
        "success": True,
        "student_id": student_id,
        "message": f"embedding registered for {name}",
    }
    if cache_warning:
        resp["cache_warning"] = cache_warning
    return jsonify(resp)


@embedding_bp.route("/api/embeddings/<student_id>", methods=["PUT"])
def update_embedding_route(student_id):
    """
    Replace all previous variants for a student with one new normal embedding.
    Used by the web update/re-register flow.
    """
    data = request.get_json(force=True) or {}
    _, name, emb, error = _validate_embedding_payload(
        {"student_id": student_id, **data},
        require_student=False,
    )
    if error:
        message, status = error
        return jsonify(success=False, message=message), status

    key_suffix = f"{student_id}:normal"
    delete_student_all_variants(student_id)

    try:
        delete_persisted_embeddings(student_id)
        cache_warning = _persist_and_cache(key_suffix, student_id, name, emb, "normal")
    except Exception as e:
        db.session.rollback()
        return jsonify(success=False, message=f"PostgreSQL error: {e}"), 500

    resp = {
        "success": True,
        "student_id": student_id,
        "message": f"embedding updated for {name}",
    }
    if cache_warning:
        resp["cache_warning"] = cache_warning
    return jsonify(resp)


@embedding_bp.route("/api/embeddings/status", methods=["GET"])
def embedding_status():
    """Return persistent and Redis-cache embedding counts."""
    redis_count = 0
    try:
        redis_count = len(get_redis().keys("person:*"))
    except Exception:
        pass
    return jsonify(
        success=True,
        registered_count=FaceEmbedding.query.count(),
        redis_count=redis_count,
    )


@embedding_bp.route("/api/embeddings/test-save", methods=["POST"])
def test_save_embedding():
    """Save a random test embedding to PostgreSQL and Redis."""
    data = request.get_json(force=True) or {}
    student_id = (data.get("student_id") or "TEST001").strip()
    name = (data.get("name_en") or "Test User").strip()
    emb = np.random.randn(512).astype(np.float32)
    emb = emb / np.linalg.norm(emb)
    key_suffix = f"{student_id}:normal"

    delete_student_all_variants(student_id)

    try:
        delete_persisted_embeddings(student_id)
        cache_warning = _persist_and_cache(key_suffix, student_id, name, emb, "normal")
    except Exception as e:
        db.session.rollback()
        return jsonify(success=False, message=f"embedding save error: {e}"), 500

    resp = {
        "success": True,
        "student_id": student_id,
        "name_en": name,
        "message": f"random embedding saved for {name}",
        "preview": emb[:4].tolist(),
    }
    if cache_warning:
        resp["cache_warning"] = cache_warning
    return jsonify(resp)


@embedding_bp.route("/api/embeddings/fix-registered", methods=["POST"])
def fix_face_registered():
    """Set Student.face_registered=True for students with persisted embeddings."""
    fixed = []
    student_ids = {
        row.student_id
        for row in FaceEmbedding.query.with_entities(FaceEmbedding.student_id).all()
    }

    for student_id in student_ids:
        student = db.session.get(Student, student_id)
        if student and not student.face_registered:
            student.face_registered = True
            fixed.append(student_id)

    if fixed:
        db.session.commit()

    return jsonify(success=True, fixed=len(fixed), student_ids=fixed)


@embedding_bp.route("/api/embeddings/all", methods=["GET"])
def get_all_embeddings():
    """
    Return all persisted face embeddings for edge sync.
    Auth: X-API-Key header must match EDGE_API_KEY env var if set.
    """
    expected_key = os.getenv("EDGE_API_KEY", "")
    if expected_key and request.headers.get("X-API-Key", "") != expected_key:
        return jsonify(success=False, message="Unauthorized"), 401

    entries = embedding_entries_for_sync()
    return jsonify(success=True, count=len(entries), embeddings=entries)
