"""
core/schedule_face_matcher.py
Schedule-aware face matcher for edge recognition.
"""

import numpy as np

import config as cfg
from core.redis_schedule_indices import ScheduleIndicesManager


class ScheduleFaceMatcher:
    """Search a detected face only inside one schedule's Redis HNSW index."""

    def __init__(self) -> None:
        self._indices = ScheduleIndicesManager()

    def search_face_in_schedule(self, embedding: np.ndarray, schedule_id: int) -> dict | None:
        matches = self._indices.search_in_schedule(
            embedding,
            schedule_id=int(schedule_id),
            threshold=cfg.SIMILARITY_THRESHOLD,
            limit=1,
        )
        return matches[0] if matches else None
