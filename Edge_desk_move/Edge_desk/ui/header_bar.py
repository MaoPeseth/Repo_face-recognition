"""
ui/header_bar.py
Top bar: application title + three status chips (Redis / YOLO / InsightFace).
"""

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtGui import QFont


# ── Chip styles ───────────────────────────────────────────────────────────────
_READY = (
    "background:#1a2e2a; color:#4fffb0;"
    "border:1px solid #4fffb0; border-radius:12px; padding:3px 12px;"
)
_WARN = (
    "background:#2e2a1a; color:#ffb04f;"
    "border:1px solid #ffb04f; border-radius:12px; padding:3px 12px;"
)
_ERROR = (
    "background:#2e1a1a; color:#ff5252;"
    "border:1px solid #ff5252; border-radius:12px; padding:3px 12px;"
)


class StatusChip(QLabel):
    def __init__(self, label: str) -> None:
        super().__init__()
        self._label = label
        self.setFont(QFont("Segoe UI", 9))
        self.set_state("loading")

    def set_state(self, state: str) -> None:
        """state: 'ready' | 'loading' | 'error'"""
        if state == "ready":
            self.setText(f"● {self._label}")
            self.setStyleSheet(_READY)
        elif state == "error":
            self.setText(f"● {self._label}")
            self.setStyleSheet(_ERROR)
        else:
            self.setText(f"○ {self._label}")
            self.setStyleSheet(_WARN)


class HeaderBar(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(56)
        self.setStyleSheet("background:#13161e; border-bottom:1px solid #23263a;")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(0)

        title = QLabel("Edge Attendance Monitor")
        title.setFont(QFont("Segoe UI Semibold", 14))
        title.setStyleSheet("color:#ffffff;")
        layout.addWidget(title)
        layout.addStretch()

        self.chip_redis   = StatusChip("Redis")
        self.chip_yolo    = StatusChip("YOLO")
        self.chip_insight = StatusChip("InsightFace")

        for chip in (self.chip_redis, self.chip_yolo, self.chip_insight):
            layout.addWidget(chip)
            layout.addSpacing(8)
