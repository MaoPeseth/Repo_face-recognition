"""
ui/camera_grid.py
2 × 2 grid of camera feed tiles with per-tile status labels.
"""

from PyQt6.QtWidgets import (
    QWidget, QGridLayout, QHBoxLayout, QVBoxLayout, QLabel, QFrame,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QImage, QPixmap


_TILE_STYLE = """
QFrame {
    background: #13161e;
    border: 1px solid #23263a;
    border-radius: 8px;
}
"""
_CAM_LABEL_STYLE  = "color:#ffffff;"
_STATUS_LIVE      = "color:#4fffb0; font-size:10px;"
_STATUS_OTHER     = "color:#ffb04f; font-size:10px;"
_PLACEHOLDER_STYLE = "color:#3a3d52; background:#0a0c10;"


class CameraTile(QFrame):
    def __init__(self, cam_cfg: dict) -> None:
        super().__init__()
        self._cam_id = cam_cfg["id"]
        self.setStyleSheet(_TILE_STYLE)
        self.setMinimumSize(320, 240)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── header row ────────────────────────────────────────────────────
        header = QWidget()
        header.setFixedHeight(32)
        header.setStyleSheet("background:#0d0f14; border-bottom:1px solid #23263a;")
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(10, 0, 10, 0)

        self._name_lbl   = QLabel(cam_cfg["name"])
        self._name_lbl.setFont(QFont("Segoe UI", 10))
        self._name_lbl.setStyleSheet(_CAM_LABEL_STYLE)

        self._status_lbl = QLabel("Connecting…")
        self._status_lbl.setFont(QFont("Segoe UI", 9))
        self._status_lbl.setStyleSheet(_STATUS_OTHER)
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        hlay.addWidget(self._name_lbl)
        hlay.addStretch()
        hlay.addWidget(self._status_lbl)
        root.addWidget(header)

        # ── video area ────────────────────────────────────────────────────
        self._video = QLabel()
        self._video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._video.setStyleSheet(_PLACEHOLDER_STYLE)
        self._video.setText("No signal")
        root.addWidget(self._video, 1)

    def update_frame(self, qimg: QImage) -> None:
        pix = QPixmap.fromImage(qimg).scaled(
            self._video.width(),
            self._video.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._video.setPixmap(pix)

    def set_status(self, text: str) -> None:
        if text == "Live":
            self._status_lbl.setStyleSheet(_STATUS_LIVE)
        else:
            self._status_lbl.setStyleSheet(_STATUS_OTHER)
        self._status_lbl.setText(text)


class CameraGrid(QWidget):
    def __init__(self, cameras: list) -> None:
        super().__init__()
        layout = QGridLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        self._tiles: dict[int, CameraTile] = {}
        positions = [(0, 0), (0, 1), (1, 0), (1, 1)]

        for cam, pos in zip(cameras, positions):
            tile = CameraTile(cam)
            self._tiles[cam["id"]] = tile
            layout.addWidget(tile, pos[0], pos[1])

    def update_frame(self, cam_id: int, qimg: QImage) -> None:
        if cam_id in self._tiles:
            self._tiles[cam_id].update_frame(qimg)

    def set_status(self, cam_id: int, text: str) -> None:
        if cam_id in self._tiles:
            self._tiles[cam_id].set_status(text)
