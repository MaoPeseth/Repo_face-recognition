"""
Registration_App/ui/register_tab.py
=====================================
Main registration tab — three-panel layout.
  Panel 1 (220px): Profile photo + ID badge
  Panel 2 (flex):  Camera feed + capture flow
  Panel 3 (280px): Student form
"""

import os
import cv2
import numpy as np
from PIL import Image

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QFileDialog,
    QProgressBar, QFrame, QScrollArea, QSizePolicy,
    QMessageBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, pyqtSlot
from PyQt6.QtGui import QPixmap, QImage, QFont

import config
from config import (
    CAMERA_WIDTH, CAMERA_HEIGHT,
    POSE_INSTRUCTIONS, SAMPLES_PER_STEP,
    FRAME_INTERVAL_MS, PHOTOS_DIR
)
from core.face_capture import FaceCapture, average_embeddings
from core.local_db import get_student, save_student
from ui.font_util import get_khmer_font, get_english_font, get_mixed_font


# ── Model loader thread ───────────────────────────────────────────────────────
class ModelLoader(QThread):
    done = pyqtSignal(bool, str)

    def __init__(self, face_capture):
        super().__init__()
        self.face_capture = face_capture

    def run(self):
        ok = self.face_capture.load()
        self.done.emit(ok, "" if ok else "Failed to load InsightFace")


