"""
ui/log_panel.py
Scrollable recognition log shown on the right side of the window.
Each new attendance event is prepended at the top.
"""

import hashlib

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QScrollArea, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


_PANEL_BG    = "#13161e"
_ENTRY_BG    = "#1a1d2a"
_TITLE_BG    = "#0d0f14"

_PANEL_STYLE = f"""
    QWidget {{ background:{_PANEL_BG}; }}
    QScrollArea {{ border:none; background:{_PANEL_BG}; }}
    QScrollBar:vertical {{
        background:#0d0f14; width:5px; border-radius:2px;
    }}
    QScrollBar::handle:vertical {{
        background:#2a2d40; border-radius:2px; min-height:20px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0px; }}
"""

# Palette for avatar circles — deterministic per name
_AVATAR_COLORS = [
    "#4fffb0", "#4fc3ff", "#ff7043", "#ce93d8",
    "#ffca28", "#80cbc4", "#ef9a9a", "#aed581",
]


def _avatar_color(name: str) -> str:
    idx = int(hashlib.md5(name.encode()).hexdigest(), 16) % len(_AVATAR_COLORS)
    return _AVATAR_COLORS[idx]


def _initials(name: str) -> str:
    parts = name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return name[:2].upper()


class LogEntry(QFrame):
    def __init__(self, entry: dict) -> None:
        super().__init__()
        self.setStyleSheet(
            f"QFrame {{ background:{_ENTRY_BG}; border-radius:8px; border:none; }}"
        )
        self.setFixedHeight(64)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        # avatar
        color  = _avatar_color(entry["name"])
        avatar = QLabel(_initials(entry["name"]))
        avatar.setFixedSize(40, 40)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setFont(QFont("Segoe UI Semibold", 12))
        avatar.setStyleSheet(
            f"background:{color}22; color:{color};"
            f"border-radius:20px; border:1px solid {color}66;"
        )
        layout.addWidget(avatar)

        # text
        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        name_lbl = QLabel(entry["name"])
        name_lbl.setFont(QFont("Segoe UI Semibold", 10))
        name_lbl.setStyleSheet("color:#ffffff;")

        meta_lbl = QLabel(
            f"{entry['camera_name']}  ·  {entry['confidence']}  ·  {entry['time']}"
        )
        meta_lbl.setFont(QFont("Segoe UI", 8))
        meta_lbl.setStyleSheet("color:#6b6f8a;")

        text_col.addWidget(name_lbl)
        text_col.addWidget(meta_lbl)
        layout.addLayout(text_col)
        layout.addStretch()

        badge = QLabel("Present")
        badge.setFont(QFont("Segoe UI", 8))
        badge.setStyleSheet(
            "background:#1a2e2a; color:#4fffb0;"
            "border:1px solid #4fffb044; border-radius:10px; padding:2px 8px;"
        )
        layout.addWidget(badge)


class LogPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedWidth(300)
        self.setStyleSheet(_PANEL_STYLE)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── title bar ─────────────────────────────────────────────────────
        title_bar = QWidget()
        title_bar.setFixedHeight(48)
        title_bar.setStyleSheet(
            f"background:{_TITLE_BG}; border-bottom:1px solid #23263a;"
        )
        tb = QHBoxLayout(title_bar)
        tb.setContentsMargins(16, 0, 16, 0)

        title = QLabel("Recognition Log")
        title.setFont(QFont("Segoe UI Semibold", 11))
        title.setStyleSheet("color:#ffffff;")

        self._count_lbl = QLabel("0")
        self._count_lbl.setFont(QFont("Segoe UI", 9))
        self._count_lbl.setStyleSheet(
            "background:#1a2e2a; color:#4fffb0; border-radius:10px; padding:2px 8px;"
        )

        tb.addWidget(title)
        tb.addStretch()
        tb.addWidget(self._count_lbl)
        outer.addWidget(title_bar)

        # ── scroll area ───────────────────────────────────────────────────
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget()
        self._v_layout  = QVBoxLayout(self._container)
        self._v_layout.setContentsMargins(8, 8, 8, 8)
        self._v_layout.setSpacing(6)
        self._v_layout.addStretch()

        self._scroll.setWidget(self._container)
        outer.addWidget(self._scroll)

        self._count = 0

    def add_entry(self, entry: dict) -> None:
        self._count += 1
        self._count_lbl.setText(str(self._count))

        widget = LogEntry(entry)
        # insert at top (index 0), above all existing entries but before stretch
        self._v_layout.insertWidget(0, widget)
