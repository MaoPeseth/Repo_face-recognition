"""
core/camera_worker.py
One QThread per camera.
Runs InsightFace every cycle + YOLO every N cycles (sequential, not competing).
Emits frame_ready for display and attendance_marked for the log panel.
"""

import time
from datetime import datetime

import cv2
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImage

import config as cfg
import core.test_logger as tlog

if cfg.TEST_MODE:
    log_path = f"{cfg.TEST_LOG_DIR}/test_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    tlog.init(log_path)
from core.models import ModelHub
from core.stream_reader import StreamReader
from core.cooldown import CooldownTracker
from core.poster import AttendancePoster
from core.room_scheduler_mapper import RoomScheduleMapper
from core.schedule_face_matcher import ScheduleFaceMatcher


# ── BGR colours ───────────────────────────────────────────────────────────────
_GREEN = (0,  200,  80)
_RED   = (0,   50, 220)
_CYAN  = (200, 200,   0)
_GRAY  = (140, 140, 140)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _box_overlap(face: tuple, cheat: tuple) -> bool:
    """Return True if face bbox overlaps cheat bbox by >30% of the face area."""
    fx1, fy1, fx2, fy2 = face
    cx1, cy1, cx2, cy2 = cheat
    ix1, iy1 = max(fx1, cx1), max(fy1, cy1)
    ix2, iy2 = min(fx2, cx2), min(fy2, cy2)
    if ix2 <= ix1 or iy2 <= iy1:
        return False
    inter     = (ix2 - ix1) * (iy2 - iy1)
    face_area = max(1, (fx2 - fx1) * (fy2 - fy1))
    return inter / face_area > 0.30


def _to_qimage(frame: np.ndarray) -> QImage:
    h, w, ch = frame.shape
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()


# ── Worker ────────────────────────────────────────────────────────────────────

