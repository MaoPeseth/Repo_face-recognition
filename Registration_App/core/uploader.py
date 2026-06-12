"""
Registration_App/core/uploader.py
===================================
Syncs locally saved students to the cloud Flask server.
Handles offline gracefully and retries when connection is available.
"""

import os
import threading
import time
from typing import Callable, Optional

import numpy as np
import requests

import config
from core.local_db import (
    count_pending,
    get_unsynced,
    mark_error,
    mark_face_synced,
    mark_profile_synced,
)


class CloudUploader:
    """
    Uploads pending student registrations to the cloud.
    Profile data and face embeddings are synced independently.
    """

    def __init__(self, on_sync_done: Optional[Callable] = None):
        self._running = False
        self._thread = None
        self.on_sync_done = on_sync_done

    def start(self):
        """Start background sync thread."""
        self._running = True
        self._thread = threading.Thread(
            target=self._loop,
            daemon=True,
            name="CloudUploader",
        )
        self._thread.start()
        print(f"[Uploader] Background sync started (every {config.SYNC_INTERVAL}s)")

    def stop(self):
        self._running = False

    def sync_now(self) -> dict:
        """Sync all pending profile and face data immediately."""
        return self._do_sync()

    def check_cloud(self) -> bool:
        """Quick ping to check if cloud is reachable."""
        try:
            r = requests.get(f"{config.CLOUD_URL}/health", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    def _loop(self):
        while self._running:
            time.sleep(config.SYNC_INTERVAL)
            if not self._running:
                break
            pending = count_pending()
            if pending > 0:
                print(f"[Uploader] Auto-sync: {pending} pending")
                result = self._do_sync()
                if self.on_sync_done:
                    self.on_sync_done(result)

    def _do_sync(self) -> dict:
        rows = get_unsynced()
        profiles = 0
        faces = 0
        failed = 0
        errors = []

        for row in rows:
            (
                rid, student_id, name_en, name_kh, year, section,
                contact, photo_path, emb_bytes, student_synced, face_synced,
            ) = row

            try:
                if not student_synced:
                    ok, msg = self._upload_student(
                        student_id, name_en, name_kh,
                        year, section, contact, photo_path,
                    )
                    if not ok:
                        raise Exception(f"Student upload: {msg}")
                    mark_profile_synced(rid)
                    profiles += 1
                    print(f"[Uploader] Synced profile: {student_id} ({name_en})")

                if emb_bytes and not face_synced:
                    emb = np.frombuffer(emb_bytes, dtype=np.float32)
                    ok, msg = self._upload_embedding(student_id, name_en, emb)
                    if not ok:
                        raise Exception(f"Embedding upload: {msg}")
                    mark_face_synced(rid)
                    faces += 1
                    print(f"[Uploader] Synced face: {student_id} ({name_en})")

            except requests.exceptions.ConnectionError:
                failed += 1
                errors.append(f"{student_id}: cloud unreachable")
                break
            except requests.exceptions.Timeout:
                failed += 1
                errors.append(f"{student_id}: timeout")
                break
            except Exception as e:
                failed += 1
                err_msg = str(e)
                errors.append(f"{student_id}: {err_msg}")
                mark_error(rid, err_msg)
                print(f"[Uploader] Failed: {student_id} - {err_msg}")

        return {
            "synced": profiles + faces,
            "profiles": profiles,
            "faces": faces,
            "failed": failed,
            "errors": errors,
        }

    def _upload_student(
        self,
        student_id: str,
        name_en: str,
        name_kh: str,
        year: int,
        section: str,
        contact: str,
        photo_path: str,
    ) -> tuple:
        """POST student info to /api/students."""
        files = {}
        try:
            data = {
                "student_id": student_id,
                "name_en": name_en,
                "name_kh": name_kh or "",
                "year": str(year) if year else "",
                "section": section or "",
                "contact": contact or "",
            }

            if photo_path and os.path.exists(photo_path):
                files["picture"] = open(photo_path, "rb")

            if files:
                resp = requests.post(
                    f"{config.CLOUD_URL}/api/students",
                    data=data,
                    files=files,
                    timeout=config.CLOUD_TIMEOUT,
                )
            else:
                resp = requests.post(
                    f"{config.CLOUD_URL}/api/students",
                    json=data,
                    timeout=config.CLOUD_TIMEOUT,
                )

            try:
                result = resp.json()
            except Exception:
                result = {}

            if resp.status_code in (200, 201, 409):
                return True, result.get("message", "ok")
            return False, result.get("message", f"HTTP {resp.status_code}")
        finally:
            if files:
                files["picture"].close()

    def _upload_embedding(
        self,
        student_id: str,
        name_en: str,
        embedding: np.ndarray,
    ) -> tuple:
        """POST face embedding to /api/embeddings/register."""
        resp = requests.post(
            f"{config.CLOUD_URL}/api/embeddings/register",
            json={
                "student_id": student_id,
                "name_en": name_en,
                "embedding": embedding.tolist(),
            },
            timeout=config.CLOUD_TIMEOUT,
        )
        try:
            result = resp.json()
        except Exception:
            result = {}
        if resp.status_code in (200, 201, 409):
            return True, result.get("message", "ok")
        return False, result.get("message", f"HTTP {resp.status_code}")
