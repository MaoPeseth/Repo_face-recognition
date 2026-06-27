"""
routes/camera.py
Webcam-based face capture + registration.
Receives base64 JPEG frames from the browser, extracts embeddings,
and stores the final averaged embedding in Redis.
"""

import base64
import pickle
import numpy as np
from collections import defaultdict
from flask import Blueprint, request, jsonify, current_app
from extensions import get_redis, db
from redis_cache.redis_db import save_embedding_variant, delete_student_all_variants
from postgreSQL.embedding_store import delete_persisted_embeddings, persist_face_embedding

ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_BYTES = 5 * 1024 * 1024

camera_bp = Blueprint("camera", __name__, url_prefix="/api")

# ── Constants ────────────────────────────────────────────────────────────────
SAMPLES_PER_STEP        = 5
MAX_EMBEDDINGS_PER_STEP = 15
MIN_DET_SCORE           = 0.6
MIN_FACE_PX             = 50      # lowered: allows registration at longer distances
MIN_SAMPLES_PER_VARIANT = 5       # warn if a variant has fewer than this
SESSION_TTL_SECONDS     = 3600


# ── Redis session helpers ────────────────────────────────────────────────────
def _session_key(student_id: str) -> str:
    return f"capture_session:{student_id}"


def _get_session(student_id: str) -> defaultdict:
    r = get_redis()
    raw = r.get(_session_key(student_id))
    if raw:
        try:
            return pickle.loads(raw)
        except Exception:
            # corrupted session — start fresh
            r.delete(_session_key(student_id))
            return defaultdict(list)
    return defaultdict(list)


def _save_session(student_id: str, session: defaultdict) -> None:
    r = get_redis()
    r.setex(_session_key(student_id), SESSION_TTL_SECONDS, pickle.dumps(session))


def _clear_session(student_id: str) -> None:
    get_redis().delete(_session_key(student_id))


