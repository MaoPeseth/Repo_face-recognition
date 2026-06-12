"""
core/sync_embeddings_organized.py
Fetches embeddings per schedule and stores them in schedule-specific Redis keys.
"""

import base64
import threading
import time
from typing import Callable, Iterable

import numpy as np
import requests

import config as cfg
from core.redis_schedule_indices import ScheduleIndicesManager


def _headers() -> dict:
    headers = {"Content-Type": "application/json"}
    if cfg.API_KEY:
        headers["X-API-Key"] = cfg.API_KEY
    return headers


def _decode_embedding(value: str | bytes) -> np.ndarray:
    raw = base64.b64decode(value) if isinstance(value, str) else value
    return np.frombuffer(raw, dtype=np.float32)


def fetch_embeddings_for_schedule(schedule_id: int) -> tuple[list[dict] | None, float | None]:
    try:
        resp = requests.get(
            f"{cfg.FLASK_BASE_URL}/api/embeddings/for-schedule/{schedule_id}",
            headers=_headers(),
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("success"):
            print(f"[ScheduleEmbeddings] Cloud error for schedule {schedule_id}: {data.get('message')}")
            return None, None

        entries = []
        for item in data.get("embeddings", []):
            embedding = _decode_embedding(item["embedding"])
            if embedding.size != 512:
                print(f"[ScheduleEmbeddings] Skipping {item.get('student_id')} with invalid vector size {embedding.size}")
                continue
            entries.append({
                "student_id": item["student_id"],
                "name": item.get("name") or item.get("name_en") or item["student_id"],
                "embedding": embedding.astype(np.float32),
            })
        return entries, float(data.get("timestamp", time.time()))
    except Exception as e:
        print(f"[ScheduleEmbeddings] Fetch failed for schedule {schedule_id}: {e}")
        return None, None


class OrganizedEmbeddingSync:
    """Sync and index embeddings for the schedules currently known by ScheduleSync."""

    def __init__(self, schedules_provider: Callable[[], Iterable[dict]]) -> None:
        self._schedules_provider = schedules_provider
        self._indices = ScheduleIndicesManager()
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="OrganizedEmbeddingSync"
        )

    def start(self) -> None:
        self.sync_once()
        self._thread.start()
        print("[ScheduleEmbeddings] OrganizedEmbeddingSync started")

    def stop(self) -> None:
        self._stop.set()

    def sync_once(self) -> bool:
        schedules = list(self._schedules_provider())
        synced = 0
        for schedule in schedules:
            schedule_id = schedule.get("schedule_id")
            if not schedule_id:
                continue

            entries, _ = fetch_embeddings_for_schedule(int(schedule_id))
            if entries is None:
                continue

            self._indices.delete_schedule_embeddings(int(schedule_id))
            self._indices.create_schedule_index(int(schedule_id), len(entries))

            stored = 0
            for entry in entries:
                if self._indices.store_embedding_in_schedule(
                    int(schedule_id),
                    str(entry["student_id"]),
                    str(entry["name"]),
                    entry["embedding"],
                ):
                    stored += 1

            synced += 1
            print(f"[ScheduleEmbeddings] Schedule {schedule_id}: {stored}/{len(entries)} embeddings stored")

        return synced > 0

    def _run(self) -> None:
        while not self._stop.wait(cfg.SCHEDULE_SYNC_INTERVAL):
            self.sync_once()