class CameraWorker(QThread):
    frame_ready       = pyqtSignal(int, QImage)   # camera_id, annotated frame
    attendance_marked = pyqtSignal(dict)           # log-entry dict
    status_changed    = pyqtSignal(int, str)       # camera_id, status text

    def __init__(
        self,
        cam_key:  str,
        cam_cfg:  dict,
        cooldown: CooldownTracker,
        poster:   AttendancePoster,
        mapper:   RoomScheduleMapper,
    ) -> None:
        super().__init__()
        self._cam_key = cam_key
        self._cam     = cam_cfg
        self._cd      = cooldown
        self._post    = poster
        self._mapper  = mapper
        self._stop    = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        cam_id   = self._cam["id"]
        cam_name = self._cam["name"]

        self.status_changed.emit(cam_id, "Connecting…")

        reader  = StreamReader(self._cam["source"], cam_name)
        reader.start()

        matcher = ScheduleFaceMatcher()

        recog_counter:    dict[str, int]   = {}
        marked_students:  set[str]         = set()
        first_seen:       dict[str, float] = {}  # student_id → time of first detection
        cached_cheat:     list             = []
        infer_count       = 0
        current_schedule_id: int | None    = None

        while not self._stop:
            frame = reader.get_frame()

            if frame is None:
                self.status_changed.emit(cam_id, "No signal")
                time.sleep(0.05)
                continue

            if not reader.connected:
                self.status_changed.emit(cam_id, "Reconnecting…")
                time.sleep(0.5)
                continue

            self.status_changed.emit(cam_id, "Live")

            # ── Resolve active schedule for this camera ────────────────────
            schedule    = self._mapper.get_schedule_for_camera(self._cam_key)
            schedule_id = schedule["schedule_id"] if schedule else None

            # Reset per-student tracking when class changes
            if schedule_id != current_schedule_id:
                marked_students.clear()
                recog_counter.clear()
                current_schedule_id = schedule_id

            # ── YOLO (every N cycles) ──────────────────────────────────────
            if infer_count % cfg.YOLO_EVERY_N == 0:
                fh, fw = frame.shape[:2]
                frame_area = fw * fh
                raw = ModelHub.get_yolo(frame)
                cached_cheat = [
                    d for d in raw
                    if ((d["bbox"][2] - d["bbox"][0]) * (d["bbox"][3] - d["bbox"][1])) / frame_area < 0.80
                ]
                if cfg.TEST_MODE and cached_cheat:
                    for d in cached_cheat:
                        tlog.log("SPOOF", cam_id, student_id="spoof",
                                 notes=f"conf={d.get('conf', 0):.2f}")

            forbidden = [d["bbox"] for d in cached_cheat]

            # ── Image Enhancement (improve detection) ──────────────────────
            detect_frame = frame.copy()
            gray = cv2.cvtColor(detect_frame, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            detect_frame = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)

            # ── InsightFace ────────────────────────────────────────────────
            faces = ModelHub.get_faces(detect_frame)
            infer_count += 1

            draw = frame.copy()

            for d in cached_cheat:
                x1, y1, x2, y2 = d["bbox"]
                roi = frame[y1:y2, x1:x2]
                if roi.size:
                    draw[y1:y2, x1:x2] = cv2.blur(roi, (31, 31))
                cv2.rectangle(draw, (x1, y1), (x2, y2), _RED, 2)
                cv2.putText(draw, "CHEAT", (x1, y1 - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, _RED, 2)

            if not faces:
                time.sleep(0.01)
            else:
                for face in faces:
                    bbox = face.bbox.astype(int)
                    emb  = face.normed_embedding.astype(np.float32)
                    fbox = (bbox[0], bbox[1], bbox[2], bbox[3])

                    if face.det_score < cfg.DET_THRESH:
                        continue

                    if any(_box_overlap(fbox, f) for f in forbidden):
                        x1, y1, x2, y2 = bbox
                        roi = draw[y1:y2, x1:x2]
                        if roi.size:
                            draw[y1:y2, x1:x2] = cv2.blur(roi, (31, 31))
                        continue

                    # ── No active class → don't mark attendance ───────────
                    if schedule_id is None:
                        cv2.rectangle(draw, (bbox[0], bbox[1]), (bbox[2], bbox[3]), _GRAY, 2)
                        cv2.putText(draw, "No Class", (bbox[0], bbox[1] - 8),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, _GRAY, 2)
                        continue

                    # ── Schedule-aware face search ─────────────────────────
                    match = matcher.search_face_in_schedule(emb, schedule_id)

                    if match is None:
                        if cfg.TEST_MODE:
                            best = matcher._indices.search_in_schedule(
                                emb, schedule_id, threshold=1.0, limit=1)
                            best_dist = best[0]["distance"] if best else 0.0
                            tlog.log("UNKNOWN", cam_id, student_id="unknown",
                                     det_score=float(face.det_score),
                                     cosine_distance=best_dist)
                        cv2.rectangle(draw, (bbox[0], bbox[1]), (bbox[2], bbox[3]), _CYAN, 2)
                        cv2.putText(draw, "Unknown", (bbox[0], bbox[1] - 8),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, _CYAN, 2)
                        continue

                    sid  = match["student_id"]
                    name = match["name"]
                    conf = f"{(1 - match['distance']) * 100:.0f}%"

                    if sid in marked_students or not self._cd.can_mark(sid):
                        cv2.rectangle(draw, (bbox[0], bbox[1]), (bbox[2], bbox[3]), _GRAY, 2)
                        cv2.putText(draw, f"{name} ✓", (bbox[0], bbox[1] - 8),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, _GRAY, 2)
                        continue

                    # ── FAST MODE: Mark immediately ────────────────────────
                    if cfg.FAST_MODE:
                        self._post.post_attendance(sid, schedule_id)
                        self._cd.mark(sid)
                        marked_students.add(sid)
                        recog_counter.pop(sid, None)

                        self.attendance_marked.emit({
                            "student_id":  sid,
                            "name":        name,
                            "camera_id":   cam_id,
                            "camera_name": cam_name,
                            "schedule_id": schedule_id,
                            "confidence":  conf,
                            "time":        time.strftime("%H:%M:%S"),
                        })

                        cv2.rectangle(draw, (bbox[0], bbox[1]), (bbox[2], bbox[3]), _GREEN, 2)
                        cv2.putText(draw, f"{name} ✓ {conf}", (bbox[0], bbox[1] - 8),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, _GREEN, 2)
                        continue

                    # ── NORMAL MODE: Require consecutive frames ─────────────
                    recog_counter[sid] = recog_counter.get(sid, 0) + 1
                    count = recog_counter[sid]

                    if cfg.TEST_MODE and count == 1:
                        first_seen[sid] = time.time()
                        tlog.log("FIRST_SEEN", cam_id, student_id=sid,
                                 det_score=float(face.det_score),
                                 cosine_distance=float(match["distance"]))

                    if count >= cfg.REQUIRED_FRAMES:
                        ttfa = time.time() - first_seen.pop(sid, time.time())
                        self._post.post_attendance(sid, schedule_id)
                        self._cd.mark(sid)
                        marked_students.add(sid)
                        recog_counter.pop(sid, None)
                        if cfg.TEST_MODE:
                            tlog.log("MARK", cam_id, student_id=sid,
                                     det_score=float(face.det_score),
                                     cosine_distance=float(match["distance"]),
                                     frames_counted=cfg.REQUIRED_FRAMES,
                                     ttfa_sec=ttfa)

                        self.attendance_marked.emit({
                            "student_id":  sid,
                            "name":        name,
                            "camera_id":   cam_id,
                            "camera_name": cam_name,
                            "schedule_id": schedule_id,
                            "confidence":  conf,
                            "time":        time.strftime("%H:%M:%S"),
                        })

                        cv2.rectangle(draw, (bbox[0], bbox[1]), (bbox[2], bbox[3]), _GREEN, 2)
                        cv2.putText(draw, f"{name} ✓", (bbox[0], bbox[1] - 8),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, _GREEN, 2)
                    else:
                        cv2.rectangle(draw, (bbox[0], bbox[1]), (bbox[2], bbox[3]), _GREEN, 2)
                        cv2.putText(draw, f"{name} ({conf})", (bbox[0], bbox[1] - 8),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, _GREEN, 2)
                        cv2.putText(draw,
                                    f"Verifying {count}/{cfg.REQUIRED_FRAMES}",
                                    (bbox[0], bbox[3] + 18),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, _GREEN, 1)

            self.frame_ready.emit(cam_id, _to_qimage(draw))
            time.sleep(0.01)

        reader.stop()