# ── Helper: base64 → numpy array ─────────────────────────────────────────────
def _b64_to_numpy(b64_str: str) -> np.ndarray:
    import cv2
    if "," in b64_str:
        b64_str = b64_str.split(",", 1)[1]
    img_bytes = base64.b64decode(b64_str)
    arr = np.frombuffer(img_bytes, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


# ── POST /api/face/preview ───────────────────────────────────────────────────
@camera_bp.route("/face/preview", methods=["POST"])
def face_preview():
    """
    Runs InsightFace on one frame and returns quality info.
    Does NOT store anything — used for live preview before user clicks capture.
    Returns: { detected, ready, score, bbox, message }
    """
    try:
        face_model = getattr(current_app, "face_model", None)
        if face_model is None:
            return jsonify(detected=False, ready=False,
                           message="face preview runs on edge PC — use localhost:8765")

        data  = request.get_json(force=True)
        frame = _b64_to_numpy(data.get("image", ""))
        if frame is None:
            return jsonify(detected=False, ready=False, message="could not decode frame")

        faces = face_model.get(frame)

        if len(faces) == 0:
            return jsonify(detected=False, ready=False, message="no face detected")
        if len(faces) > 1:
            return jsonify(detected=False, ready=False, message="multiple faces — only one person")

        face = faces[0]
        x1, y1, x2, y2 = face.bbox.astype(int).tolist()
        score = float(face.det_score)

        if score < MIN_DET_SCORE:
            return jsonify(detected=True, ready=False, score=score,
                           bbox=[x1, y1, x2, y2], message=f"low quality ({score:.2f})")

        if (x2 - x1) < MIN_FACE_PX or (y2 - y1) < MIN_FACE_PX:
            return jsonify(detected=True, ready=False, score=score,
                           bbox=[x1, y1, x2, y2], message="move closer to camera")

        return jsonify(detected=True, ready=True, score=score,
                       bbox=[x1, y1, x2, y2], message="face ready")

    except Exception as e:
        return jsonify(detected=False, ready=False, message=str(e))


# ── POST /api/capture_face ───────────────────────────────────────────────────
@camera_bp.route("/capture_face", methods=["POST"])
def capture_face():
    """
    Receives one step's worth of frames from the browser.
    Returns bbox of last detected face for the browser overlay.
    """
    try:
        data        = request.get_json(force=True)
        student_id  = data.get("student_id", "").strip()
        instruction = data.get("instruction", "").strip()
        images      = data.get("images", [])

        if not student_id:
            return jsonify(success=False, message="student_id is required"), 400
        if not images:
            return jsonify(success=False, message="no images provided"), 400

        face_model = getattr(current_app, "face_model", None)
        if face_model is None:
            return jsonify(success=False, message="face model not loaded"), 500

        session   = _get_session(student_id)
        collected = 0
        errors    = []
        last_bbox = None

        for b64 in images:
            try:
                frame = _b64_to_numpy(b64)
                if frame is None:
                    errors.append("could not decode frame")
                    continue

                faces = face_model.get(frame)

                if len(faces) == 0:
                    errors.append("no face detected")
                    continue
                if len(faces) > 1:
                    errors.append("multiple faces detected, skipped")
                    continue

                face = faces[0]

                if face.det_score < MIN_DET_SCORE:
                    errors.append(f"low quality face (score={face.det_score:.2f}), skipped")
                    continue

                x1, y1, x2, y2 = face.bbox
                if (x2 - x1) < MIN_FACE_PX or (y2 - y1) < MIN_FACE_PX:
                    errors.append(f"face too small ({int(x2-x1)}px) — move closer to camera")
                    continue

                if len(session[instruction]) >= MAX_EMBEDDINGS_PER_STEP:
                    errors.append("step cap reached, skipped")
                    continue

                emb = face.normed_embedding.astype(np.float32)
                session[instruction].append(emb)
                collected += 1

                # bbox: [x1, y1, x2, y2] in original image coords
                last_bbox = face.bbox.astype(int).tolist()

            except Exception as e:
                errors.append(str(e))

        _save_session(student_id, session)

        if collected == 0:
            return jsonify(
                success=False,
                message=f"no valid embeddings extracted. issues: {'; '.join(errors[:3])}"
            ), 422

        return jsonify(
            success=True,
            message=f"{collected} embeddings captured for '{instruction}'",
            collected=collected,
            errors=errors[:3],
            bbox=last_bbox
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify(success=False, message=f"server error: {str(e)}"), 500


# Instruction groups by appearance type — must match INSTRUCTIONS list in register.html
_NORMAL_STEPS  = [
    "Look straight at the camera", "Turn face LEFT", "Turn face RIGHT",
    "Look UP", "Look DOWN",
]
_GLASSES_STEPS = [
    "Wear glasses & Look straight", "Wear glasses & Turn face LEFT",
    "Wear glasses & Turn face RIGHT", "Wear glasses & Look UP", "Wear glasses & Look DOWN",
]
_MASK_STEPS    = [
    "Wear mask & Look straight", "Wear mask & Turn face LEFT",
    "Wear mask & Turn face RIGHT", "Wear mask & Look UP", "Wear mask & Look DOWN",
]


def _avg_group(step_names: list, session: defaultdict):
    """Average + L2-normalise embeddings from a group of instruction steps."""
    embs = [e for k in step_names for e in session.get(k, [])]
    if not embs:
        return None, 0
    v = np.mean(embs, axis=0)
    v /= np.linalg.norm(v)
    return v.astype(np.float32), len(embs)


# ── POST /api/finalize_registration ─────────────────────────────────────────
@camera_bp.route("/finalize_registration", methods=["POST"])
def finalize_registration():
    """
    Atomic registration: saves face embeddings to Redis THEN student info to
    PostgreSQL. If PostgreSQL fails, Redis variants are rolled back.
    Neither is saved unless both succeed.

    Accepts multipart/form-data (new flow — student info not yet in DB):
      student_id, name_en, name_kh, year, section, contact, picture (file)

    Accepts JSON (legacy flow — student already exists in DB):
      { student_id }
    """
    try:
        is_multipart = request.content_type and "multipart/form-data" in request.content_type

        if is_multipart:
            student_id = request.form.get("student_id", "").strip()
            name_en    = request.form.get("name_en",    "").strip()
            name_kh    = request.form.get("name_kh",    "").strip() or None
            year_raw   = request.form.get("year",       "").strip()
            section    = request.form.get("section",    "").strip() or None
            contact    = request.form.get("contact",    "").strip() or None
            pic_file   = request.files.get("picture")
            mode       = request.form.get("mode", "register").strip()
        else:
            data       = request.get_json(force=True)
            student_id = data.get("student_id", "").strip()
            name_en    = None
            pic_file   = None
            mode       = "register"

        if not student_id:
            return jsonify(success=False, message="student_id is required"), 400

        # ── resolve display name ─────────────────────────────────────────────
        if not name_en:
            from postgreSQL.models import Student as _S
            existing = _S.query.filter_by(student_id=student_id).first()
            name_en  = existing.name_en if existing else student_id

        # ── build embeddings from Redis session ──────────────────────────────
        session = _get_session(student_id)
        if not session:
            return jsonify(success=False, message="no captured data found for this student"), 404

        groups = {
            "normal":  _avg_group(_NORMAL_STEPS,  session),
            "glasses": _avg_group(_GLASSES_STEPS, session),
            "mask":    _avg_group(_MASK_STEPS,    session),
        }

        # ── update mode: wipe old Redis variants before saving new ones ────────
        if mode == "update":
            delete_student_all_variants(student_id)
            delete_persisted_embeddings(student_id)

        # ── save embeddings to Redis ─────────────────────────────────────────
        saved          = 0
        total_samples  = 0
        skipped        = []
        low_samples    = []
        variant_detail = {}
        saved_embeddings = []

        for variant, (emb, count) in groups.items():
            total_samples += count
            if emb is None:
                skipped.append(variant)
                variant_detail[variant] = {"saved": False, "samples": 0}
                continue
            if count < MIN_SAMPLES_PER_VARIANT:
                low_samples.append(f"{variant}({count})")
            ok = save_embedding_variant(f"{student_id}:{variant}", student_id, name_en, emb)
            if ok:
                saved += 1
                saved_embeddings.append((variant, emb))
                variant_detail[variant] = {"saved": True, "samples": count}
                print(f"[Register] {name_en} — {variant} saved ({count} samples)")
            else:
                # only reaches here in register mode if variant already exists
                _clear_session(student_id)
                return jsonify(
                    success=False,
                    message=f"'{student_id}' already registered — use update instead"
                ), 409

        _clear_session(student_id)

        if saved == 0:
            return jsonify(success=False, message="no valid embeddings to save"), 422

        # ── PostgreSQL: create (register) or update (update mode) ────────────
        if is_multipart:
            from postgreSQL.models import Student

            picture_bytes = None
            picture_mime  = None
            if pic_file and pic_file.filename:
                mime = pic_file.mimetype or "image/jpeg"
                if mime in ALLOWED_MIMES:
                    pic_bytes = pic_file.read()
                    if len(pic_bytes) <= MAX_FILE_BYTES:
                        picture_bytes = pic_bytes
                        picture_mime  = mime

            try:
                year = int(year_raw) if year_raw else None
            except ValueError:
                year = None

            try:
                existing = Student.query.filter_by(student_id=student_id).first()

                if mode == "update":
                    if not existing:
                        delete_student_all_variants(student_id)
                        return jsonify(
                            success=False,
                            message=f"student '{student_id}' not found — cannot update"
                        ), 404
                    if name_en:   existing.name_en = name_en
                    if name_kh is not None: existing.name_kh = name_kh
                    if year is not None:    existing.year    = year
                    if section:   existing.section  = section
                    if contact:   existing.contact  = contact
                    if picture_bytes:
                        existing.picture      = picture_bytes
                        existing.picture_mime = picture_mime
                    db.session.commit()
                    print(f"[Register] {name_en} — student updated in PostgreSQL")

                else:
                    if existing:
                        # new face but student already in DB — roll back Redis
                        delete_student_all_variants(student_id)
                        return jsonify(
                            success=False,
                            message=f"student ID '{student_id}' already exists — use update instead"
                        ), 409
                    student = Student(
                        student_id   = student_id,
                        name_en      = name_en,
                        name_kh      = name_kh,
                        year         = year,
                        section      = section,
                        contact      = contact,
                        picture      = picture_bytes,
                        picture_mime = picture_mime,
                    )
                    db.session.add(student)
                    db.session.commit()
                    print(f"[Register] {name_en} — student saved to PostgreSQL")

            except Exception as db_err:
                db.session.rollback()
                delete_student_all_variants(student_id)
                print(f"[Register] PostgreSQL failed, Redis rolled back: {db_err}")
                return jsonify(
                    success=False,
                    message="failed to save student info — registration cancelled"
                ), 500

        try:
            for variant, emb in saved_embeddings:
                persist_face_embedding(
                    f"{student_id}:{variant}",
                    student_id,
                    name_en,
                    emb,
                    variant,
                )
            db.session.commit()
        except Exception as db_err:
            db.session.rollback()
            delete_student_all_variants(student_id)
            print(f"[Register] Persisting embeddings failed, Redis rolled back: {db_err}")
            return jsonify(
                success=False,
                message="failed to persist face embeddings — registration cancelled"
            ), 500

        action = "updated" if mode == "update" else "registered"
        msg = f"{action} {name_en}: {saved} variant(s) saved from {total_samples} samples"
        if skipped:
            msg += f" (skipped: {', '.join(skipped)} — no samples captured)"
        if low_samples:
            msg += f" (low samples — consider re-registering: {', '.join(low_samples)})"
        return jsonify(success=True, message=msg, low_samples=low_samples,
                       variant_detail=variant_detail)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify(success=False, message=f"server error: {str(e)}"), 500
