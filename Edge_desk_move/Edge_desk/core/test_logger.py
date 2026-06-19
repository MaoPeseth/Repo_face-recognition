"""
core/test_logger.py
Writes a CSV row for every recognition event when TEST_MODE is enabled.

CSV columns:
  timestamp       - ISO datetime of the event
  scenario        - label set via TEST_SCENARIO env var (e.g. "S1_1.5m")
  event           - SPOOF | UNKNOWN | FIRST_SEEN | MARK
  camera_id       - which camera (0–3)
  student_id      - matched student ID, "unknown", or "spoof"
  det_score       - InsightFace detection confidence (0.0–1.0)
  cosine_distance - similarity distance (lower = better match, 0.0–1.0)
  frames_counted  - frames accumulated before MARK
  ttfa_sec        - time from first detection to MARK (seconds)
  notes           - empty, fill in manually after test

Usage:
  import core.test_logger as tlog
  tlog.init("test_results/test_log_20260616.csv")
  tlog.log("MARK", cam_id=1, student_id="TEE2001", det_score=0.92,
            cosine_distance=0.18, frames_counted=100, ttfa_sec=3.4)
"""

import csv
import os
from datetime import datetime
from threading import Lock

_lock    = Lock()
_path: str | None = None


def init(log_path: str) -> None:
    """Create the CSV file with headers. Call once on startup."""
    global _path
    _path = log_path

    os.makedirs(os.path.dirname(log_path), exist_ok=True)

    if not os.path.exists(log_path):
        with open(log_path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                "timestamp", "scenario", "event",
                "camera_id", "student_id",
                "det_score", "cosine_distance",
                "frames_counted", "ttfa_sec", "notes",
            ])
        print(f"[TestLog] Created: {log_path}")
    else:
        print(f"[TestLog] Appending to: {log_path}")


def log(
    event:           str,
    camera_id:       int,
    student_id:      str   = "",
    det_score:       float = 0.0,
    cosine_distance: float = 0.0,
    frames_counted:  int   = 0,
    ttfa_sec:        float = 0.0,
    notes:           str   = "",
) -> None:
    """Append one row to the CSV. Thread-safe."""
    if not _path:
        return

    scenario = os.getenv("TEST_SCENARIO", "")

    with _lock:
        with open(_path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                scenario,
                event,
                camera_id,
                student_id,
                f"{det_score:.3f}",
                f"{cosine_distance:.4f}" if cosine_distance else "",
                frames_counted or "",
                f"{ttfa_sec:.2f}"        if ttfa_sec       else "",
                notes,
            ])
