"""
Registration_App/ui/main_window.py
====================================
Main application window with tab navigation.
Tabs: Register | Pending Sync | Settings
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QTabWidget, QStatusBar, QLabel, QPushButton,
    QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QFont

from ui.register_tab  import RegisterTab
from ui.import_tab    import ImportTab
from ui.pending_tab   import PendingTab
from ui.settings_tab  import SettingsTab
from ui.theme         import apply_dark, apply_light
from ui.font_util     import get_mixed_font
from core.uploader    import CloudUploader
from core.local_db    import count_pending, count_total


class MainWindow(QMainWindow):

    def __init__(self, app):
        super().__init__()
        self.app        = app
        self._is_dark   = True
        self.uploader   = CloudUploader(on_sync_done=self._on_sync)

        self.setWindowTitle("FaceTrack — Student Registration")
        self.setMinimumSize(1100, 700)
        self.resize(1200, 780)

        self._build_ui()
        self._start_services()

    def _build_ui(self):
        # ── Central widget ────────────────────────────────────────
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Top bar ───────────────────────────────────────────────
        topbar = QFrame()
        topbar.setObjectName("topbar")
        topbar.setFixedHeight(52)
        tb_layout = QHBoxLayout(topbar)
        tb_layout.setContentsMargins(20, 0, 20, 0)

        # Logo
        logo = QLabel("Face<span style='color:#4fffb0'>Track</span>")
        logo.setTextFormat(Qt.TextFormat.RichText)
        logo.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        tb_layout.addWidget(logo)

        subtitle = QLabel("/ Student Registration")
        subtitle.setFont(QFont("Segoe UI", 11))
        tb_layout.addWidget(subtitle)
        tb_layout.addStretch()

        # Cloud status
        self._cloud_lbl = QLabel("Cloud: checking...")
        self._cloud_lbl.setFont(QFont("Courier New", 10))
        tb_layout.addWidget(self._cloud_lbl)

        # Pending count
        self._pending_lbl = QLabel("Pending: 0")
        self._pending_lbl.setFont(QFont("Courier New", 10))
        tb_layout.addWidget(self._pending_lbl)

        # Theme toggle
        self._theme_btn = QPushButton("☀ Light")
        self._theme_btn.setFixedWidth(80)
        self._theme_btn.clicked.connect(self._toggle_theme)
        tb_layout.addWidget(self._theme_btn)

        root.addWidget(topbar)

        # ── Tab widget ────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self.register_tab = RegisterTab(self.uploader)
        self.import_tab   = ImportTab(self.uploader)
        self.pending_tab  = PendingTab(self.uploader)
        self.settings_tab = SettingsTab()
        self.settings_tab.camera_index_changed.connect(self._on_camera_index_changed)
        self.import_tab.import_done.connect(self._refresh_data_tabs)
        self.import_tab.capture_requested.connect(self._capture_imported_student)

        self.tabs.addTab(self.register_tab, "  Register Student  ")
        self.tabs.addTab(self.import_tab,   "  Excel Import  ")
        self.tabs.addTab(self.pending_tab,  "  Pending Sync  ")
        self.tabs.addTab(self.settings_tab, "  Settings  ")

        self.tabs.currentChanged.connect(self._on_tab_change)
        root.addWidget(self.tabs, 1)

        # ── Status bar ────────────────────────────────────────────
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage(
            "Ready — fill in student details and start capture"
        )

        # Apply dark theme by default
        apply_dark(self.app)
        self.register_tab.apply_theme(True)

    def _start_services(self):
        """Start uploader and status timers."""
        self.uploader.start()

        # Check cloud every 15 seconds
        self._cloud_timer = QTimer(self)
        self._cloud_timer.timeout.connect(self._check_cloud)
        self._cloud_timer.start(15000)
        self._check_cloud()

        # Update pending count every 5 seconds
        self._pending_timer = QTimer(self)
        self._pending_timer.timeout.connect(self._update_pending)
        self._pending_timer.start(5000)
        self._update_pending()

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _toggle_theme(self):
        self._is_dark = not self._is_dark
        if self._is_dark:
            apply_dark(self.app)
            self._theme_btn.setText("☀ Light")
        else:
            apply_light(self.app)
            self._theme_btn.setText("☾ Dark")
        self.register_tab.apply_theme(self._is_dark)

    def _on_tab_change(self, idx: int):
        if idx == 1:   # Import tab
            self.import_tab.refresh()
        if idx == 2:   # Pending tab
            self.pending_tab.refresh()
        if idx == 3:   # Settings tab
            self.settings_tab.refresh()

    def _check_cloud(self):
        try:
            ok = self.uploader.check_cloud()
            if ok:
                self._cloud_lbl.setText("Cloud: ✓ Online")
                self._cloud_lbl.setStyleSheet("color: #4fffb0;")
            else:
                self._cloud_lbl.setText("Cloud: ✗ Offline")
                self._cloud_lbl.setStyleSheet("color: #ff5f5f;")
        except Exception as e:
            self._cloud_lbl.setText("Cloud: ✗ Error")
            print(f"[UI] cloud check error: {e}")

    def _update_pending(self):
        try:
            n = count_pending()
            self._pending_lbl.setText(f"Pending: {n}")
            if n > 0:
                self._pending_lbl.setStyleSheet("color: #ffb84f;")
                self.tabs.setTabText(2, f"  Pending Sync ({n})  ")
            else:
                self._pending_lbl.setStyleSheet("")
                self.tabs.setTabText(2, "  Pending Sync  ")
        except Exception as e:
            print(f"[UI] pending count error: {e}")

    def _on_sync(self, result: dict):
        synced = result.get("synced", 0)
        failed = result.get("failed", 0)
        if synced > 0:
            self.status_bar.showMessage(
                f"Auto-sync: {synced} student(s) uploaded to cloud"
            )
        self._refresh_data_tabs()

    def _refresh_data_tabs(self):
        self._update_pending()
        self.pending_tab.refresh()
        self.import_tab.refresh()

    def _capture_imported_student(self, student_id: str):
        if self.register_tab.load_student_for_face(student_id):
            self.tabs.setCurrentWidget(self.register_tab)
            self.status_bar.showMessage(
                f"Loaded {student_id}. Start face capture when ready."
            )

    def _on_camera_index_changed(self, camera_index: int):
        restarted = self.register_tab.restart_camera_if_active()
        if restarted:
            self.status_bar.showMessage(
                f"Camera index changed to {camera_index}. Reopening camera..."
            )
        else:
            self.status_bar.showMessage(
                f"Camera index changed to {camera_index}. Next capture will use it."
            )

    def closeEvent(self, event):
        self.uploader.stop()
        self.register_tab.stop_camera()
        event.accept()
