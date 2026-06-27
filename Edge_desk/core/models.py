"""
core/models.py
Shared model hub — loads InsightFace and YOLO once at startup.
All CameraWorker threads call get_faces() / get_yolo() through the same lock
so models are never called concurrently (they are not thread-safe internally).
"""

import os
import threading

import numpy as np

import config as cfg


class ModelHub:
    """Call ModelHub.load() once on startup; then use get_faces() / get_yolo()."""

    _lock        = threading.Lock()
    face_model   = None
    yolo_model   = None
    yolo_enabled = False

    # ── Startup ────────────────────────────────────────────────────────────────

    @classmethod
    def load(cls) -> None:
        cls._load_insightface()
        cls._load_yolo()

    @classmethod
    def _load_insightface(cls) -> None:
        import insightface
        app = insightface.app.FaceAnalysis(
            name=cfg.INSIGHTFACE_MODEL,
            providers=["CPUExecutionProvider"],
        )
        app.prepare(ctx_id=0, det_size=cfg.DET_SIZE, det_thresh=cfg.DET_THRESH)
        cls.face_model = app
        print("[ModelHub] InsightFace ready")

    @classmethod
    def _load_yolo(cls) -> None:
        if not cfg.YOLO_ENABLED:
            print("[ModelHub] YOLO disabled via config")
            return
        if not os.path.exists(cfg.YOLO_MODEL_PATH):
            print(f"[ModelHub] YOLO model not found at {cfg.YOLO_MODEL_PATH!r}, skipping")
            return
        try:
            from ultralytics import YOLO
            cls.yolo_model   = YOLO(cfg.YOLO_MODEL_PATH)
            cls.yolo_enabled = True
            print("[ModelHub] YOLO ready")
        except Exception as e:
            print(f"[ModelHub] YOLO load failed: {e}")

    # ── Inference (thread-safe) ────────────────────────────────────────────────

    @classmethod
    def get_faces(cls, frame: np.ndarray) -> list:
        with cls._lock:
            return cls.face_model.get(frame)

    @classmethod
    def get_yolo(cls, frame: np.ndarray) -> list:
        """Returns list of {bbox: (x1,y1,x2,y2), conf: float, cls: int} dicts."""
        if not cls.yolo_enabled or cls.yolo_model is None:
            return []
        with cls._lock:
            try:
                results = cls.yolo_model.predict(frame, conf=cfg.YOLO_CONF, iou=cfg.YOLO_IOU, imgsz=cfg.YOLO_IMGSZ, verbose=False)
                dets = []
                for r in results:
                    for box in r.boxes:
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        dets.append({
                            "bbox": (x1, y1, x2, y2),
                            "conf": float(box.conf[0]),
                            "cls":  int(box.cls[0]),
                        })
                return dets
            except Exception as e:
                print(f"[ModelHub] YOLO inference error: {e}")
                return []
