"""
edge_stream.py  —  Edge Server
================================
Wraps your existing RTSP + YOLO + InsightFace code into a
Flask MJPEG streaming server so your web dashboard can display
the processed camera feed directly in the browser with:

    <img src="http://edge-server-ip:5001/stream/cam1">

How it works:
─────────────
  RTSP camera → StreamReader (background thread)
       │
       ▼
  Frame processor (YOLO anti-spoof + InsightFace)
       │
       ▼
  JPEG encode → Flask /stream/<cam_id>
       │
       ▼
  Browser <img> tag displays MJPEG stream

Run this on your ON-SITE machine (same network as cameras):
    python edge_stream.py

Then in your monitoring.html replace stream_url with:
    "http://192.168.x.x:5001/stream/cam1"

Requirements:
    pip install flask opencv-python ultralytics insightface redis numpy
"""

import cv2
import threading
import time
import numpy as np
import redis
from flask import Flask, Response, jsonify
from ultralytics import YOLO

# ── Import your existing face model loader ─────────────────────────
# Make sure face_model.py is in the same folder as this file
from face_model import load_model

# ═══════════════════════════════════════════════════════
#   SETTINGS — edit these to match your setup
# ═══════════════════════════════════════════════════════
CAMERAS = [
    {
        "id":   "cam1",
        "name": "Main Entrance",
        "rtsp": "rtsp://10.4.70.240:8554/cam",   # ← your RTSP URL
    },
    # Add more cameras:
    # {
    #     "id":   "cam2",
    #     "name": "Classroom A",
    #     "rtsp": "rtsp://192.168.1.51:554/stream1",
    # },
]

YOLO_MODEL_PATH = r"D:\Face_recogniton\runses\runs\detect\Detect object for image and screen\weights\best.pt"   # path to your trained best.pt
CONF_THRESHOLD  = 0.3           # YOLO detection confidence
FACE_THRESHOLD  = 0.5           # face recognition distance threshold
RECONNECT_DELAY = 3             # seconds before reconnecting dropped stream
JPEG_QUALITY    = 80            # MJPEG stream quality (0-100)
FLASK_PORT      = 5001          # port this edge server listens on
FLASK_HOST      = "0.0.0.0"    # listen on all network interfaces

REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_INDEX = "idx:faces"

# ═══════════════════════════════════════════════════════
#   STREAM READER — background thread per camera
#   (your existing StreamReader class, unchanged)
# ═══════════════════════════════════════════════════════
class StreamReader:
    def __init__(self, url):
        self.url       = url
        self.frame     = None
        self.running   = True
        self.connected = False
        self._lock     = threading.Lock()
        self.thread    = threading.Thread(target=self._update, daemon=True)
        self.thread.start()

    def _update(self):
        while self.running:
            cap = cv2.VideoCapture(self.url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            if not cap.isOpened():
                print(f"[WARN] Cannot connect to {self.url} — retrying in {RECONNECT_DELAY}s")
                self.connected = False
                time.sleep(RECONNECT_DELAY)
                continue

            print(f"[OK] Stream connected: {self.url}")
            self.connected = True

            while self.running:
                ret, frame = cap.read()
                if not ret:
                    print(f"[WARN] Stream lost: {self.url} — reconnecting...")
                    self.connected = False
                    break
                with self._lock:
                    self.frame = frame

            cap.release()
            time.sleep(RECONNECT_DELAY)

    def read(self):
        with self._lock:
            return self.frame.copy() if self.frame is not None else None

    def stop(self):
        self.running = False


# ═══════════════════════════════════════════════════════
#   DRAWING HELPERS — your existing helpers, unchanged
# ═══════════════════════════════════════════════════════
def draw_label(frame, text, x, y, bg_color, text_color=(255, 255, 255)):
    (lw, lh), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
    y = max(y, lh + 14)
    cv2.rectangle(frame, (x, y - lh - 10), (x + lw + 8, y), bg_color, -1)
    cv2.putText(frame, text, (x + 4, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, text_color, 2)


def draw_banner(frame, text, color):
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], 50), color, -1)
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)
    sz = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)[0]
    x  = (frame.shape[1] - sz[0]) // 2
    cv2.putText(frame, text, (x, 34),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)


