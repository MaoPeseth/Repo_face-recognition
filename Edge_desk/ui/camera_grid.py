"""
ui/camera_grid.py
Overview page: clickable room cards in a 2×2 grid.
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QImage, QPixmap, QCursor
from PyQt6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel,
    QSizePolicy, QVBoxLayout, QWidget,
)

from ui.theme import Theme


class RoomCard(QFrame):
    clicked = pyqtSignal(int)

    def __init__(self, cam_cfg: dict) -> None:
        super().__init__()
        self._cam_id   = cam_cfg["id"]
        self._count    = 0
        self._cam_cfg  = cam_cfg
        self._cur_status = "Connecting…"
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setMinimumSize(300, 240)
        self._build()

    def _build(self) -> None:
        t = Theme
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header row
        self._hdr = QWidget()
        self._hdr.setFixedHeight(46)
        hlay = QHBoxLayout(self._hdr)
        hlay.setContentsMargins(14, 0, 14, 0)

        self._name_lbl = QLabel(self._cam_cfg["name"])
        self._name_lbl.setFont(QFont("Segoe UI Semibold", 11))

        self._pill = QLabel("○ Connecting")
        self._pill.setFont(QFont("Segoe UI", 8))

        hlay.addWidget(self._name_lbl)
        hlay.addStretch()
        hlay.addWidget(self._pill)
        root.addWidget(self._hdr)

        # Video thumbnail
        self._video = QLabel()
        self._video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._video.setFont(QFont("Segoe UI", 11))
        self._video.setText("No Signal")
        self._video.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        root.addWidget(self._video, 1)

        # Footer
        self._ftr = QWidget()
        self._ftr.setFixedHeight(40)
        flay = QHBoxLayout(self._ftr)
        flay.setContentsMargins(14, 0, 14, 0)

        self._loc_lbl = QLabel(self._cam_cfg.get("location", "—"))
        self._loc_lbl.setFont(QFont("Segoe UI", 8))

        self._count_lbl = QLabel("0 today")
        self._count_lbl.setFont(QFont("Segoe UI Semibold", 8))
        self._count_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        flay.addWidget(self._loc_lbl)
        flay.addStretch()
        flay.addWidget(self._count_lbl)
        root.addWidget(self._ftr)

        self._apply_colors()

    def _apply_colors(self) -> None:
        t = Theme
        self.setStyleSheet(
            f"QFrame {{ background:{t.c('surface')}; border:1px solid {t.c('border')};"
            f"border-radius:14px; }}"
            f"QFrame:hover {{ border-color:{t.c('accent')}55; background:{t.c('surface2')}; }}"
        )
        self._hdr.setStyleSheet(
            f"background:transparent; border-bottom:1px solid {t.c('border')};"
        )
        self._name_lbl.setStyleSheet(f"color:{t.c('text')};")
        self._video.setStyleSheet(
            f"background:{t.c('video_bg')}; color:{t.c('text_muted')};"
        )
        self._ftr.setStyleSheet(
            f"background:{t.c('footer_bg')}; border-top:1px solid {t.c('border')};"
            f"border-bottom-left-radius:14px; border-bottom-right-radius:14px;"
        )
        self._loc_lbl.setStyleSheet(f"color:{t.c('text3')};")
        self._count_lbl.setStyleSheet(f"color:{t.c('accent')};")
        self.set_status(self._cur_status)   # repaint pill

    def refresh_theme(self) -> None:
        self._apply_colors()

    # ── Public API ─────────────────────────────────────────────────────────

    def update_frame(self, qimg: QImage) -> None:
        pix = QPixmap.fromImage(qimg).scaled(
            self._video.width(), self._video.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._video.setPixmap(pix)

    def set_status(self, text: str) -> None:
        self._cur_status = text
        t = Theme
        if text == "Live":
            self._pill.setText("● Live")
            self._pill.setStyleSheet(
                f"background:{t.c('accent_dim')}; color:{t.c('accent')};"
                f"border:1px solid {t.c('accent_border')}; border-radius:10px; padding:2px 10px;"
            )
        elif text == "Offline":
            self._pill.setText("● Offline")
            self._pill.setStyleSheet(
                f"background:{t.c('error_dim')}; color:{t.c('error')};"
                f"border:1px solid {t.c('error_border')}; border-radius:10px; padding:2px 10px;"
            )
        else:
            self._pill.setText(f"○ {text}")
            self._pill.setStyleSheet(
                f"background:{t.c('warn_dim')}; color:{t.c('warn')};"
                f"border:1px solid {t.c('warn_border')}; border-radius:10px; padding:2px 10px;"
            )

    def increment_count(self) -> None:
        self._count += 1
        self._count_lbl.setText(f"{self._count} today")

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self._cam_id)


class CameraGrid(QWidget):
    room_selected = pyqtSignal(int)

    def __init__(self, cameras: list) -> None:
        super().__init__()
        self._cameras = cameras
        self._tiles: dict[int, RoomCard] = {}
        self._build()

    def _build(self) -> None:
        t = Theme
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(14)

        # Section heading
        title_row = QHBoxLayout()
        self._title_lbl = QLabel("Rooms")
        self._title_lbl.setFont(QFont("Segoe UI Black", 15))

        self._sub_lbl = QLabel("Click a room to open full view")
        self._sub_lbl.setFont(QFont("Segoe UI", 9))

        title_row.addWidget(self._title_lbl)
        title_row.addSpacing(12)
        title_row.addWidget(self._sub_lbl)
        title_row.addStretch()
        outer.addLayout(title_row)

        grid_w = QWidget()
        layout = QGridLayout(grid_w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        positions = [(0, 0), (0, 1), (1, 0), (1, 1)]
        for cam, pos in zip(self._cameras, positions):
            tile = RoomCard(cam)
            tile.clicked.connect(self.room_selected)
            self._tiles[cam["id"]] = tile
            layout.addWidget(tile, pos[0], pos[1])

        outer.addWidget(grid_w, 1)
        self._apply_colors()

    def _apply_colors(self) -> None:
        t = Theme
        self.setStyleSheet(f"background:{t.c('bg')};")
        self._title_lbl.setStyleSheet(f"color:{t.c('text')};")
        self._sub_lbl.setStyleSheet(f"color:{t.c('text3')};")

    def refresh_theme(self) -> None:
        self._apply_colors()
        for tile in self._tiles.values():
            tile.refresh_theme()

    # ── Signal routing ─────────────────────────────────────────────────────

    def update_frame(self, cam_id: int, qimg: QImage) -> None:
        if cam_id in self._tiles:
            self._tiles[cam_id].update_frame(qimg)

    def set_status(self, cam_id: int, text: str) -> None:
        if cam_id in self._tiles:
            self._tiles[cam_id].set_status(text)

    def on_attendance(self, cam_id: int) -> None:
        if cam_id in self._tiles:
            self._tiles[cam_id].increment_count()
