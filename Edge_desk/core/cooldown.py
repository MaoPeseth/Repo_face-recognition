"""
core/cooldown.py
Prevents the same student from being marked present more than once per
cooldown window.  Thread-safe (all CameraWorkers share one instance).
"""

import time
import threading

import config as cfg


class CooldownTracker:
    def __init__(self) -> None:
        self._lock: threading.Lock    = threading.Lock()
        self._last: dict[str, float]  = {}   # student_id → epoch seconds
        self._time_offset: float      = 0.0  # server_time - local_time

    def set_server_time_offset(self, offset: float) -> None:
        """Update the server time offset (server_time - local_time)."""
        with self._lock:
            self._time_offset = offset

    def can_mark(self, student_id: str) -> bool:
        with self._lock:
            ts = self._last.get(student_id)
            if ts is None:
                return True
            # Use server time for comparison
            current_server_time = time.time() + self._time_offset
            return (current_server_time - ts) > (cfg.COOLDOWN_MINUTES * 60)

    def mark(self, student_id: str) -> None:
        with self._lock:
            # Store timestamp using server time
            self._last[student_id] = time.time() + self._time_offset

    def reset(self, student_id: str) -> None:
        with self._lock:
            self._last.pop(student_id, None)

    def clear(self) -> None:
        with self._lock:
            self._last.clear()
