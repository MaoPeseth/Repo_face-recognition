"""
Edge_desk/registration_api.py
Local Flask server that runs on the edge PC during student registration.
register.html calls this at http://localhost:8765 to extract face embeddings
from webcam frames — InsightFace never runs on the cloud.

Usage:
    cd Edge_desk
    python registration_api.py

Endpoints:
    POST /extract-embedding   — extract 512-dim embedding from one frame
    POST /preview             — check if a face is ready (for live overlay)
    GET  /health              — confirm model is loaded
"""

import base64

import cv2
import numpy as np
from flask import Flask, request, jsonify

import config as cfg

app = Flask(__name__)

# ── CORS: allow register.html served from Flask cloud (port 5000) ─────────────
@app.after_request
def _cors(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

@app.route("/extract-embedding", methods=["OPTIONS"])
@app.route("/preview",           methods=["OPTIONS"])
@app.route("/health",            methods=["OPTIONS"])
def _preflight():
    return "", 204


# ── Model (loaded once at startup) ────────────────────────────────────────────
_face_model = None

def _load_model() -> None:
    global _face_model
    import insightface
    face_app = insightface.app.FaceAnalysis(
        name=cfg.INSIGHTFACE_MODEL,
        providers=["CPUExecutionProvider"],
    )
    face_app.prepare(ctx_id=0, det_size=cfg.DET_SIZE, det_thresh=cfg.DET_THRESH)
    _face_model = face_app
    print(f"[OK] InsightFace loaded ({cfg.INSIGHTFACE_MODEL})")


# ── Helpers ───────────────────────────────────────────────────────────────────
def _b64_to_frame(b64: str):
    if "," in b64:
        b64 = b64.split(",", 1)[1]
    img_bytes = base64.b64decode(b64)
    arr       = np.frombuffer(img_bytes, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


# ── POST /extract-embedding ───────────────────────────────────────────────────
@app.route("/extract-embedding", methods=["POST"])
def extract_embedding():
    """
    Receives one base64 JPEG frame, runs InsightFace, returns embedding.
    register.html calls this 5× per pose step and averages client-side.
    """
    if _face_model is None:
        return jsonify(success=False, message="model not loaded"), 503

    data = request.get_json(force=True) or {}
    b64  = data.get("image", "")
    if not b64:
        return jsonify(success=False, message="image is required"), 400

    frame = _b64_to_frame(b64)
    if frame is None:
        return jsonify(success=False, message="could not decode image"), 400

    faces = _face_model.get(frame)

    if len(faces) == 0:
        return jsonify(success=False, message="no face detected")
    if len(faces) > 1:
        return jsonify(success=False, message="multiple faces — only one person allowed")

    face = faces[0]
    emb  = face.normed_embedding.astype(np.float32)

    return jsonify(
        success=True,
        embedding=emb.tolist(),
        det_score=float(face.det_score),
        bbox=face.bbox.astype(int).tolist(),
    )


# ── POST /preview ─────────────────────────────────────────────────────────────
@app.route("/preview", methods=["POST"])
def preview():
    """
    Live face-quality check used by register.html before the user clicks capture.
    Returns: { detected, ready, score, bbox, message }
    """
    if _face_model is None:
        return jsonify(detected=False, ready=False, message="model not loaded"), 503

    data  = request.get_json(force=True) or {}
    frame = _b64_to_frame(data.get("image", ""))
    if frame is None:
        return jsonify(detected=False, ready=False, message="could not decode frame")

    faces = _face_model.get(frame)

    if len(faces) == 0:
        return jsonify(detected=False, ready=False, message="no face detected")
    if len(faces) > 1:
        return jsonify(detected=False, ready=False,
                       message="multiple faces — only one person")

    face  = faces[0]
    x1, y1, x2, y2 = face.bbox.astype(int).tolist()
    score = float(face.det_score)

    if score < 0.60:
        return jsonify(detected=True, ready=False, score=score,
                       bbox=[x1, y1, x2, y2],
                       message=f"low quality ({score:.2f}) — better lighting?")

    if (x2 - x1) < 50 or (y2 - y1) < 50:
        return jsonify(detected=True, ready=False, score=score,
                       bbox=[x1, y1, x2, y2],
                       message="move closer to the camera")

    return jsonify(detected=True, ready=True, score=score,
                   bbox=[x1, y1, x2, y2], message="face ready")


# ── GET /health ───────────────────────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    return jsonify(success=True, model_loaded=_face_model is not None,
                   port=8765)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    _load_model()
    print("[OK] Registration API running on http://localhost:8765")
    app.run(host="127.0.0.1", port=8765, debug=False)