def draw_bottom_bar(frame, fps, connected, face_count, cheating):
    h, w = frame.shape[:2]
    bar_y = h - 38
    ov = frame.copy()
    cv2.rectangle(ov, (0, bar_y), (w, h), (20, 20, 20), -1)
    cv2.addWeighted(ov, 0.75, frame, 0.25, 0, frame)

    status_color = (0, 230, 100) if connected else (0, 0, 255)
    status_text  = "LIVE" if connected else "OFFLINE"

    cv2.putText(frame, f"FPS:{fps:.0f}", (8, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 1)
    cv2.putText(frame, f"Status:{status_text}", (90, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, status_color, 1)
    cv2.putText(frame, f"Faces:{face_count}", (240, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)
    cheat_col = (0, 0, 255) if cheating else (0, 200, 80)
    cv2.putText(frame, f"Spoof:{'YES' if cheating else 'NO'}", (320, h - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, cheat_col, 1)


# ═══════════════════════════════════════════════════════
#   FRAME PROCESSOR
#   Takes a raw frame, runs YOLO + InsightFace,
#   returns the annotated frame ready to stream.
# ═══════════════════════════════════════════════════════
def process_frame(frame, yolo_model, face_app, redis_client, fps):
    frame = cv2.flip(frame, 1)   # mirror — same as your original

    cheating_detected = False
    face_count        = 0

    # ── 1. YOLO anti-spoofing ──────────────────────────
    yolo_results = yolo_model(frame, conf=CONF_THRESHOLD, verbose=False)

    for r_yolo in yolo_results:
        for box in r_yolo.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            conf  = float(box.conf[0])

            x1 = max(0, x1); y1 = max(0, y1)
            x2 = min(frame.shape[1], x2); y2 = min(frame.shape[0], y2)

            roi = frame[y1:y2, x1:x2]
            if roi.size == 0:
                continue

            # Blur spoof region — same blur as your original
            k = int(roi.shape[1] / 3)
            if k % 2 == 0: k += 1
            if k < 3: k = 3
            frame[y1:y2, x1:x2] = cv2.medianBlur(roi, k)

            cheating_detected = True
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
            draw_label(frame, "SPOOF DETECTED", x1, y1, (0, 0, 200))
            cv2.putText(frame, f"{conf:.0%}", (x1, y2 + 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 80, 255), 1)

    # ── 2. Face recognition ────────────────────────────
    faces = face_app.get(frame)
    face_count = len(faces)

    for face in faces:
        emb  = face.normed_embedding.astype(np.float32)
        b    = face.bbox.astype(int)
        x1, y1, x2, y2 = b[0], b[1], b[2], b[3]

        label    = "Unknown"
        color    = (0, 0, 255)
        bg_color = (0, 0, 180)

        try:
            res = redis_client.execute_command(
                "FT.SEARCH", REDIS_INDEX,
                "*=>[KNN 1 @embedding $vec AS dist]",
                "PARAMS", "2", "vec", emb.tobytes(),
                "SORTBY", "dist",
                "RETURN", "2", "name", "dist",
                "DIALECT", "2"
            )
            if res[0] > 0:
                fields = res[2]
                result = dict(zip(fields[::2], fields[1::2]))
                name   = result[b"name"].decode()
                dist   = float(result[b"dist"])

                if dist < FACE_THRESHOLD:
                    conf_pct = int((1 - dist) * 100)
                    label    = f"{name}  {conf_pct}%"
                    color    = (0, 255, 80)
                    bg_color = (0, 160, 50)

        except Exception as e:
            print(f"[ERROR] Redis search: {e}")

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        draw_label(frame, label, x1, y1, bg_color)

        if cheating_detected and label != "Unknown":
            cv2.putText(frame,
                        f"!! {label.split()[0]} used a photo !!",
                        (x1, y2 + 36),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 255), 2)

    # ── 3. Banner + bottom bar ────────────────────────
    if cheating_detected:
        draw_banner(frame, "⚠  SPOOFING DETECTED  ⚠", (0, 0, 160))
    elif face_count > 0:
        draw_banner(frame, "✓  Face Recognition Active", (0, 110, 40))
    else:
        draw_banner(frame, "Scanning...", (30, 30, 30))

    draw_bottom_bar(frame, fps, True, face_count, cheating_detected)

    return frame


# ═══════════════════════════════════════════════════════
#   CAMERA MANAGER
#   One manager per camera — keeps latest processed frame
# ═══════════════════════════════════════════════════════
class CameraManager:
    def __init__(self, cam_cfg, yolo_model, face_app, redis_client):
        self.cfg          = cam_cfg
        self.yolo_model   = yolo_model
        self.face_app     = face_app
        self.redis        = redis_client

        self.stream       = StreamReader(cam_cfg["rtsp"])
        self.output_frame = None
        self.fps          = 0.0
        self._lock        = threading.Lock()
        self._running     = True

        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self):
        """Continuously process frames and store latest output."""
        FPS_SMOOTH = 0.9
        while self._running:
            t0    = time.time()
            frame = self.stream.read()

            if frame is None:
                # No frame yet — show waiting screen
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(blank, "Connecting to camera...",
                            (60, 240), cv2.FONT_HERSHEY_SIMPLEX,
                            0.8, (0, 212, 255), 2)
                with self._lock:
                    self.output_frame = blank
                time.sleep(0.05)
                continue

            try:
                processed = process_frame(
                    frame.copy(),
                    self.yolo_model,
                    self.face_app,
                    self.redis,
                    self.fps,
                )
            except Exception as e:
                print(f"[ERROR] Processing frame for {self.cfg['id']}: {e}")
                processed = frame.copy()

            with self._lock:
                self.output_frame = processed

            # Smooth FPS
            elapsed   = time.time() - t0
            curr_fps  = 1.0 / (elapsed + 1e-6)
            self.fps  = FPS_SMOOTH * self.fps + (1 - FPS_SMOOTH) * curr_fps

    def get_jpeg(self):
        """Return latest frame encoded as JPEG bytes."""
        with self._lock:
            frame = self.output_frame
        if frame is None:
            return None
        ok, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
        return buf.tobytes() if ok else None

    def stop(self):
        self._running = False
        self.stream.stop()


# ═══════════════════════════════════════════════════════
#   INIT — load models once, shared across all cameras
# ═══════════════════════════════════════════════════════
print("[INFO] Loading YOLO anti-spoofing model...")
yolo_model = YOLO(YOLO_MODEL_PATH)
print("[OK] YOLO loaded")

print("[INFO] Loading InsightFace model...")
face_app = load_model()
print("[OK] InsightFace loaded")

print("[INFO] Connecting to Redis...")
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=False)
try:
    redis_client.ping()
    print("[OK] Redis connected")
except Exception as e:
    print(f"[WARN] Redis not available: {e}")

# Start camera managers
print("[INFO] Starting camera managers...")
managers = {}
for cam in CAMERAS:
    managers[cam["id"]] = CameraManager(cam, yolo_model, face_app, redis_client)
    print(f"[OK] Camera started: {cam['name']} ({cam['id']})")

# ═══════════════════════════════════════════════════════
#   FLASK MJPEG SERVER
# ═══════════════════════════════════════════════════════
app = Flask(__name__)


def generate_mjpeg(cam_id):
    """Generator: yields MJPEG frames for a camera."""
    manager = managers.get(cam_id)
    if not manager:
        return

    while True:
        jpeg = manager.get_jpeg()
        if jpeg:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + jpeg +
                b"\r\n"
            )
        time.sleep(0.033)   # ~30 fps max to browser


