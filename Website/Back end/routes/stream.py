"""
routes/stream.py
MJPEG live stream proxy for IP cameras.

RTSP streaming runs on the EDGE only — the cloud server cannot reach local
camera IPs. cv2 is not installed in the cloud Docker image; these endpoints
return 503 on the cloud and work only when Flask runs on the local network.

Endpoints:
  GET /api/stream/<room_id>   — live MJPEG feed for a room's RTSP camera
  GET /api/stream/direct      — stream any RTSP URL directly (?url=rtsp://...)
"""

from flask import Blueprint, Response, request, jsonify

stream_bp = Blueprint("stream", __name__, url_prefix="/api")

try:
    import cv2 as _cv2
    _HAS_CV2 = True
except ImportError:
    _HAS_CV2 = False


def _gen_frames(rtsp_url: str):
    """Read frames from an RTSP source and yield MJPEG chunks. Requires cv2."""
    import cv2
    cap = cv2.VideoCapture(rtsp_url)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        return

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            if not ok:
                continue
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + buf.tobytes()
                + b"\r\n"
            )
    finally:
        cap.release()


@stream_bp.route("/stream/<int:room_id>")
def video_feed(room_id):
    """
    GET /api/stream/<room_id>
    Streams MJPEG from the room's stored RTSP URL.
    Use as: <img src="/api/stream/1">
    """
    if not _HAS_CV2:
        return jsonify(
            success=False,
            message="video streaming not available on cloud — run on local network"
        ), 503

    from postgreSQL.models import Room
    from extensions import db

    room = db.session.get(Room, room_id)
    if not room:
        return jsonify(success=False, message="room not found"), 404
    if not room.rtsp_url:
        return jsonify(success=False, message="room has no camera URL"), 404

    return Response(
        _gen_frames(room.rtsp_url),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@stream_bp.route("/stream/direct")
def direct_feed():
    """
    GET /api/stream/direct?url=rtsp://10.4.70.240:8554/cam
    Quick test without needing a room in the DB.
    """
    if not _HAS_CV2:
        return jsonify(
            success=False,
            message="video streaming not available on cloud — run on local network"
        ), 503

    rtsp_url = request.args.get("url", "").strip()
    if not rtsp_url:
        return jsonify(success=False, message="url query param required"), 400

    return Response(
        _gen_frames(rtsp_url),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )
