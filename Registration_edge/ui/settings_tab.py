"""
Registration_App/ui/settings_tab.py
=====================================
Settings tab — configure cloud URL, camera index, etc.
"""

import os
import subprocess

import cv2
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFrame, QSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFont
import config
from ui.font_util import get_mixed_font


def _windows_camera_names():
    if os.name != "nt":
        return []

    command = (
        "Get-CimInstance Win32_PnPEntity | "
        "Where-Object { $_.PNPClass -in @('Camera','Image') -or "
        "$_.Name -match 'camera|webcam|capture|video' } | "
        "Select-Object -ExpandProperty Name"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except Exception:
        return []

    if result.returncode != 0:
        return []

    names = []
    for line in result.stdout.splitlines():
        name = line.strip()
        if name and name not in names:
            names.append(name)
    return names


def _probe_camera_indexes(max_index=10):
    backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
    cameras = []

    for index in range(max_index + 1):
        cap = None
        try:
            cap = cv2.VideoCapture(index, backend)
            if not cap or not cap.isOpened():
                continue

            ok, frame = cap.read()
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            if ok and frame is not None:
                height, width = frame.shape[:2]

            cameras.append({
                "index": index,
                "status": "Ready" if ok else "Opens, no frame",
                "resolution": f"{width} x {height}" if width and height else "Unknown",
            })
        except Exception as exc:
            print(f"[Camera Scan] index {index}: error: {exc}")
        finally:
            if cap:
                cap.release()

    return cameras


class CameraScanWorker(QThread):
    done = pyqtSignal(object)

    def run(self):
        names = _windows_camera_names()
        cameras = _probe_camera_indexes()

        print("\n[Camera Scan] Camera modules reported by OS:")
        if names:
            for i, name in enumerate(names):
                print(f"  module {i}: {name}")
        else:
            print("  none")

        print("[Camera Scan] OpenCV camera indexes:")
        if cameras:
            for pos, cam in enumerate(cameras):
                name = names[pos] if pos < len(names) else "Unknown camera module"
                print(
                    f"  index {cam['index']}: {name} | "
                    f"{cam['status']} | {cam['resolution']}"
                )
        else:
            print("  no usable OpenCV camera indexes found")

        self.done.emit({"names": names, "cameras": cameras})


class SettingsTab(QWidget):
    camera_index_changed = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self._camera_worker = None
        self._has_scanned_cameras = False
        self._build_ui()

    def _cloud_url_text(self):
        url = self.f_cloud_url.text().strip().rstrip("/")
        return url or "http://localhost:5000"

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("Settings")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)

        # Cloud URL
        layout.addWidget(self._section("Cloud Server"))
        row = QHBoxLayout()
        self.f_cloud_url = QLineEdit(config.CLOUD_URL)
        self.f_cloud_url.setFixedHeight(36)
        btn_test = QPushButton("Test Connection")
        btn_test.setFixedWidth(140)
        btn_test.clicked.connect(self._test_cloud)
        row.addWidget(self.f_cloud_url)
        row.addWidget(btn_test)
        layout.addLayout(row)

        self.cloud_status = QLabel("")
        self.cloud_status.setFont(QFont("Segoe UI", 10))
        layout.addWidget(self.cloud_status)

        # Camera index
        layout.addWidget(self._section("Camera"))
        cam_row = QHBoxLayout()
        cam_row.addWidget(QLabel("USB Camera Index:"))
        self.f_cam = QSpinBox()
        self.f_cam.setRange(0, 10)
        self.f_cam.setValue(config.CAMERA_INDEX)
        self.f_cam.setFixedWidth(80)
        cam_row.addWidget(self.f_cam)

        btn_scan = QPushButton("Scan Cameras")
        btn_scan.setFixedWidth(130)
        btn_scan.clicked.connect(self._scan_cameras)
        self.btn_scan = btn_scan
        cam_row.addWidget(btn_scan)

        btn_use = QPushButton("Use Selected")
        btn_use.setFixedWidth(120)
        btn_use.clicked.connect(self._use_selected_camera)
        self.btn_use_camera = btn_use
        cam_row.addWidget(btn_use)

        cam_row.addStretch()
        layout.addLayout(cam_row)

        self.camera_table = QTableWidget()
        self.camera_table.setColumnCount(4)
        self.camera_table.setHorizontalHeaderLabels([
            "Index", "Camera module / name", "Status", "Resolution"
        ])
        self.camera_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.camera_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.camera_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.camera_table.setFixedHeight(150)
        self.camera_table.itemDoubleClicked.connect(self._use_selected_camera)
        layout.addWidget(self.camera_table)

        self.camera_status = QLabel("Click Scan Cameras to list available camera indexes.")
        self.camera_status.setFont(QFont("Segoe UI", 10))
        self.camera_status.setWordWrap(True)
        layout.addWidget(self.camera_status)

        # Apply button
        btn_apply = QPushButton("Apply Settings")
        btn_apply.setFixedWidth(160)
        btn_apply.clicked.connect(self._apply)
        layout.addWidget(btn_apply)

        self.msg_lbl = QLabel("")
        layout.addWidget(self.msg_lbl)

        layout.addStretch()

        # Info section
        layout.addWidget(self._section("System Info"))
        info = QLabel(
            f"Registration DB: {config.DB_PATH}\n"
            f"Photos folder:   {config.PHOTOS_DIR}\n"
            f"Sync interval:   {config.SYNC_INTERVAL}s\n"
            f"Poses per session: {len(config.POSE_INSTRUCTIONS)}\n"
            f"Frames per pose: {config.SAMPLES_PER_STEP}"
        )
        info.setFont(QFont("Courier New", 9))
        layout.addWidget(info)

    def _section(self, text):
        lbl = QLabel(text)
        lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        return lbl

    def refresh(self):
        self.f_cloud_url.setText(config.CLOUD_URL)
        self.f_cam.setValue(config.CAMERA_INDEX)
        if not self._has_scanned_cameras:
            self._scan_cameras()

    def _test_cloud(self):
        import requests
        url = self._cloud_url_text()
        self.f_cloud_url.setText(url)
        try:
            r = requests.get(f"{url}/health", timeout=4)
            if r.status_code == 200:
                data = r.json()
                self.cloud_status.setText(
                    f"✓ Online — DB:{data.get('database','')} "
                    f"Redis:{data.get('redis','')}"
                )
                self.cloud_status.setStyleSheet("color:#4fffb0;")
            else:
                self.cloud_status.setText(f"✗ HTTP {r.status_code}")
                self.cloud_status.setStyleSheet("color:#ff5f5f;")
        except Exception as e:
            self.cloud_status.setText(f"✗ Unreachable: {e}")
            self.cloud_status.setStyleSheet("color:#ff5f5f;")

    def _apply(self):
        config.CLOUD_URL     = self._cloud_url_text()
        self.f_cloud_url.setText(config.CLOUD_URL)
        config.CAMERA_INDEX  = self.f_cam.value()
        print(f"[Settings] CAMERA_INDEX set to {config.CAMERA_INDEX}")
        self.camera_index_changed.emit(config.CAMERA_INDEX)
        self.msg_lbl.setText(
            f"✓ Settings applied — camera index {config.CAMERA_INDEX} is active"
        )
        self.msg_lbl.setStyleSheet("color:#4fffb0;")

    def _scan_cameras(self):
        if self._camera_worker and self._camera_worker.isRunning():
            return

        self.btn_scan.setEnabled(False)
        self.btn_scan.setText("Scanning...")
        self.camera_status.setText("Scanning camera indexes 0-10...")
        self.camera_table.setRowCount(0)

        self._camera_worker = CameraScanWorker()
        self._camera_worker.done.connect(self._on_cameras_scanned)
        self._camera_worker.start()

    @pyqtSlot(object)
    def _on_cameras_scanned(self, result):
        names = result.get("names", [])
        cameras = result.get("cameras", [])
        self._has_scanned_cameras = True
        self.btn_scan.setEnabled(True)
        self.btn_scan.setText("Scan Cameras")

        rows = cameras if cameras else [
            {"index": "", "status": "OS detected", "resolution": ""}
            for _ in names
        ]
        self.camera_table.setRowCount(len(rows))

        for row_index, cam in enumerate(rows):
            index = cam.get("index", "")
            if cameras:
                if names:
                    name = names[row_index] if row_index < len(names) else "Unknown camera module"
                    if len(names) != len(cameras):
                        name = f"{name} (best match)"
                else:
                    name = f"OpenCV camera index {index}"
            else:
                name = names[row_index]

            self.camera_table.setItem(row_index, 0, QTableWidgetItem(str(index)))
            self.camera_table.setItem(row_index, 1, QTableWidgetItem(name))
            self.camera_table.setItem(row_index, 2, QTableWidgetItem(cam.get("status", "")))
            self.camera_table.setItem(row_index, 3, QTableWidgetItem(cam.get("resolution", "")))

        if cameras:
            self.camera_status.setText(
                "Detected camera indexes. Names are best-effort on Windows; "
                "OpenCV index is the value used by the app."
            )
            self.camera_status.setStyleSheet("color:#4fffb0;")
            if self.f_cam.value() not in [cam["index"] for cam in cameras]:
                self.f_cam.setValue(cameras[0]["index"])
        elif names:
            self.camera_status.setText(
                "Windows sees camera modules, but OpenCV could not open an index."
            )
            self.camera_status.setStyleSheet("color:#ffb84f;")
        else:
            self.camera_status.setText("No camera modules or usable OpenCV indexes found.")
            self.camera_status.setStyleSheet("color:#ff5f5f;")

    def _use_selected_camera(self, *_):
        selected = self.camera_table.selectedItems()
        if not selected:
            self.camera_status.setText("Select a camera row first.")
            self.camera_status.setStyleSheet("color:#ffb84f;")
            return

        row = selected[0].row()
        item = self.camera_table.item(row, 0)
        if not item or not item.text().strip().isdigit():
            self.camera_status.setText("Selected row does not have an OpenCV index.")
            self.camera_status.setStyleSheet("color:#ffb84f;")
            return

        index = int(item.text())
        self.f_cam.setValue(index)
        self.camera_status.setText(f"Camera index set to {index}. Click Apply Settings to use it.")
        self.camera_status.setStyleSheet("color:#4fffb0;")
