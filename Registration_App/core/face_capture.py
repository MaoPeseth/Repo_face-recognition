"""
Registration_App/core/face_capture.py
=======================================
OpenCV + InsightFace face capture pipeline.
Runs entirely locally — no HTTP calls.
"""

import cv2
import numpy as np
from dataclasses import dataclass
from typing import Optional, Tuple
from config import FACE_DET_SIZE, FACE_CTX_ID, FACE_DET_SCORE


@dataclass
class FaceResult:
    detected:   bool
    embedding:  Optional[np.ndarray]  # 512-dim L2-normalised
    bbox:       Optional[Tuple[int, int, int, int]]  # x1,y1,x2,y2
    det_score:  float
    message:    str


class FaceCapture:
    """
    Wraps InsightFace for registration.
    Loaded once, reused for all captures.
    """

    def __init__(self):
        self._app = None
        self._loaded = False

    def load(self) -> bool:
        """Load InsightFace model. Returns True on success."""
        try:
            from insightface.app import FaceAnalysis
            self._app = FaceAnalysis(
                name="buffalo_sc",
                providers=["CPUExecutionProvider"]
            )
            self._app.prepare(
                ctx_id=FACE_CTX_ID,
                det_size=FACE_DET_SIZE
            )
            self._loaded = True
            print("[FaceCapture] InsightFace buffalo_sc loaded")
            return True
        except Exception as e:
            print(f"[FaceCapture] Load error: {e}")
            return False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def process_frame(self, frame: np.ndarray) -> FaceResult:
        """
        Extract face embedding from a BGR frame.
        Returns FaceResult with embedding if face detected.
        """
        if not self._loaded:
            return FaceResult(False, None, None, 0.0, "Model not loaded")

        try:
            faces = self._app.get(frame)
        except Exception as e:
            return FaceResult(False, None, None, 0.0, f"Detection error: {e}")

        if not faces:
            return FaceResult(False, None, None, 0.0, "No face detected")

        # Use the face with highest detection score
        face = max(faces, key=lambda f: float(f.det_score))
        score = float(face.det_score)

        if score < FACE_DET_SCORE:
            return FaceResult(
                False, None, None, score,
                f"Face too unclear (score: {score:.2f})"
            )

        if len(faces) > 1:
            return FaceResult(
                False, None, None, score,
                f"Multiple faces detected ({len(faces)}) — one person only"
            )

        # Extract bbox
        b = face.bbox.astype(int)
        bbox = (b[0], b[1], b[2], b[3])

        # Get L2-normalised embedding
        emb = face.normed_embedding.astype(np.float32)

        return FaceResult(
            detected=True,
            embedding=emb,
            bbox=bbox,
            det_score=score,
            message=f"Face detected ✓ (score: {score:.2f})"
        )

    def process_frame_rgb(self, rgb_frame: np.ndarray) -> FaceResult:
        """Same as process_frame but accepts RGB input (from Qt)."""
        bgr = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
        return self.process_frame(bgr)


def average_embeddings(embeddings: list) -> np.ndarray:
    """
    Average a list of 512-dim embeddings and L2-normalise the result.
    This produces a more robust representation than any single frame.
    """
    if not embeddings:
        raise ValueError("No embeddings to average")

    stack = np.stack(embeddings, axis=0)      # (N, 512)
    avg   = stack.mean(axis=0)                 # (512,)

    # L2 normalise
    norm = np.linalg.norm(avg)
    if norm > 0:
        avg = avg / norm

    return avg.astype(np.float32)
