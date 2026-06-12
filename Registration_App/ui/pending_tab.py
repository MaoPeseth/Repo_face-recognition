"""
Registration_App/ui/pending_tab.py
====================================
Shows locally saved students and their profile/face sync status.
"""

from PyQt6.QtCore import QThread, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.local_db import count_needing_face, count_pending, count_total, get_all


class SyncWorker(QThread):
    done = pyqtSignal(dict)

    def __init__(self, uploader):
        super().__init__()
        self.uploader = uploader

    def run(self):
        result = self.uploader.sync_now()
        self.done.emit(result)


class PendingTab(QWidget):

    def __init__(self, uploader):
        super().__init__()
        self.uploader = uploader
        self._worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Pending Sync")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()

        self.status_lbl = QLabel("")
        self.status_lbl.setFont(QFont("Segoe UI", 11))
        header.addWidget(self.status_lbl)

        self.btn_sync = QPushButton("Sync Now →")
        self.btn_sync.setFixedWidth(120)
        self.btn_sync.clicked.connect(self._sync_now)
        header.addWidget(self.btn_sync)

        layout.addLayout(header)

        stats = QHBoxLayout()
        self.lbl_total = self._stat_card("Total registered", "0")
        self.lbl_pending = self._stat_card("Pending upload", "0")
        self.lbl_synced = self._stat_card("Fully synced", "0")
        self.lbl_face = self._stat_card("Needs face", "0")
        stats.addWidget(self.lbl_total[0])
        stats.addWidget(self.lbl_pending[0])
        stats.addWidget(self.lbl_synced[0])
        stats.addWidget(self.lbl_face[0])
        stats.addStretch()
        layout.addLayout(stats)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Student ID", "Name", "Year/Section",
            "Status", "Created", "Last Synced",
        ])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table, 1)

        self.refresh()

    def _stat_card(self, label, value):
        frame = QFrame()
        frame.setFixedHeight(70)
        frame.setMinimumWidth(160)
        vl = QVBoxLayout(frame)
        vl.setContentsMargins(14, 10, 14, 10)
        val_lbl = QLabel(value)
        val_lbl.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        lbl = QLabel(label)
        lbl.setFont(QFont("Segoe UI", 9))
        vl.addWidget(val_lbl)
        vl.addWidget(lbl)
        return frame, val_lbl

    def refresh(self):
        rows = get_all()
        total = count_total()
        pend = count_pending()
        need_face = count_needing_face()
        fully_synced = sum(1 for row in rows if row[6] and row[7])

        self.lbl_total[1].setText(str(total))
        self.lbl_pending[1].setText(str(pend))
        self.lbl_synced[1].setText(str(fully_synced))
        self.lbl_face[1].setText(str(need_face))

        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            (
                sid, name_en, year, section,
                student_synced, face_synced, has_face,
                synced, sync_error, created_at, profile_synced_at, face_synced_at,
            ) = row

            self.table.setItem(i, 0, QTableWidgetItem(sid))
            self.table.setItem(i, 1, QTableWidgetItem(name_en))
            self.table.setItem(i, 2, QTableWidgetItem(
                f"Y{year} {section}" if year else section or "—"
            ))

            status_item = self._status_item(
                synced, sync_error, student_synced, has_face, face_synced
            )
            self.table.setItem(i, 3, status_item)
            self.table.setItem(i, 4, QTableWidgetItem(
                str(created_at)[:16] if created_at else "—"
            ))
            last_synced = face_synced_at or profile_synced_at
            self.table.setItem(i, 5, QTableWidgetItem(
                str(last_synced)[:16] if last_synced else "—"
            ))

    def _status_item(self, synced, sync_error, student_synced, has_face, face_synced):
        if sync_error:
            item = QTableWidgetItem("✗ Error")
            item.setForeground(QColor("#ff5f5f"))
            item.setToolTip(sync_error)
        elif not student_synced:
            item = QTableWidgetItem("Profile pending")
            item.setForeground(QColor("#ffb84f"))
        elif not has_face:
            item = QTableWidgetItem("Needs face")
            item.setForeground(QColor("#ffb84f"))
        elif synced:
            item = QTableWidgetItem("✓ Fully synced")
            item.setForeground(QColor("#4fffb0"))
        elif not face_synced:
            item = QTableWidgetItem("Face pending")
            item.setForeground(QColor("#ffb84f"))
        else:
            item = QTableWidgetItem("Pending")
            item.setForeground(QColor("#ffb84f"))
        return item

    def _sync_now(self):
        if self._worker and self._worker.isRunning():
            return
        self.btn_sync.setEnabled(False)
        self.btn_sync.setText("Syncing...")
        self.status_lbl.setText("Connecting to cloud...")

        self._worker = SyncWorker(self.uploader)
        self._worker.done.connect(self._on_sync_done)
        self._worker.start()

    @pyqtSlot(dict)
    def _on_sync_done(self, result):
        self.btn_sync.setEnabled(True)
        self.btn_sync.setText("Sync Now →")
        synced = result.get("synced", 0)
        profiles = result.get("profiles", 0)
        faces = result.get("faces", 0)
        failed = result.get("failed", 0)
        if synced > 0:
            self.status_lbl.setText(f"✓ {profiles} profiles, {faces} faces")
            self.status_lbl.setStyleSheet("color: #4fffb0;")
        elif failed > 0:
            errors = result.get("errors", [])
            self.status_lbl.setText(errors[0] if errors else "✗ Sync failed")
            self.status_lbl.setStyleSheet("color: #ff5f5f;")
        else:
            self.status_lbl.setText("Nothing to sync")
            self.status_lbl.setStyleSheet("")
        self.refresh()
