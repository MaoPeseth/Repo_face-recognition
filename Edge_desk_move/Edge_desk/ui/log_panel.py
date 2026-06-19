"""
ui/log_panel.py
Scrollable recognition log — color-coded by status.
Stores all entry dicts so entries can be re-rendered on theme change.
"""

import hashlib

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from ui.theme import Theme

_AVATAR_PALETTE = [
    "#4fffb0", "#4fc3ff", "#ff7043", "#ce93d8",
    "#ffca28", "#80cbc4", "#ef9a9a", "#aed581",
]


def _avatar_color(name: str) -> str:
    idx = int(hashlib.md5(name.encode()).hexdigest(), 16) % len(_AVATAR_PALETTE)
    return _AVATAR_PALETTE[idx]


def _initials(name: str) -> str:
    parts = name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return name[:2].upper()


def _status_style(status: str) -> tuple[str, str]:
    """Return (stylesheet, label) for a status badge."""
    t = Theme
    m = {
        "present":    (t.c("accent_dim"),  t.c("accent"),  t.c("accent_border"),  "Present"),
        "late":       (t.c("warn_dim"),    t.c("warn"),    t.c("warn_border"),    "Late"),
        "absent":     (t.c("error_dim"),   t.c("error"),   t.c("error_border"),   "Absent"),
        "permission": (t.c("info_dim"),    t.c("info"),    t.c("info_border"),    "Permission"),
    }
    bg, fg, bd, label = m.get(status, (t.c("surface2"), t.c("text2"), t.c("border"), "Unknown"))
    style = (
        f"background:{bg}; color:{fg}; border:1px solid {bd};"
        "border-radius:10px; padding:2px 9px;"
    )
    return style, label


class LogEntry(QFrame):
    def __init__(self, entry: dict) -> None:
        super().__init__()
        self._entry = entry
        self._build()

    def _build(self) -> None:
        t      = Theme
        name   = self._entry.get("name", "Unknown")
        status = self._entry.get("status", "present").lower()
        color  = _avatar_color(name)
        badge_style, badge_label = _status_style(status)

        self.setFixedHeight(62)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(
            f"QFrame {{ background:{t.c('surface2')}; border-radius:10px;"
            f"border:1px solid {t.c('border')}; }}"
        )

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(10)

        av = QLabel(_initials(name))
        av.setFixedSize(38, 38)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setFont(QFont("Segoe UI Semibold", 11))
        av.setStyleSheet(
            f"background:{color}22; color:{color};"
            f"border-radius:19px; border:1px solid {color}66;"
        )
        lay.addWidget(av)

        col = QVBoxLayout()
        col.setSpacing(2)

        name_lbl = QLabel(name)
        name_lbl.setFont(QFont("Segoe UI Semibold", 10))
        name_lbl.setStyleSheet(f"color:{t.c('text')};")

        cam   = self._entry.get("camera_name", "")
        conf  = self._entry.get("confidence", "")
        etime = self._entry.get("time", "")
        parts = [x for x in [cam, conf, etime] if x]
        meta_lbl = QLabel("  ·  ".join(parts))
        meta_lbl.setFont(QFont("Segoe UI", 8))
        meta_lbl.setStyleSheet(f"color:{t.c('text3')};")

        col.addWidget(name_lbl)
        col.addWidget(meta_lbl)
        lay.addLayout(col)
        lay.addStretch()

        badge = QLabel(badge_label)
        badge.setFont(QFont("Segoe UI Semibold", 8))
        badge.setStyleSheet(badge_style)
        lay.addWidget(badge)

    def refresh_theme(self) -> None:
        # Clear and rebuild with new theme colors
        while self.layout().count():
            item = self.layout().takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                # nested layout — clear it
                while item.layout().count():
                    sub = item.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()
        self._build()


class LogPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._entries: list[dict] = []
        self._build()

    def _build(self) -> None:
        t     = Theme
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Title bar
        self._title_bar = QWidget()
        self._title_bar.setFixedHeight(46)
        tb = QHBoxLayout(self._title_bar)
        tb.setContentsMargins(14, 0, 14, 0)

        self._title_lbl = QLabel("Recognition Log")
        self._title_lbl.setFont(QFont("Segoe UI Semibold", 10))

        self._count_lbl = QLabel("0")
        self._count_lbl.setFont(QFont("Segoe UI", 8))

        tb.addWidget(self._title_lbl)
        tb.addStretch()
        tb.addWidget(self._count_lbl)
        outer.addWidget(self._title_bar)

        # Scroll area
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self._container = QWidget()
        self._vlay = QVBoxLayout(self._container)
        self._vlay.setContentsMargins(8, 8, 8, 8)
        self._vlay.setSpacing(5)
        self._vlay.addStretch()

        self._scroll.setWidget(self._container)
        outer.addWidget(self._scroll)

        self._apply_colors()

    def _apply_colors(self) -> None:
        t = Theme
        self.setStyleSheet(
            f"QWidget {{ background:{t.c('surface')}; }}"
            f"QScrollArea {{ border:none; background:{t.c('surface')}; }}"
            f"QScrollBar:vertical {{ background:{t.c('bg')}; width:4px; border-radius:2px; }}"
            f"QScrollBar::handle:vertical {{ background:{t.c('scrollbar')}; border-radius:2px; min-height:20px; }}"
            f"QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}"
        )
        self._title_bar.setStyleSheet(
            f"background:{t.c('header_bg')}; border-bottom:1px solid {t.c('border')};"
        )
        self._title_lbl.setStyleSheet(f"color:{t.c('text')};")
        self._count_lbl.setStyleSheet(
            f"background:{t.c('accent_dim')}; color:{t.c('accent')};"
            "border-radius:10px; padding:2px 10px;"
        )

    def refresh_theme(self) -> None:
        self._apply_colors()
        # Re-render all entries with new colors
        self._redraw_entries()

    def _redraw_entries(self) -> None:
        while self._vlay.count() > 1:
            item = self._vlay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for entry in self._entries:
            widget = LogEntry(entry)
            self._vlay.insertWidget(self._vlay.count() - 1, widget)

    # ── Public API ─────────────────────────────────────────────────────────

    def add_entry(self, entry: dict) -> None:
        self._entries.insert(0, entry)
        self._count_lbl.setText(str(len(self._entries)))
        widget = LogEntry(entry)
        self._vlay.insertWidget(0, widget)

    def clear(self) -> None:
        self._entries.clear()
        while self._vlay.count() > 1:
            item = self._vlay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._count_lbl.setText("0")