# ── Camera worker thread ──────────────────────────────────────────────────────
class CameraWorker(QThread):
    frame_ready   = pyqtSignal(QImage)
    face_detected = pyqtSignal(object)
    camera_error  = pyqtSignal(str)

    def __init__(self, face_capture, camera_index):
        super().__init__()
        self.face_capture = face_capture
        self.camera_index = camera_index
        self._running     = True
        self._cap         = None

    def run(self):
        backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
        print(f"[Camera] opening index {self.camera_index}")
        self._cap = cv2.VideoCapture(self.camera_index, backend)
        if not self._cap or not self._cap.isOpened():
            self.camera_error.emit(f"Could not open camera index {self.camera_index}")
            return

        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA_WIDTH)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        while self._running:
            ret, frame = self._cap.read()
            if not ret:
                continue

            frame = cv2.flip(frame, 1)
            result = self.face_capture.process_frame(frame)

            if result.detected and result.bbox:
                x1, y1, x2, y2 = result.bbox
                color = (79, 255, 176)
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                s = 14
                for px, py, dx, dy in [
                    (x1, y1, 1, 1), (x2, y1, -1, 1),
                    (x1, y2, 1, -1), (x2, y2, -1, -1)
                ]:
                    cv2.line(frame, (px, py), (px + dx * s, py), color, 2)
                    cv2.line(frame, (px, py), (px, py + dy * s), color, 2)
                label = f"✓ {result.det_score:.2f}"
                cv2.putText(frame, label, (x1, y1 - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
            else:
                cv2.putText(frame, result.message, (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                            (180, 180, 180), 1, cv2.LINE_AA)

            rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, c = rgb.shape
            qimg = QImage(rgb.data, w, h, w * c,
                          QImage.Format.Format_RGB888).copy()
            self.frame_ready.emit(qimg)
            self.face_detected.emit(result)

        if self._cap:
            self._cap.release()

    def stop(self):
        self._running = False
        self.quit()
        self.wait(2000)


# ── Register Tab ──────────────────────────────────────────────────────────────
class RegisterTab(QWidget):

    def __init__(self, uploader):
        super().__init__()
        self.uploader        = uploader
        self.face_capture    = FaceCapture()
        self.cam_worker      = None
        self._step           = 0
        self._captured       = {}
        self._all_embeddings = []
        self._capturing      = False
        self._photo_path     = None
        self._form_locked    = False
        self._is_dark        = True
        self._field_labels   = []
        self._loaded_existing_profile = False

        self._build_ui()
        self.apply_theme(True)
        self._load_model()

    def _colors(self):
        if self._is_dark:
            return {
                "page": "#0d0f14",
                "panel": "#0f1118",
                "panel_alt": "#07090d",
                "camera": "#050608",
                "border": "#1a1d28",
                "border_soft": "#1e2230",
                "text": "#e8eaf2",
                "muted": "#6b7292",
                "subtle": "#3a3f55",
                "faint": "#2a2f42",
                "accent": "#4fffb0",
                "accent_hover": "#3de8a0",
                "warn": "#ffb84f",
                "warn_soft": "rgba(255,184,79,0.08)",
                "warn_border": "rgba(255,184,79,0.25)",
                "err": "#ff5f5f",
                "err_soft": "rgba(255,95,95,0.08)",
                "err_border": "rgba(255,95,95,0.25)",
                "success_bg": "#08120e",
                "accent_soft": "rgba(79,255,176,0.08)",
                "accent_border": "rgba(79,255,176,0.25)",
            }

        return {
            "page": "#f0f4f8",
            "panel": "#ffffff",
            "panel_alt": "#f8fbfd",
            "camera": "#050608",
            "border": "#c8d4e0",
            "border_soft": "#dde4ec",
            "text": "#1a2030",
            "muted": "#65758b",
            "subtle": "#8aa0b8",
            "faint": "#a8b5c4",
            "accent": "#0088aa",
            "accent_hover": "#006688",
            "warn": "#e07020",
            "warn_soft": "rgba(224,112,32,0.08)",
            "warn_border": "rgba(224,112,32,0.25)",
            "err": "#d83a3a",
            "err_soft": "rgba(216,58,58,0.08)",
            "err_border": "rgba(216,58,58,0.25)",
            "success_bg": "#eef8fb",
            "accent_soft": "rgba(0,136,170,0.08)",
            "accent_border": "rgba(0,136,170,0.25)",
        }

    def apply_theme(self, is_dark=True):
        self._is_dark = is_dark
        c = self._colors()

        if hasattr(self, "_body"):
            self._body.setStyleSheet(f"background:{c['page']};")

        for panel_name in ("_photo_panel", "_cam_panel", "_form_panel"):
            panel = getattr(self, panel_name, None)
            if panel:
                panel.setStyleSheet(
                    f"QFrame#{panel.objectName()} {{"
                    f"background:{c['panel']};"
                    f"border:1px solid {c['border']};"
                    "border-radius:10px;"
                    "}"
                )

        for label_name in ("_photo_hdr", "_photo_hint", "_cam_hdr", "_form_sub"):
            label = getattr(self, label_name, None)
            if label:
                label.setStyleSheet(
                    f"color:{c['muted']}; border:none; background:transparent;"
                )

        if hasattr(self, "photo_label"):
            self.photo_label.setStyleSheet(
                "QLabel {"
                f"background:{c['panel_alt']};"
                f"border:2px dashed {c['border_soft']};"
                "border-radius:10px;"
                f"color:{c['muted']};"
                "}"
            )
        if hasattr(self, "_id_badge"):
            self._id_badge.setStyleSheet(
                "QFrame#idBadge {"
                f"background:{c['success_bg']};"
                f"border:1px solid {c['accent_border']};"
                "border-radius:8px;"
                "}"
            )
        for label_name in ("_badge_tag", "_badge_sid"):
            label = getattr(self, label_name, None)
            if label:
                label.setStyleSheet(
                    f"color:{c['accent']}; border:none; background:transparent;"
                )
        if hasattr(self, "_badge_name"):
            self._badge_name.setStyleSheet(
                f"color:{c['muted']}; border:none; background:transparent;"
            )

        if hasattr(self, "cam_label"):
            self.cam_label.setStyleSheet(
                f"background:{c['camera']};"
                "border-radius:8px;"
                f"border:1px solid {c['border_soft']};"
                f"color:{c['muted']};"
            )
        if hasattr(self, "_instr_row"):
            self._instr_row.setStyleSheet(
                "QFrame#instrRow {"
                f"background:{c['success_bg']};"
                f"border:1px solid {c['accent_border']};"
                "border-radius:6px;"
                "}"
            )
        if hasattr(self, "_dot"):
            self._dot.setStyleSheet(
                f"color:{c['subtle']}; border:none; background:transparent;"
            )
        if hasattr(self, "instr_label"):
            self.instr_label.setStyleSheet(
                f"color:{c['subtle']}; border:none; background:transparent;"
            )
        if hasattr(self, "progress"):
            self.progress.setStyleSheet(
                f"QProgressBar {{ background:{c['border_soft']}; border:none; border-radius:2px; }}"
                f"QProgressBar::chunk {{ background:{c['accent']}; border-radius:2px; }}"
            )

        if hasattr(self, "_form_title"):
            self._form_title.setText(
                f"<span style='color:{c['text']};'>Student </span>"
                f"<span style='color:{c['accent']};'>Registration</span>"
            )
            self._form_title.setStyleSheet("border:none; background:transparent;")
        if hasattr(self, "_form_line"):
            self._form_line.setStyleSheet(
                f"background:{c['border']}; border:none; border-radius:0;"
            )
        for label in getattr(self, "_field_labels", []):
            label.setStyleSheet(
                f"color:{c['muted']}; border:none; background:transparent;"
            )
        if hasattr(self, "btn_reset"):
            self.btn_reset.setStyleSheet(
                "QPushButton {"
                "background:transparent;"
                f"border:1px solid {c['border']};"
                "border-radius:6px;"
                f"color:{c['muted']};"
                "font-size:10px;"
                "}"
                f"QPushButton:hover {{ border-color:{c['accent']}; color:{c['accent']}; }}"
            )

        self._build_badges()

    # ── Root layout ───────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._body = QWidget()
        body = self._body
        bl = QHBoxLayout(body)
        bl.setContentsMargins(16, 16, 16, 16)
        bl.setSpacing(12)

        bl.addWidget(self._build_photo_panel())
        bl.addWidget(self._build_camera_panel(), 1)
        bl.addWidget(self._build_form_panel())

        root.addWidget(body, 1)

    # ── Panel 1: Profile photo ────────────────────────────────────────────────
    def _build_photo_panel(self):
        self._photo_panel = QFrame()
        panel = self._photo_panel
        panel.setFixedWidth(220)
        panel.setObjectName("photoPanel")
        panel.setStyleSheet(
            "QFrame#photoPanel {"
            "  background:#0f1118;"
            "  border:1px solid #1a1d28;"
            "  border-radius:10px;"
            "}"
        )
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        self._photo_hdr = QLabel("// profile picture")
        self._photo_hdr.setFont(QFont("Courier New", 8))
        layout.addWidget(self._photo_hdr)

        # Photo upload zone
        self.photo_label = QLabel()
        self.photo_label.setFixedSize(192, 192)
        self.photo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_label.setText("📷\n\nclick to upload")
        self.photo_label.setFont(QFont("Segoe UI", 9))
        self.photo_label.setStyleSheet(
            "QLabel {"
            "  background:#07090d;"
            "  border:2px dashed #1e2230;"
            "  border-radius:10px;"
            "  color:#2a2f42;"
            "}"
        )
        self.photo_label.mousePressEvent = self._pick_photo
        self.photo_label.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.photo_label, 0, Qt.AlignmentFlag.AlignHCenter)

        self._photo_hint = QLabel("JPG · PNG · WEBP")
        self._photo_hint.setFont(QFont("Courier New", 7))
        self._photo_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._photo_hint)

        layout.addStretch()

        # ID badge — shown after registration completes
        self._id_badge = QFrame()
        self._id_badge.setObjectName("idBadge")
        self._id_badge.setStyleSheet(
            "QFrame#idBadge {"
            "  background:#08120e;"
            "  border:1px solid rgba(79,255,176,0.2);"
            "  border-radius:8px;"
            "}"
        )
        bl = QVBoxLayout(self._id_badge)
        bl.setContentsMargins(10, 10, 10, 10)
        bl.setSpacing(3)

        self._badge_tag = QLabel("// registered")
        self._badge_tag.setFont(QFont("Courier New", 7))
        bl.addWidget(self._badge_tag)

        self._badge_sid = QLabel("—")
        self._badge_sid.setFont(QFont("Courier New", 12, QFont.Weight.Bold))
        self._badge_sid.setStyleSheet("color:#4fffb0; border:none; background:transparent;")
        bl.addWidget(self._badge_sid)

        self._badge_name = QLabel("—")
        self._badge_name.setFont(get_mixed_font(9))
        self._badge_name.setStyleSheet("color:#6b7292; border:none; background:transparent;")
        self._badge_name.setWordWrap(True)
        bl.addWidget(self._badge_name)

        self._id_badge.setVisible(False)
        layout.addWidget(self._id_badge)

        return panel

    # ── Panel 2: Camera capture ───────────────────────────────────────────────
    def _build_camera_panel(self):
        self._cam_panel = QFrame()
        panel = self._cam_panel
        panel.setObjectName("camPanel")
        panel.setStyleSheet(
            "QFrame#camPanel {"
            "  background:#0f1118;"
            "  border:1px solid #1a1d28;"
            "  border-radius:10px;"
            "}"
        )
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self._cam_hdr = QLabel("// face capture")
        self._cam_hdr.setFont(QFont("Courier New", 8))
        layout.addWidget(self._cam_hdr)

        # Camera feed
        self.cam_label = QLabel()
        self.cam_label.setMinimumSize(480, 330)
        self.cam_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cam_label.setText("loading model...")
        self.cam_label.setFont(QFont("Courier New", 9))
        self.cam_label.setStyleSheet(
            "background:#050608;"
            "border-radius:8px;"
            "border:1px solid #141720;"
            "color:#2a2f42;"
        )
        layout.addWidget(self.cam_label, 1)

        # Instruction bar
        self._instr_row = QFrame()
        instr_row = self._instr_row
        instr_row.setObjectName("instrRow")
        instr_row.setFixedHeight(38)
        instr_row.setStyleSheet(
            "QFrame#instrRow {"
            "  background:#08120e;"
            "  border:1px solid rgba(79,255,176,0.12);"
            "  border-radius:6px;"
            "}"
        )
        ir = QHBoxLayout(instr_row)
        ir.setContentsMargins(12, 0, 12, 0)
        ir.setSpacing(8)

        self._dot = QLabel("●")
        self._dot.setFont(QFont("Segoe UI", 9))
        self._dot.setStyleSheet("color:#2a2f42; border:none; background:transparent;")
        ir.addWidget(self._dot)

        self.instr_label = QLabel("complete the form first →")
        self.instr_label.setFont(QFont("Courier New", 9, QFont.Weight.Bold))
        self.instr_label.setStyleSheet("color:#3a3f55; border:none; background:transparent;")
        ir.addWidget(self.instr_label, 1)

        layout.addWidget(instr_row)

        # Progress bar (3px, no text)
        self.progress = QProgressBar()
        self.progress.setMaximum(len(POSE_INSTRUCTIONS))
        self.progress.setValue(0)
        self.progress.setFormat("")
        self.progress.setFixedHeight(3)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(
            "QProgressBar { background:#141720; border:none; border-radius:2px; }"
            "QProgressBar::chunk { background:#4fffb0; border-radius:2px; }"
        )
        layout.addWidget(self.progress)

        # Capture / Skip buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_capture = QPushButton("[ Capture ]")
        self.btn_capture.setObjectName("btnCapture")
        self.btn_capture.setFixedHeight(40)
        self.btn_capture.setEnabled(False)
        self.btn_capture.clicked.connect(self._do_capture)

        self.btn_skip = QPushButton("[ Skip ]")
        self.btn_skip.setObjectName("btnSkip")
        self.btn_skip.setFixedHeight(40)
        self.btn_skip.setEnabled(False)
        self.btn_skip.clicked.connect(self._do_skip)

        btn_row.addWidget(self.btn_capture, 3)
        btn_row.addWidget(self.btn_skip, 1)
        layout.addLayout(btn_row)

        # Step badge strip
        badges_scroll = QScrollArea()
        badges_scroll.setFixedHeight(46)
        badges_scroll.setWidgetResizable(True)
        badges_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        badges_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        badges_scroll.setStyleSheet(
            "QScrollArea { border:none; background:transparent; }"
        )
        badges_widget = QWidget()
        badges_widget.setStyleSheet("background:transparent;")
        self.badges_layout = QHBoxLayout(badges_widget)
        self.badges_layout.setContentsMargins(0, 4, 0, 4)
        self.badges_layout.setSpacing(4)
        self._build_badges()
        badges_scroll.setWidget(badges_widget)
        layout.addWidget(badges_scroll)

        return panel

    # ── Panel 3: Student form ─────────────────────────────────────────────────
    def _build_form_panel(self):
        self._form_panel = QFrame()
        panel = self._form_panel
        panel.setFixedWidth(280)
        panel.setObjectName("formPanel")
        panel.setStyleSheet(
            "QFrame#formPanel {"
            "  background:#0f1118;"
            "  border:1px solid #1a1d28;"
            "  border-radius:10px;"
            "}"
        )
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(7)

        # Title
        self._form_title = QLabel(
            "<span style='color:#e8eaf2;'>Student </span>"
            "<span style='color:#4fffb0;'>Registration</span>"
        )
        self._form_title.setTextFormat(Qt.TextFormat.RichText)
        self._form_title.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        self._form_title.setStyleSheet("border:none; background:transparent;")
        layout.addWidget(self._form_title)

        self._form_sub = QLabel("// fill details · capture face · submit")
        self._form_sub.setFont(QFont("Courier New", 7))
        layout.addWidget(self._form_sub)

        # Divider
        self._form_line = QFrame()
        self._form_line.setFixedHeight(1)
        layout.addWidget(self._form_line)

        # Fields
        self.f_id      = self._field(layout, "STUDENT ID", "e.g. STU-12345")
        self.f_name_en = self._field(layout, "FULL NAME — EN", "e.g. John Doe")
        self.f_name_kh = self._field(layout, "ឈ្មោះ — KH", "ឈ្មោះជាភាសាខ្មែរ", is_khmer=True)
        self.f_contact = self._field(layout, "CONTACT", "phone or email")

        # Year + Section row
        yr_sec = QHBoxLayout()
        yr_sec.setSpacing(8)

        yc = QVBoxLayout()
        yc.setSpacing(3)
        yc.addWidget(self._lbl("YEAR"))
        self.f_year = QComboBox()
        self.f_year.addItems(["", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5", "Year 6"])
        self.f_year.setFixedHeight(32)
        yc.addWidget(self.f_year)
        yr_sec.addLayout(yc)

        sc = QVBoxLayout()
        sc.setSpacing(3)
        sc.addWidget(self._lbl("SECTION"))
        self.f_section = QComboBox()
        self.f_section.addItems(["", "A", "B", "C", "D", "E", "F"])
        self.f_section.setFixedHeight(32)
        sc.addWidget(self.f_section)
        yr_sec.addLayout(sc)

        layout.addLayout(yr_sec)
        layout.addStretch()

        # Status
        self.status_lbl = QLabel("")
        self.status_lbl.setFont(QFont("Courier New", 8))
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setMinimumHeight(34)
        self.status_lbl.setStyleSheet(
            "color:#4fffb0; border:none; background:transparent;"
        )
        layout.addWidget(self.status_lbl)

        # Submit button (full width, green)
        self.btn_submit = QPushButton("Register && Capture Face →")
        self.btn_submit.setObjectName("btnSubmit")
        self.btn_submit.setFixedHeight(44)
        self.btn_submit.clicked.connect(self._on_submit)
        layout.addWidget(self.btn_submit)

        # Secondary reset button (full width, ghost)
        self.btn_reset = QPushButton("start new registration")
        self.btn_reset.setFixedHeight(34)
        self.btn_reset.setStyleSheet(
            "QPushButton {"
            "  background:transparent;"
            "  border:1px solid #1a1d28;"
            "  border-radius:6px;"
            "  color:#2a2f42;"
            "  font-size:10px;"
            "}"
            "QPushButton:hover {"
            "  border-color:#2a2f42;"
            "  color:#6b7292;"
            "}"
        )
        self.btn_reset.clicked.connect(self._reset)
        layout.addWidget(self.btn_reset)

        return panel

    def _field(self, layout, label, placeholder, is_khmer=False):
        layout.addWidget(self._lbl(label, is_khmer=is_khmer))
        inp = QLineEdit()
        inp.setPlaceholderText(placeholder)
        if is_khmer:
            inp.setObjectName("khmerInput")
            inp.setFixedHeight(35)
            inp.setFont(get_khmer_font(16))
        else:
            inp.setFixedHeight(32)
        layout.addWidget(inp)
        return inp

    def _lbl(self, text, is_khmer=False):
        l = QLabel(text)
        has_khmer = is_khmer or any('\u1780' <= char <= '\u17FF' for char in text)
        
        if has_khmer:
            l.setObjectName("khmerLabel")
            l.setFont(get_khmer_font(15, bold=True))
        else:
            l.setFont(QFont("Courier New", 7, QFont.Weight.Bold))
        
        self._field_labels.append(l)
        c = self._colors()
        l.setStyleSheet(f"color:{c['muted']}; border:none; background:transparent;")
        return l

    def _build_badges(self):
        c = self._colors()
        while self.badges_layout.count():
            item = self.badges_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for i, (instr, variant) in enumerate(POSE_INSTRUCTIONS):
            badge = QLabel(f"{i + 1}")
            badge.setFixedSize(26, 26)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setFont(QFont("Courier New", 8, QFont.Weight.Bold))

            if i in self._captured:
                style = (
                    f"background:{c['accent']}; color:{c['page']};"
                    "border-radius:13px; border:none;"
                )
            elif i == self._step and self._form_locked:
                style = (
                    f"background:{c['warn']}; color:{c['page']};"
                    "border-radius:13px; border:none;"
                )
            else:
                style = (
                    f"background:{c['panel']}; color:{c['subtle']};"
                    f"border-radius:13px; border:1px solid {c['border_soft']};"
                )

            badge.setStyleSheet(style)
            badge.setToolTip(instr)
            self.badges_layout.addWidget(badge)

        self.badges_layout.addStretch()

    # ── Model loading ─────────────────────────────────────────────────────────
    def _load_model(self):
        self.cam_label.setText("loading InsightFace model...\nplease wait")
        self.loader = ModelLoader(self.face_capture)
        self.loader.done.connect(self._on_model_loaded)
        self.loader.start()

    @pyqtSlot(bool, str)
    def _on_model_loaded(self, ok, err):
        if ok:
            self.cam_label.setText("model ready ✓\nfill in the form to start")
            self._set_status("InsightFace loaded — fill in form to begin", "ok")
        else:
            self.cam_label.setText(f"model load failed:\n{err}")
            self._set_status(f"Error: {err}", "err")

    # ── Camera ────────────────────────────────────────────────────────────────
    def _start_camera(self):
        if self.cam_worker:
            return
        camera_index = config.CAMERA_INDEX
        self._set_status(f"opening camera index {camera_index}...", "info")
        self.cam_worker = CameraWorker(self.face_capture, camera_index)
        self.cam_worker.frame_ready.connect(self._update_frame)
        self.cam_worker.face_detected.connect(self._on_face_detected)
        self.cam_worker.camera_error.connect(self._on_camera_error)
        self.cam_worker.finished.connect(self._on_camera_finished)
        self.cam_worker.start()

    @pyqtSlot(str)
    def _on_camera_error(self, message):
        self._set_status(message, "err")
        self.cam_label.setText(message)

    @pyqtSlot()
    def _on_camera_finished(self):
        if self.cam_worker and not self.cam_worker.isRunning():
            self.cam_worker = None

    @pyqtSlot(QImage)
    def _update_frame(self, qimg):
        pixmap = QPixmap.fromImage(qimg).scaled(
            self.cam_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.cam_label.setPixmap(pixmap)

    @pyqtSlot(object)
    def _on_face_detected(self, result):
        c = self._colors()
        if self._capturing:
            return
        if result.detected:
            self.btn_capture.setEnabled(True)
            self._dot.setStyleSheet(
                f"color:{c['accent']}; border:none; background:transparent;"
            )
            self.instr_label.setStyleSheet(
                f"color:{c['accent']}; border:none; background:transparent;"
            )
        else:
            self.btn_capture.setEnabled(False)
            self._dot.setStyleSheet(
                f"color:{c['warn']}; border:none; background:transparent;"
            )
            self.instr_label.setStyleSheet(
                f"color:{c['warn']}; border:none; background:transparent;"
            )

    def stop_camera(self):
        if self.cam_worker:
            self.cam_worker.stop()
            self.cam_worker = None

    def restart_camera_if_active(self):
        was_running = self.cam_worker is not None
        if not was_running:
            return False

        self.stop_camera()
        if self._form_locked:
            self.cam_label.setText(
                f"switching to camera index {config.CAMERA_INDEX}..."
            )
            self._start_camera()
        return True

    # ── Photo pick ────────────────────────────────────────────────────────────
    def _pick_photo(self, event):
        if self._form_locked:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Photo", "",
            "Images (*.jpg *.jpeg *.png *.webp)"
        )
        if path:
            self._photo_path = path
            pix = QPixmap(path).scaled(
                192, 192,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            self.photo_label.setPixmap(pix)

    # ── Form submit ───────────────────────────────────────────────────────────
    def load_student_for_face(self, student_id: str) -> bool:
        """Prefill the form with an imported profile so only face capture is needed."""
        student = get_student(student_id)
        if not student:
            self._set_status(f"Student {student_id} was not found", "err")
            return False

        self._reset()
        self._loaded_existing_profile = True

        self.f_id.setText(student["student_id"] or "")
        self.f_name_en.setText(student["name_en"] or "")
        self.f_name_kh.setText(student["name_kh"] or "")
        self.f_contact.setText(student["contact"] or "")

        year = student.get("year")
        year_text = f"Year {year}" if year else ""
        year_idx = self.f_year.findText(year_text)
        self.f_year.setCurrentIndex(year_idx if year_idx >= 0 else 0)

        section = student.get("section") or ""
        section_idx = self.f_section.findText(section)
        self.f_section.setCurrentIndex(section_idx if section_idx >= 0 else 0)

        photo_path = student.get("photo_path")
        if photo_path and os.path.exists(photo_path):
            self._photo_path = photo_path
            pix = QPixmap(photo_path).scaled(
                192, 192,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            self.photo_label.setPixmap(pix)

        self._set_status(
            f"loaded imported profile {student['student_id']} - ready for face capture",
            "ok"
        )
        return True

    def _on_submit(self):
        sid     = self.f_id.text().strip()
        name_en = self.f_name_en.text().strip()

        if not sid:
            self._set_status("Student ID is required", "err")
            return
        if not name_en:
            self._set_status("English name is required", "err")
            return
        if not self.face_capture.is_loaded:
            self._set_status("InsightFace model not loaded yet", "err")
            return

        self._form_locked = True
        self.btn_submit.setEnabled(False)
        self.btn_submit.setText("Registered ✓")
        for f in [self.f_id, self.f_name_en, self.f_name_kh,
                  self.f_contact, self.f_year, self.f_section]:
            f.setEnabled(False)

        self._step           = 0
        self._captured       = {}
        self._all_embeddings = []
        self._go_to_step(0)
        self._start_camera()

    # ── Capture flow ──────────────────────────────────────────────────────────
    def _go_to_step(self, idx):
        self._step      = idx
        self._capturing = False

        if idx >= len(POSE_INSTRUCTIONS):
            self._finalize()
            return

        instr, variant = POSE_INSTRUCTIONS[idx]
        self.instr_label.setText(
            f"step {idx + 1}/{len(POSE_INSTRUCTIONS)}: {instr}"
        )
        self.btn_capture.setEnabled(False)
        self.btn_skip.setEnabled(True)
        self.btn_capture.setText("[ Capture ]")
        self.progress.setValue(len(self._captured))
        self._build_badges()
        self._set_status(f"step {idx + 1} — position: {instr}", "info")

    def _do_capture(self):
        if self._capturing:
            return
        self._capturing       = True
        self.btn_capture.setEnabled(False)
        self.btn_skip.setEnabled(False)

        self._frame_count     = 0
        self._step_embeddings = []
        self._capture_timer   = QTimer(self)
        self._capture_timer.timeout.connect(self._capture_frame)
        self._capture_timer.start(FRAME_INTERVAL_MS)

    def _capture_frame(self):
        if self._frame_count >= SAMPLES_PER_STEP:
            self._capture_timer.stop()
            self._finish_step()
            return

        self._frame_count += 1
        self.btn_capture.setText(f"[ {self._frame_count}/{SAMPLES_PER_STEP} ]")
        self._set_status(
            f"capturing frame {self._frame_count}/{SAMPLES_PER_STEP}...", "info"
        )

        if self.cam_worker and self.cam_worker._cap:
            ret, frame = self.cam_worker._cap.read()
            if ret:
                frame  = cv2.flip(frame, 1)
                result = self.face_capture.process_frame(frame)
                if result.detected and result.embedding is not None:
                    self._step_embeddings.append(result.embedding)

    def _finish_step(self):
        if self._step_embeddings:
            for e in self._step_embeddings:
                self._all_embeddings.append(e)
            self._captured[self._step] = True
            self._set_status(
                f"✓ step {self._step + 1} captured "
                f"({len(self._step_embeddings)}/{SAMPLES_PER_STEP} frames valid)",
                "ok"
            )
        else:
            self._set_status(
                f"⚠ no face in step {self._step + 1} — skipped", "warn"
            )

        QTimer.singleShot(600, lambda: self._go_to_step(self._step + 1))

    def _do_skip(self):
        self._set_status(f"skipped step {self._step + 1}", "info")
        self._go_to_step(self._step + 1)

    # ── Finalize ──────────────────────────────────────────────────────────────
    def _finalize(self):
        self.btn_capture.setEnabled(False)
        self.btn_skip.setEnabled(False)
        self.instr_label.setText("processing...")
        self._set_status("building final face embedding...", "info")

        if not self._all_embeddings:
            self._set_status(
                "✗ no face embeddings collected — please retry", "err"
            )
            return

        try:
            final_emb  = average_embeddings(self._all_embeddings)

            photo_path = self._photo_path

            year_str = self.f_year.currentText().replace("Year ", "")
            year_val = int(year_str) if year_str.isdigit() else None

            ok = save_student(
                student_id = self.f_id.text().strip(),
                name_en    = self.f_name_en.text().strip(),
                name_kh    = self.f_name_kh.text().strip(),
                year       = year_val,
                section    = self.f_section.currentText(),
                contact    = self.f_contact.text().strip(),
                embedding  = final_emb,
                photo_path = photo_path,
                keep_profile_sync = self._loaded_existing_profile,
            )

            if not ok:
                self._set_status("✗ local save failed — check logs", "err")
                return

            # Reveal ID badge in Panel 1
            self._badge_sid.setText(self.f_id.text().strip())
            self._badge_name.setText(self.f_name_en.text().strip())
            self._id_badge.setVisible(True)

            self._set_status(
                f"✓ saved! {len(self._all_embeddings)} embeddings "
                f"from {len(self._captured)}/15 poses — syncing...",
                "ok"
            )
            self.instr_label.setText("registration complete ✓")
            self.progress.setValue(len(POSE_INSTRUCTIONS))
            QTimer.singleShot(1000, self._try_sync_now)

        except Exception as e:
            self._set_status(f"✗ error: {e}", "err")

    def _try_sync_now(self):
        self._set_status("syncing to cloud...", "info")
        result = self.uploader.sync_now()
        if result["synced"] > 0:
            self._set_status("✓ synced to cloud successfully!", "ok")
        elif result["failed"] > 0:
            self._set_status(
                "⚠ cloud offline — saved locally, will sync when online", "warn"
            )

    # ── Reset ─────────────────────────────────────────────────────────────────
    def _reset(self):
        c = self._colors()
        self.stop_camera()
        self._step           = 0
        self._captured       = {}
        self._all_embeddings = []
        self._capturing      = False
        self._form_locked    = False
        self._photo_path     = None
        self._loaded_existing_profile = False

        for f in [self.f_id, self.f_name_en, self.f_name_kh, self.f_contact]:
            f.clear()
            f.setEnabled(True)
        self.f_year.setCurrentIndex(0);    self.f_year.setEnabled(True)
        self.f_section.setCurrentIndex(0); self.f_section.setEnabled(True)

        self.photo_label.clear()
        self.photo_label.setText("📷\n\nclick to upload")
        self._id_badge.setVisible(False)

        self.btn_submit.setEnabled(True)
        self.btn_submit.setText("Register && Capture Face →")
        self.btn_capture.setEnabled(False)
        self.btn_skip.setEnabled(False)
        self.progress.setValue(0)
        self.cam_label.setText("camera stopped\nclick register to start")
        self.instr_label.setText("complete the form first →")
        self.instr_label.setStyleSheet(
            f"color:{c['subtle']}; border:none; background:transparent;"
        )
        self._dot.setStyleSheet(
            f"color:{c['subtle']}; border:none; background:transparent;"
        )
        self._set_status("ready for new registration", "")
        self._build_badges()

    # ── Status helper ─────────────────────────────────────────────────────────
    def _set_status(self, msg, kind=""):
        c = self._colors()
        colors = {
            "ok":   c["accent"],
            "err":  c["err"],
            "warn": c["warn"],
            "info": c["muted"],
            "":     c["subtle"],
        }
        self.status_lbl.setText(msg)
        self.status_lbl.setStyleSheet(
            f"color:{colors.get(kind, '#6b7292')};"
            "border:none; background:transparent;"
        )