@app.route("/stream/<cam_id>")
def stream_feed(cam_id):
    """
    MJPEG stream endpoint.
    Use in browser:  <img src="http://edge-ip:5001/stream/cam1">
    """
    if cam_id not in managers:
        return f"Camera '{cam_id}' not found", 404

    return Response(
        generate_mjpeg(cam_id),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/status")
def status():
    """
    Returns JSON status of all cameras.
    Your cloud dashboard can poll this to show online/offline status.
    """
    result = []
    for cam in CAMERAS:
        mgr = managers.get(cam["id"])
        result.append({
            "id":        cam["id"],
            "name":      cam["name"],
            "online":    mgr.stream.connected if mgr else False,
            "fps":       round(mgr.fps, 1) if mgr else 0,
            "stream_url": f"/stream/{cam['id']}",
        })
    return jsonify({"cameras": result, "total": len(result)})


@app.route("/")
def index():
    """Simple HTML page to test all streams locally."""
    links = "".join([
        f'<div style="margin:12px 0">'
        f'<p style="color:#00d4ff;font-family:monospace;margin-bottom:6px">'
        f'{cam["name"]} — /stream/{cam["id"]}</p>'
        f'<img src="/stream/{cam["id"]}" style="width:640px;border:1px solid #1e2d47;border-radius:8px" />'
        f'</div>'
        for cam in CAMERAS
    ])

    return f"""<!doctype html>
<html>
<head>
  <title>FaceTrack Edge Server</title>
  <style>
    body {{ background:#080c14; color:#e8f0fe; font-family:sans-serif; padding:24px; }}
    h1   {{ color:#00d4ff; margin-bottom:20px; }}
    p    {{ color:#4d6a8f; font-size:13px; margin-bottom:20px; }}
  </style>
</head>
<body>
  <h1>🎥 FaceTrack Edge Server</h1>
  <p>Running {len(CAMERAS)} camera(s). Use these URLs in your dashboard monitoring.html</p>
  {links}
  <p style="margin-top:20px">Status API: <a href="/status" style="color:#00e676">/status</a></p>
</body>
</html>"""


# ═══════════════════════════════════════════════════════
#   RUN
# ═══════════════════════════════════════════════════════
if __name__ == "__main__":
    print(f"\n{'='*55}")
    print(f"  FaceTrack Edge Server")
    print(f"  Streams available at:")
    for cam in CAMERAS:
        print(f"    http://localhost:{FLASK_PORT}/stream/{cam['id']}")
    print(f"  Status: http://localhost:{FLASK_PORT}/status")
    print(f"{'='*55}\n")

    # Use threaded=True so multiple browser clients can connect
    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        threaded=True,
        debug=False,      # MUST be False — debug mode breaks streaming
    )
