"""
Registration_App/config.py
===========================
All configuration for the registration app.
Edit these values before running.
"""

import os

# ── Cloud server ──────────────────────────────────────────────────────────────
CLOUD_URL     = os.getenv("CLOUD_URL",     "https://facetrack-teed.duckdns.org")
CLOUD_TIMEOUT = int(os.getenv("CLOUD_TIMEOUT", "10"))

# ── Camera ───────────────────────────────────────────────────────────────────
# USB camera index: 0 = first USB camera, 1 = second, etc.
CAMERA_INDEX  = int(os.getenv("CAMERA_INDEX", "1"))
CAMERA_WIDTH  = 1280
CAMERA_HEIGHT = 720
CAMERA_FPS    = 30

# ── Face capture ──────────────────────────────────────────────────────────────
SAMPLES_PER_STEP    = 5      # frames captured per pose
FRAME_INTERVAL_MS   = 800    # ms between frames in same pose
FACE_DET_SIZE       = (320, 320)
FACE_CTX_ID         = -1     # -1 = CPU
FACE_DET_SCORE      = 0.50   # minimum detection confidence

# ── Local storage ─────────────────────────────────────────────────────────────
DB_PATH       = os.path.join(os.path.dirname(__file__), "registration.db")
PHOTOS_DIR    = os.path.join(os.path.dirname(__file__), "photos")

# ── Sync ──────────────────────────────────────────────────────────────────────
SYNC_INTERVAL = 60   # seconds between auto-sync attempts

# ── 15 pose instructions ──────────────────────────────────────────────────────
POSE_INSTRUCTIONS = [
    ("Look straight",           "normal"),
    ("Turn face LEFT",          "normal"),
    ("Turn face RIGHT",         "normal"),
    ("Look UP",                 "normal"),
    ("Look DOWN",               "normal"),
    ("Glasses — Look straight", "glasses"),
    ("Glasses — Turn LEFT",     "glasses"),
    ("Glasses — Turn RIGHT",    "glasses"),
    ("Glasses — Look UP",       "glasses"),
    ("Glasses — Look DOWN",     "glasses"),
    ("Mask — Look straight",    "mask"),
    ("Mask — Turn LEFT",        "mask"),
    ("Mask — Turn RIGHT",       "mask"),
    ("Mask — Look UP",          "mask"),
    ("Mask — Look DOWN",        "mask"),
]
