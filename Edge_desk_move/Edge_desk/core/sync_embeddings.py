"""
core/sync_embeddings.py
Syncs face embeddings from the cloud to the local Redis HNSW cache.
Runs once on startup then every SYNC_INTERVAL seconds (default 5 min).
Falls back to the existing local cache if the cloud is unreachable.
"""

import base64
import threading
import time

import numpy as np
import redis
import requests

import config as cfg

_SYNC_INTERVAL = 300   # seconds between syncs
_VECTOR_DIM    = 512
_INDEX_NAME    = "idx:faces"

# Global server time offset (server_time - local_time)
_time_offset = 0.0
_time_lock = threading.Lock()


def _ensure_hnsw_index(r: redis.Redis) -> None:
    try:
        r.execute_command(
            "FT.CREATE", _INDEX_NAME,
            "ON", "HASH",
            "PREFIX", "1", "person:",
            "SCHEMA",
            "name",      "TEXT",
            "embedding", "VECTOR", "HNSW", "6",
            "TYPE", "FLOAT32",
            "DIM", _VECTOR_DIM,
            "DISTANCE_METRIC", "COSINE",
        )
        print("[Sync] HNSW index created")
    except redis.ResponseError as e:
        if "Index already exists" not in str(e):
            raise


def _fetch_embeddings() -> tuple[list[dict], float] | tuple[None, None]:
    """
    GET /api/embeddings/all from the cloud.
    Returns (list of embeddings, server_timestamp) or (None, None) on error.
    Embeddings list contains {key, student_id, name, embedding: bytes}.
    """
    headers: dict = {"Content-Type": "application/json"}
    if cfg.API_KEY:
        headers["X-API-Key"] = cfg.API_KEY
    try:
        resp = requests.get(
            f"{cfg.FLASK_BASE_URL}/api/embeddings/all",
            headers=headers,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("success"):
            print(f"[Sync] Cloud error: {data.get('message')}")
            return None, None
        server_timestamp = float(data.get("timestamp", time.time()))
        entries = []
        for item in data["embeddings"]:
            entries.append({
                "key":        item["key"],
                "student_id": item["student_id"],
                "name":       item["name"],
                "embedding":  base64.b64decode(item["embedding"]),
            })
        return entries, server_timestamp
    except Exception as e:
        print(f"[Sync] Cloud unreachable: {e}")
        return None, None


def _write_to_redis(r: redis.Redis, entries: list[dict]) -> None:
    local_keys  = {k.decode() if isinstance(k, bytes) else k for k in r.keys("person:*")}
    cloud_keys  = {f"person:{e['key']}" for e in entries}

    pipe = r.pipeline(transaction=False)
    for entry in entries:
        pipe.hset(f"person:{entry['key']}", mapping={
            "student_id": entry["student_id"],
            "name":       entry["name"],
            "embedding":  entry["embedding"],
        })
    pipe.execute()

    for key in local_keys - cloud_keys:
        r.delete(key)
        print(f"[Sync] Removed stale key: {key}")

    print(f"[Sync] {len(entries)} embeddings synced ({len(local_keys - cloud_keys)} removed)")


def _sync_once(r: redis.Redis) -> bool:
    global _time_offset
    entries, server_ts = _fetch_embeddings()
    if entries is None:
        local_count = len(r.keys("person:*"))
        print(f"[Sync] Using local cache ({local_count} embeddings)")
        return False
    _write_to_redis(r, entries)
    # Update global time offset
    with _time_lock:
        _time_offset = server_ts - time.time()
        print(f"[Sync] Time offset updated: {_time_offset:.2f}s")
    return True


def get_server_time_offset() -> float:
    """Return the current server time offset (server_time - local_time)."""
    with _time_lock:
        return _time_offset


class EmbeddingSync:
    """
    Sync face embeddings from the cloud to local Redis.
    Call start() once; it runs the initial sync immediately then
    continues in the background every _SYNC_INTERVAL seconds.
    Call stop() on application shutdown.
    """

    def __init__(self) -> None:
        self._r    = redis.Redis(host=cfg.REDIS_HOST, port=cfg.REDIS_PORT, decode_responses=False)
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="EmbeddingSync"
        )

    def start(self) -> None:
        _ensure_hnsw_index(self._r)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        _sync_once(self._r)  # Initial sync on first run
        while not self._stop.wait(_SYNC_INTERVAL):
            _sync_once(self._r)
