"""
ui/main_window.py
Main application window.
Page 0 (stack) — CameraGrid: 2×2 overview of all room cards
Page 1 (stack) — RoomDetailView: full feed + log for the selected room
"""

import threading

import redis as rlib
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QCloseEvent, QImage
from PyQt6.QtWidgets import QMainWindow, QStackedWidget, QVBoxLayout, QWidget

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
from ui.room_detail import RoomDetailView


class MainWindow(QMainWindow):
    _models_loaded = pyqtSignal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("FaceTrack Edge")
        self.setMinimumSize(1280, 780)
        self.setStyleSheet("QMainWindow { background:#080c14; }")

        self._workers:       list[CameraWorker]           = []
        self._poster:        AttendancePoster | None       = None
        self._schedule_sync: ScheduleSync | None           = None
        self._emb_sync:      OrganizedEmbeddingSync | None = None
        self._mapper:        RoomScheduleMapper | None     = None
        self._detail_cam_id: int                           = -1
        # Buffer attendance events per camera so replaying into log works
        # when user opens a room after attendance was already marked.
        self._attendance_log: dict[int, list[dict]]        = {}

        self._build_ui()
        self._models_loaded.connect(self._on_models_ready)
        self._start_model_load()

    # ── UI construction ────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._header = HeaderBar()
        root.addWidget(self._header)

        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:#080c14;")

        self._grid   = CameraGrid(list(cfg.CAMERAS.values()))
        self._detail = RoomDetailView()

        self._stack.addWidget(self._grid)    # index 0
        self._stack.addWidget(self._detail)  # index 1

        # Signals
        self._grid.room_selected.connect(self._open_room)
        self._detail.back_clicked.connect(self._close_room)
        self._header.theme_toggled.connect(self._on_theme_change)

        # Refresh schedule card every 60s so it updates when a class starts/ends
        self._sched_timer = QTimer(self)
        self._sched_timer.setInterval(60_000)
        self._sched_timer.timeout.connect(self._auto_refresh_schedule)
        self._sched_timer.start()

        root.addWidget(self._stack, 1)

    # ── Navigation ─────────────────────────────────────────────────────────

    def _open_room(self, cam_id: int) -> None:
        cam_cfg = next(
            (c for c in cfg.CAMERAS.values() if c["id"] == cam_id), None
        )
        if cam_cfg is None:
            return
        self._detail_cam_id = cam_id
        self._detail.set_camera(cam_cfg)
        self._header.set_page_title(cam_cfg["name"])

        # Wire active schedule into the sidebar card
        self._refresh_detail_schedule(cam_cfg)

        # Replay any attendance events that fired while on the overview
        for entry in self._attendance_log.get(cam_id, []):
            self._detail.add_entry(entry)

        self._stack.setCurrentIndex(1)

    def _refresh_detail_schedule(self, cam_cfg: dict) -> None:
        """Update the Active Schedule card in the detail view from the mapper."""
        if self._mapper is None:
            return
        cam_key  = next(
            (k for k, v in cfg.CAMERAS.items() if v["id"] == cam_cfg["id"]), None
        )
        schedule = self._mapper.get_schedule_for_camera(cam_key) if cam_key else None
        if schedule:
            subject   = schedule.get("subject_name", "—")
            year      = schedule.get("year", "")
            section   = schedule.get("section", "")
            meta      = f"Year {year}{section}" if year else "—"
            start     = str(schedule.get("start_time", ""))[:5]
            end       = str(schedule.get("end_time",   ""))[:5]
            time_range = f"{start} – {end}" if start and end else ""
            self._detail.set_schedule(subject, meta, time_range)
        else:
            self._detail.set_schedule("No active class", "—", "")

    def _auto_refresh_schedule(self) -> None:
        """Called every 60s — refreshes schedule card if room detail is open."""
        if self._stack.currentIndex() == 1 and self._detail_cam_id >= 0:
            cam_cfg = next(
                (c for c in cfg.CAMERAS.values() if c["id"] == self._detail_cam_id), None
            )
            if cam_cfg:
                self._refresh_detail_schedule(cam_cfg)

    def _on_theme_change(self) -> None:
        from ui.theme import Theme
        self.setStyleSheet(f"QMainWindow {{ background:{Theme.c('bg')}; }}")
        self._stack.setStyleSheet(f"background:{Theme.c('bg')};")
        self._grid.refresh_theme()
        self._detail.refresh_theme()

    def _close_room(self) -> None:
        self._detail_cam_id = -1
        self._header.set_page_title("Overview")
        self._stack.setCurrentIndex(0)

    # ── Signal routers (always connected; filter by current detail cam) ────

    def _route_frame(self, cam_id: int, qimg: QImage) -> None:
        self._grid.update_frame(cam_id, qimg)
        if (self._stack.currentIndex() == 1
                and cam_id == self._detail_cam_id):
            self._detail.update_frame(qimg)

    def _route_status(self, cam_id: int, text: str) -> None:
        self._grid.set_status(cam_id, text)
        if (self._stack.currentIndex() == 1
                and cam_id == self._detail_cam_id):
            self._detail.set_status(text)

    def _route_attendance(self, entry: dict) -> None:
        cam_id = entry.get("camera_id", -1)

        # Always buffer so opening the room later shows history
        if cam_id not in self._attendance_log:
            self._attendance_log[cam_id] = []
        self._attendance_log[cam_id].append(entry)

        self._grid.on_attendance(cam_id)
        if (self._stack.currentIndex() == 1
                and cam_id == self._detail_cam_id):
            self._detail.add_entry(entry)

    # ── Model loading ──────────────────────────────────────────────────────

    def _start_model_load(self) -> None:
        def _load() -> None:
            ModelHub.load()

            self._schedule_sync = ScheduleSync()
            self._schedule_sync.start()

            self._mapper = RoomScheduleMapper()
            self._mapper.build_mapping(
                self._schedule_sync.get_schedules(), cfg.CAMERAS
            )

            self._emb_sync = OrganizedEmbeddingSync(
                self._schedule_sync.get_schedules
            )
            self._emb_sync.start()

            redis_ok = False
            try:
                r = rlib.Redis(
                    host=cfg.REDIS_HOST,
                    port=cfg.REDIS_PORT,
                    decode_responses=False,
                )
                r.ping()
                redis_ok = True
            except Exception:
                pass

            self._models_loaded.emit(redis_ok)

        threading.Thread(target=_load, daemon=True, name="ModelLoader").start()

    def _on_models_ready(self, redis_ok: bool) -> None:
        self._header.chip_insight.set_state(
            "ready" if ModelHub.face_model   else "error"
        )
        self._header.chip_yolo.set_state(
            "ready" if ModelHub.yolo_enabled else "error"
        )
        self._header.chip_redis.set_state("ready" if redis_ok else "error")

        cooldown      = CooldownTracker()
        self._poster  = AttendancePoster()
        server_offset = get_server_time_offset()
        cooldown.set_server_time_offset(server_offset)

        for cam_key, cam_cfg in cfg.CAMERAS.items():
            w = CameraWorker(
                cam_key, cam_cfg, cooldown, self._poster, self._mapper
            )
            w.frame_ready.connect(self._route_frame)
            w.attendance_marked.connect(self._route_attendance)
            w.status_changed.connect(self._route_status)
            self._workers.append(w)
            w.start()

    # ── Shutdown ───────────────────────────────────────────────────────────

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
