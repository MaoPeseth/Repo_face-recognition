"""
Edge_desk/config.py
All tuneable parameters for the Edge_desk desktop application.
Override any value with an environment variable.
"""

import os

# ── Flask Server ───────────────────────────────────────────────────────────────
FLASK_BASE_URL = os.getenv("FLASK_BASE_URL", "https://facetrack-teed.duckdns.org")
API_KEY        = os.getenv("API_KEY", "")

# ── Schedule ───────────────────────────────────────────────────────────────────
SCHEDULE_ID = int(os.getenv("SCHEDULE_ID", "0"))

# ── Redis ──────────────────────────────────────────────────────────────────────
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

# ── Cameras ────────────────────────────────────────────────────────────────────
# NEW: Each camera mapped to a room_id for schedule-based matching
# room_id: Links to Room.id in PostgreSQL (e.g., Room 101 has id=1)
# source: "0" for local webcam, "rtsp://..." for IP camera
CAMERAS = {
    "CAM_ROOM_001": {
        "id": 0,
        "name": "Room 001",
        "room_id": 2,  # Maps to Room.id in database
        "location": "Building A, Floor 1",
        "source": os.getenv("CAM0", "0")
    },
    "CAM_ROOM_206": {
        "id": 1,
        "name": "Room 206",
        "room_id": 1,
        "location": "Building B, Floor 2",
        "source": os.getenv("CAM1", "rtsp://10.4.70.84:8554/cam")
    },
    "CAM_ROOM_207": {
        "id": 2,
        "name": "Room 207",
        "room_id": 3,
        "location": "Building B, Floor 2",
        "source": os.getenv("CAM2", "rtsp://192.168.1.102:554/stream")
    },
    "CAM_ROOM_612NET": {
        "id": 3,
        "name": "Room 612net",
        "room_id": 4,
        "location": "Building C, Floor 1",
        "source": os.getenv("CAM3", "rtsp://192.168.1.103:554/stream")
    },
}

# ── InsightFace ────────────────────────────────────────────────────────────────
INSIGHTFACE_MODEL    = os.getenv("INSIGHTFACE_MODEL", "buffalo_sc")
_det                 = os.getenv("DET_SIZE", "320")
DET_SIZE             = (int(_det), int(_det))
DET_THRESH           = float(os.getenv("DET_THRESH", "0.50"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.70"))

# ── Attendance ─────────────────────────────────────────────────────────────────
# FAST_MODE: True = mark immediately on match (like test code)
#           False = require REQUIRED_FRAMES consecutive matches
FAST_MODE = os.getenv("FAST_MODE", "false").lower() == "true"
# Consecutive inference frames a face must match before marking attendance.
REQUIRED_FRAMES  = int(os.getenv("REQUIRED_FRAMES", "20"))
# Minutes before the same student can be marked again.
COOLDOWN_MINUTES = int(os.getenv("COOLDOWN_MINUTES", "10"))

# ── YOLO Spoof Detection ───────────────────────────────────────────────────────
YOLO_MODEL_PATH = os.getenv(
    "YOLO_MODEL_PATH",
    r"D:\Project_PP\Y4\Detect_object_for_printed_image_and_screen\Detect_object_for_printed_image_and_screen\weights\best_openvino_model",
)
YOLO_ENABLED = os.getenv("YOLO_ENABLED", "true").lower() == "true"
YOLO_CONF    = float(os.getenv("YOLO_CONF",  "0.4"))
YOLO_IOU     = float(os.getenv("YOLO_IOU",   "0.70"))
YOLO_IMGSZ   = int(os.getenv("YOLO_IMGSZ",   "416"))
# Run YOLO every N inference cycles to save CPU.
YOLO_EVERY_N = int(os.getenv("YOLO_EVERY_N", "1"))

# ── Test / Evaluation Mode ─────────────────────────────────────────────────────
# Set TEST_MODE=true to write a CSV log of every recognition event.
# Set TEST_SCENARIO env var to label which scenario is running (e.g. "S1_1.5m").
TEST_MODE    = os.getenv("TEST_MODE", "true").lower() == "true"
TEST_LOG_DIR = os.getenv("TEST_LOG_DIR", os.path.join(os.path.dirname(__file__), "test_results"))

# ── Schedule Synchronization (NEW) ─────────────────────────────────────────────
# How often to resync schedules from cloud (in seconds)
SCHEDULE_SYNC_INTERVAL = int(os.getenv("SCHEDULE_SYNC_INTERVAL", "1800"))  # 30 minutes

# Whether to include extra sessions (one-off classes) in daily sync
FETCH_EXTRA_SESSIONS = os.getenv("FETCH_EXTRA_SESSIONS", "true").lower() == "true"

# ── Time Synchronization (NEW) ─────────────────────────────────────────────────
# Fetch server time on startup to sync with cloud
SYNC_TIME_WITH_CLOUD = os.getenv("SYNC_TIME_WITH_CLOUD", "true").lower() == "true"

