"""
ui/room_detail.py
Full-screen detail view for a single room/camera.
Left 65% — large feed.  Right 35% — schedule card + stats + log.
"""

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QImage, QPixmap
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from ui.log_panel import LogPanel
from ui.theme import Theme


def _sec_label(text: str) -> QLabel:
    lbl = QLabel(text.upper())
    lbl.setFont(QFont("Segoe UI", 7))
    return lbl


class StatBlock(QWidget):
    def __init__(self, value: str, label: str, color_key: str) -> None:
        super().__init__()
        self._color_key = color_key
        vl = QVBoxLayout(self)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(2)
        vl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._num = QLabel(value)
        self._num.setFont(QFont("Segoe UI Black", 26))
        self._num.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._lbl = QLabel(label)
        self._lbl.setFont(QFont("Segoe UI", 8))
        self._lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        vl.addWidget(self._num)
        vl.addWidget(self._lbl)
        self._apply_colors()

    def _apply_colors(self) -> None:
        self._num.setStyleSheet(f"color:{Theme.c(self._color_key)};")
        self._lbl.setStyleSheet(f"color:{Theme.c('text3')};")

    def set_value(self, v: int) -> None:
        self._num.setText(str(v))

    def refresh_theme(self) -> None:
        self._apply_colors()


class RoomDetailView(QWidget):
    back_clicked = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._total   = 0
        self._present = 0
        self._late    = 0
        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._clear_flash)
        self._build()

    def _build(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # ── Left: camera feed ──────────────────────────────────────────────
        self._feed_card = QFrame()
        feed_lay = QVBoxLayout(self._feed_card)
        feed_lay.setContentsMargins(0, 0, 0, 0)
        feed_lay.setSpacing(0)

        # Camera card header
        self._cam_hdr = QWidget()
        self._cam_hdr.setFixedHeight(50)
        ch = QHBoxLayout(self._cam_hdr)
        ch.setContentsMargins(14, 0, 14, 0)
        ch.setSpacing(10)

        self._back_btn = QPushButton("← Back")
        self._back_btn.setFont(QFont("Segoe UI", 9))
        self._back_btn.setFixedHeight(30)
        self._back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._back_btn.clicked.connect(self.back_clicked)
        ch.addWidget(self._back_btn)

        self._cam_name = QLabel("Room —")
        self._cam_name.setFont(QFont("Segoe UI Semibold", 12))
        ch.addWidget(self._cam_name)
        ch.addStretch()

        self._status_pill = QLabel("○ Connecting")
        self._status_pill.setFont(QFont("Segoe UI", 9))
        ch.addWidget(self._status_pill)
        feed_lay.addWidget(self._cam_hdr)

        # Large video
        self._video = QLabel()
        self._video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._video.setFont(QFont("Segoe UI", 12))
        self._video.setText("No Signal")
        self._video.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        feed_lay.addWidget(self._video, 1)

        # Flash bar
        self._flash_bar = QLabel("Waiting for detections…")
        self._flash_bar.setFixedHeight(38)
        self._flash_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._flash_bar.setFont(QFont("Segoe UI", 9))
        feed_lay.addWidget(self._flash_bar)

        root.addWidget(self._feed_card, 3)

        # ── Right: sidebar ─────────────────────────────────────────────────
        sidebar = QWidget()
        sidebar.setFixedWidth(290)
        sidebar.setStyleSheet("background:transparent;")
        sb_lay = QVBoxLayout(sidebar)
        sb_lay.setContentsMargins(0, 0, 0, 0)
        sb_lay.setSpacing(10)

        self._sched_card = self._build_schedule_card()
        self._stats_card = self._build_stats_card()
        sb_lay.addWidget(self._sched_card)
        sb_lay.addWidget(self._stats_card)

        self._log_frame = QFrame()
        self._log_frame.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        lf_lay = QVBoxLayout(self._log_frame)
        lf_lay.setContentsMargins(0, 0, 0, 0)
        self._log = LogPanel()
        lf_lay.addWidget(self._log)
        sb_lay.addWidget(self._log_frame, 1)

        root.addWidget(sidebar)
        self._apply_colors()

    def _build_schedule_card(self) -> QFrame:
        card = QFrame()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)

        self._sched_sec = _sec_label("Active Schedule")
        lay.addWidget(self._sched_sec)

        self._sched_subject = QLabel("—")
        self._sched_subject.setFont(QFont("Segoe UI Semibold", 13))
        self._sched_subject.setWordWrap(True)
        lay.addWidget(self._sched_subject)

        self._sched_meta = QLabel("No class scheduled")
        self._sched_meta.setFont(QFont("Segoe UI", 9))
        lay.addWidget(self._sched_meta)

        self._sched_time = QLabel("")
        self._sched_time.setFont(QFont("Segoe UI", 9))
        lay.addWidget(self._sched_time)

        return card

    def _build_stats_card(self) -> QFrame:
        card = QFrame()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        self._stats_sec = _sec_label("Today's Stats")
        lay.addWidget(self._stats_sec)

        row = QHBoxLayout()
        row.setSpacing(0)
        self._stat_total   = StatBlock("0", "Total",   "text")
        self._stat_present = StatBlock("0", "Present", "accent")
        self._stat_late    = StatBlock("0", "Late",    "warn")
        for s in (self._stat_total, self._stat_present, self._stat_late):
            row.addWidget(s)
        lay.addLayout(row)

        return card

    def _apply_colors(self) -> None:
        t = Theme
        self.setStyleSheet(f"background:{t.c('bg')};")

        self._feed_card.setStyleSheet(
            f"QFrame {{ background:{t.c('surface')};"
            f"border:1px solid {t.c('border')}; border-radius:14px; }}"
        )
        self._cam_hdr.setStyleSheet(
            f"background:transparent; border-bottom:1px solid {t.c('border')};"
        )
        self._cam_name.setStyleSheet(f"color:{t.c('text')};")
        self._back_btn.setStyleSheet(
            f"QPushButton {{ background:{t.c('btn_bg')}; color:{t.c('text2')};"
            f"border:1px solid {t.c('border')}; border-radius:8px; padding:0 14px; }}"
            f"QPushButton:hover {{ background:{t.c('btn_hover')}; color:{t.c('text')}; }}"
        )
        self._video.setStyleSheet(
            f"background:{t.c('video_bg')}; color:{t.c('text_muted')};"
        )
        # Flash bar neutral state
        self._flash_bar.setStyleSheet(
            f"background:{t.c('header_bg')}; color:{t.c('text3')};"
            f"border-top:1px solid {t.c('border')};"
            "border-bottom-left-radius:14px; border-bottom-right-radius:14px;"
        )
        # Cards
        card_ss = (
            f"QFrame {{ background:{t.c('surface')};"
            f"border:1px solid {t.c('border')}; border-radius:14px; }}"
        )
        self._sched_card.setStyleSheet(card_ss)
        self._stats_card.setStyleSheet(card_ss)
        self._log_frame.setStyleSheet(card_ss)

        self._sched_sec.setStyleSheet(f"color:{t.c('text3')}; letter-spacing:2px;")
        self._stats_sec.setStyleSheet(f"color:{t.c('text3')}; letter-spacing:2px;")
        self._sched_subject.setStyleSheet(f"color:{t.c('text')};")
        self._sched_meta.setStyleSheet(f"color:{t.c('text2')};")
        self._sched_time.setStyleSheet(f"color:{t.c('accent')};")

        self.set_status(getattr(self, "_cur_status", "Connecting…"))

    def refresh_theme(self) -> None:
        self._apply_colors()
        for s in (self._stat_total, self._stat_present, self._stat_late):
            s.refresh_theme()
        self._log.refresh_theme()

    # ── Public API ─────────────────────────────────────────────────────────

    def set_camera(self, cam_cfg: dict) -> None:
        self._cam_name.setText(cam_cfg["name"])
        self._video.clear()
        self._video.setText("No Signal")
        self._total = self._present = self._late = 0
        self._stat_total.set_value(0)
        self._stat_present.set_value(0)
        self._stat_late.set_value(0)
        self._log.clear()
        self._cur_status = "Connecting…"
        self._flash_bar.setText("Waiting for detections…")
        self._apply_colors()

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
            self._status_pill.setText("● Live")
            self._status_pill.setStyleSheet(t.pill_live())
        elif text == "Offline":
            self._status_pill.setText("● Offline")
            self._status_pill.setStyleSheet(t.pill_off())
        else:
            self._status_pill.setText(f"○ {text}")
            self._status_pill.setStyleSheet(t.pill_warn())

    def add_entry(self, entry: dict) -> None:
        self._log.add_entry(entry)
        self._total += 1
        status = entry.get("status", "present").lower()
        if status == "late":
            self._late += 1
        else:
            self._present += 1
        self._stat_total.set_value(self._total)
        self._stat_present.set_value(self._present)
        self._stat_late.set_value(self._late)
        self._show_flash(entry.get("name", "Unknown"), status)

    def set_schedule(self, subject: str, meta: str, time_range: str) -> None:
        self._sched_subject.setText(subject or "—")
        self._sched_meta.setText(meta or "No class scheduled")
        self._sched_time.setText(time_range or "")

    # ── Flash bar ──────────────────────────────────────────────────────────

    def _show_flash(self, name: str, status: str) -> None:
        t = Theme
        status_colors = {
            "present":    ("accent",  "accent_dim"),
            "late":       ("warn",    "warn_dim"),
            "absent":     ("error",   "error_dim"),
            "permission": ("info",    "info_dim"),
        }
        fg_key, bg_key = status_colors.get(status, ("text2", "surface2"))
        self._flash_bar.setText(f"✓  {name}  —  {status.capitalize()}")
        self._flash_bar.setStyleSheet(
            f"background:{t.c(bg_key)}; color:{t.c(fg_key)};"
            f"border-top:1px solid {t.c('border')};"
            "border-bottom-left-radius:14px; border-bottom-right-radius:14px;"
        )
        self._flash_timer.start(4000)

    def _clear_flash(self) -> None:
        t = Theme
        self._flash_bar.setText("Waiting for detections…")
        self._flash_bar.setStyleSheet(
            f"background:{t.c('header_bg')}; color:{t.c('text3')};"
            f"border-top:1px solid {t.c('border')};"
            "border-bottom-left-radius:14px; border-bottom-right-radius:14px;"
        )
