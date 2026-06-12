"""
ui/main_window.py
Main application window.
Assembles HeaderBar + CameraGrid + LogPanel, then loads models in a
background thread before starting one CameraWorker per camera.
"""

import threading

import redis as rlib
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout

import config as cfg
from core.models import ModelHub
from core.cooldown import CooldownTracker
from core.poster import AttendancePoster
from core.camera_worker import CameraWorker
from core.sync_embeddings import get_server_time_offset
from core.sync_schedules import ScheduleSync
from core.sync_embeddings_organized import OrganizedEmbeddingSync
from core.room_scheduler_mapper import RoomScheduleMapper
from ui.header_bar import HeaderBar
from ui.camera_grid import CameraGrid
from ui.log_panel import LogPanel


class MainWindow(QMainWindow):
    _models_loaded = pyqtSignal(bool)   # emitted from loader thread → main thread safe

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Edge Attendance Monitor")
        self.setMinimumSize(1280, 780)
        self.setStyleSheet("QMainWindow { background:#0d0f14; }")

        self._workers:       list[CameraWorker]          = []
        self._poster:        AttendancePoster | None      = None
        self._schedule_sync: ScheduleSync | None          = None
        self._emb_sync:      OrganizedEmbeddingSync | None = None
        self._mapper:        RoomScheduleMapper | None    = None

        self._build_ui()
        self._models_loaded.connect(self._on_models_ready)
        self._start_model_load()

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._header = HeaderBar()
        root.addWidget(self._header)

        body     = QWidget()
        body_lay = QHBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 0, 0)
        body_lay.setSpacing(0)

        self._grid = CameraGrid(list(cfg.CAMERAS.values()))
        body_lay.addWidget(self._grid, 1)

        div = QWidget()
        div.setFixedWidth(1)
        div.setStyleSheet("background:#23263a;")
        body_lay.addWidget(div)

        self._log = LogPanel()
        body_lay.addWidget(self._log)

        root.addWidget(body, 1)

    # ── Model loading ──────────────────────────────────────────────────────────

    def _start_model_load(self) -> None:
        def _load() -> None:
            ModelHub.load()

            # Sync today's schedules from cloud (with SQLite offline fallback)
            self._schedule_sync = ScheduleSync()
            self._schedule_sync.start()

            # Build camera → room → schedule mapping
            self._mapper = RoomScheduleMapper()
            self._mapper.build_mapping(self._schedule_sync.get_schedules(), cfg.CAMERAS)

            # Sync embeddings organized per schedule into Redis HNSW indices
            self._emb_sync = OrganizedEmbeddingSync(self._schedule_sync.get_schedules)
            self._emb_sync.start()

            redis_ok = False
            try:
                r = rlib.Redis(host=cfg.REDIS_HOST, port=cfg.REDIS_PORT, decode_responses=False)
                r.ping()
                redis_ok = True
            except Exception:
                pass

            self._models_loaded.emit(redis_ok)

        threading.Thread(target=_load, daemon=True, name="ModelLoader").start()

    def _on_models_ready(self, redis_ok: bool) -> None:
        self._header.chip_insight.set_state("ready" if ModelHub.face_model   else "error")
        self._header.chip_yolo.set_state(   "ready" if ModelHub.yolo_enabled else "error")
        self._header.chip_redis.set_state(  "ready" if redis_ok              else "error")

        cooldown     = CooldownTracker()
        self._poster = AttendancePoster()

        server_offset = get_server_time_offset()
        cooldown.set_server_time_offset(server_offset)
        print(f"[Main] Cooldown tracker updated with server time offset: {server_offset:.2f}s")

        for cam_key, cam_cfg in cfg.CAMERAS.items():
            w = CameraWorker(cam_key, cam_cfg, cooldown, self._poster, self._mapper)
            w.frame_ready.connect(self._grid.update_frame)
            w.attendance_marked.connect(self._log.add_entry)
            w.status_changed.connect(self._grid.set_status)
            self._workers.append(w)
            w.start()

    # ── Shutdown ───────────────────────────────────────────────────────────────

    def closeEvent(self, event: QCloseEvent) -> None:
        for w in self._workers:
            w.stop()
        for w in self._workers:
            w.wait(2000)
        if self._poster:
            self._poster.shutdown()
        if self._emb_sync:
            self._emb_sync.stop()
        if self._schedule_sync:
            self._schedule_sync.stop()
        event.accept()
