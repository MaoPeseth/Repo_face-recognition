"""
core/stream_reader.py
Dedicated capture thread per camera.
Keeps a rolling latest-frame buffer so the inference thread never blocks on I/O.
Automatically reconnects on stream drop.
"""

import time
import threading

import cv2
import numpy as np


class StreamReader(threading.Thread):
    def __init__(self, source: str, name: str = "") -> None:
        super().__init__(daemon=True, name=f"StreamReader-{name}")
        self._source    = source
        self._frame     = None
        self._lock      = threading.Lock()
        self._stop      = threading.Event()
        self.connected  = False

    # ── Public API ─────────────────────────────────────────────────────────────

    def get_frame(self) -> np.ndarray | None:
        with self._lock:
            return self._frame.copy() if self._frame is not None else None

    def stop(self) -> None:
        self._stop.set()

    # ── Thread body ────────────────────────────────────────────────────────────

    def run(self) -> None:
        src = int(self._source) if self._source.isdigit() else self._source
        cap: cv2.VideoCapture | None = None

        while not self._stop.is_set():
            if cap is None or not cap.isOpened():
                self.connected = False
                import sys
                _NETWORK_PROTOCOLS = ("rtsp://", "rtsps://", "rtmp://", "udp://", "http://", "https://", "rtp://")
                if isinstance(src, str) and src.lower().startswith(_NETWORK_PROTOCOLS):
                    flags = cv2.CAP_FFMPEG   # network streams need FFmpeg
                elif sys.platform == "win32":
                    flags = cv2.CAP_DSHOW    # local camera on Windows
                else:
                    flags = cv2.CAP_ANY
                cap = cv2.VideoCapture(src, flags)
                if not cap.isOpened():
                    time.sleep(3)
                    continue
                self.connected = True

            ok, frame = cap.read()
            if not ok:
                cap.release()
                cap            = None
                self.connected = False
                time.sleep(1)
                continue

            with self._lock:
                self._frame = frame

        if cap is not None:
            cap.release()
