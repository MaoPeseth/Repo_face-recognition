"""
ui/header_bar.py
Top bar: branding + live clock + model chips + theme toggle button.
"""

from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from ui.theme import Theme


class StatusChip(QLabel):
    def __init__(self, label: str) -> None:
        super().__init__()
        self._label = label
        self.setFont(QFont("Segoe UI", 8))
        self.set_state("loading")

    def set_state(self, state: str) -> None:
        t = Theme
        if state == "ready":
            self.setText(f"● {self._label}")
            self.setStyleSheet(
                f"background:{t.c('accent_dim')}; color:{t.c('accent')};"
                f"border:1px solid {t.c('accent_border')}; border-radius:10px; padding:3px 12px;"
            )
        elif state == "error":
            self.setText(f"✕ {self._label}")
            self.setStyleSheet(
                f"background:{t.c('error_dim')}; color:{t.c('error')};"
                f"border:1px solid {t.c('error_border')}; border-radius:10px; padding:3px 12px;"
            )
        else:
            self.setText(f"○ {self._label}")
            self.setStyleSheet(
                f"background:{t.c('warn_dim')}; color:{t.c('warn')};"
                f"border:1px solid {t.c('warn_border')}; border-radius:10px; padding:3px 12px;"
            )

    def refresh_theme(self) -> None:
        # Re-apply current state styling with new theme colors
        text = self.text()
        if text.startswith("●"):
            self.set_state("ready")
        elif text.startswith("✕"):
            self.set_state("error")
        else:
            self.set_state("loading")


class HeaderBar(QWidget):
    theme_toggled = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(60)
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(20, 0, 20, 0)
        self._lay.setSpacing(0)
        self._build()

    def _build(self) -> None:
        t = Theme

        # ── Branding ───────────────────────────────────────────────────────
        dot = QLabel("●")
        dot.setFont(QFont("Segoe UI", 14))
        dot.setStyleSheet(f"color:{t.c('accent')};")
        self._lay.addWidget(dot)
        self._lay.addSpacing(8)

        brand = QLabel("FaceTrack")
        brand.setFont(QFont("Segoe UI Black", 13))
        brand.setStyleSheet(f"color:{t.c('text')}; letter-spacing:1px;")
        self._lay.addWidget(brand)

        edge = QLabel("  EDGE")
        edge.setFont(QFont("Segoe UI", 8))
        edge.setStyleSheet(f"color:{t.c('accent')}aa; letter-spacing:3px;")
        self._lay.addWidget(edge)

        self._lay.addSpacing(16)

        sep = QLabel("/")
        sep.setFont(QFont("Segoe UI", 10))
        sep.setStyleSheet(f"color:{t.c('border2')};")
        self._lay.addWidget(sep)
        self._lay.addSpacing(12)

        self._page_lbl = QLabel("Overview")
        self._page_lbl.setFont(QFont("Segoe UI", 10))
        self._page_lbl.setStyleSheet(f"color:{t.c('text3')};")
        self._lay.addWidget(self._page_lbl)

        self._lay.addStretch()

        # ── Status chips ───────────────────────────────────────────────────
        self.chip_insight = StatusChip("InsightFace")
        self.chip_yolo    = StatusChip("YOLO")
        self.chip_redis   = StatusChip("Redis")
        for chip in (self.chip_insight, self.chip_yolo, self.chip_redis):
            self._lay.addWidget(chip)
            self._lay.addSpacing(8)

        self._lay.addSpacing(8)

        # ── Theme toggle button ────────────────────────────────────────────
        self._theme_btn = QPushButton()
        self._theme_btn.setFont(QFont("Segoe UI", 12))
        self._theme_btn.setFixedSize(34, 34)
        self._theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._theme_btn.clicked.connect(self._on_toggle)
        self._lay.addWidget(self._theme_btn)
        self._lay.addSpacing(14)

        # ── Divider ────────────────────────────────────────────────────────
        div = QWidget()
        div.setFixedSize(1, 24)
        self._div = div
        self._lay.addWidget(div)
        self._lay.addSpacing(14)

        # ── Clock ──────────────────────────────────────────────────────────
        self._clock = QLabel()
        self._clock.setFont(QFont("Segoe UI", 11))
        self._clock.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._clock.setFixedWidth(72)
        self._lay.addWidget(self._clock)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)
        self._tick()

        self._apply_colors()

    def _apply_colors(self) -> None:
        t = Theme
        self.setStyleSheet(
            f"background:{t.c('header_bg')}; border-bottom:1px solid {t.c('border')};"
        )
        self._div.setStyleSheet(f"background:{t.c('border')};")
        self._clock.setStyleSheet(f"color:{t.c('text2')};")

        icon   = "🌙" if t.is_dark() else "☀️"
        tip    = "Switch to Light mode" if t.is_dark() else "Switch to Dark mode"
        self._theme_btn.setText(icon)
        self._theme_btn.setToolTip(tip)
        self._theme_btn.setStyleSheet(
            f"QPushButton {{ background:{t.c('btn_bg')}; border:1px solid {t.c('border')};"
            f"border-radius:8px; color:{t.c('text2')}; }}"
            f"QPushButton:hover {{ background:{t.c('btn_hover')}; color:{t.c('text')}; }}"
        )

    def _on_toggle(self) -> None:
        Theme.toggle()
        self._apply_colors()
        for chip in (self.chip_insight, self.chip_yolo, self.chip_redis):
            chip.refresh_theme()
        self.theme_toggled.emit()

    # ── Public API ─────────────────────────────────────────────────────────

    def set_page_title(self, text: str) -> None:
        self._page_lbl.setText(text)

    def refresh_theme(self) -> None:
        self._apply_colors()
        self._page_lbl.setStyleSheet(f"color:{Theme.c('text3')};")
        for chip in (self.chip_insight, self.chip_yolo, self.chip_redis):
            chip.refresh_theme()

    def _tick(self) -> None:
        self._clock.setText(datetime.now().strftime("%H:%M:%S"))
