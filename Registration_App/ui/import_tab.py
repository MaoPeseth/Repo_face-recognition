"""
Registration_App/ui/import_tab.py
===================================
Bulk profile import from an Excel template.
"""

import os

from PyQt6.QtCore import Qt, QThread, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.local_db import get_students_needing_face, save_imported_student


TEMPLATE_HEADERS = [
    "student_id",
    "name_en",
    "name_kh",
    "year",
    "section",
    "contact",
    "picture_path",
]


class ImportSyncWorker(QThread):
    done = pyqtSignal(dict)

    def __init__(self, uploader):
        super().__init__()
        self.uploader = uploader

    def run(self):
        self.done.emit(self.uploader.sync_now())


class ImportTab(QWidget):
    import_done = pyqtSignal()
    capture_requested = pyqtSignal(str)

    def __init__(self, uploader):
        super().__init__()
        self.uploader = uploader
        self._sync_worker = None
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Excel Import")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()

        self.btn_template = QPushButton("Download Template")
        self.btn_template.clicked.connect(self._download_template)
        header.addWidget(self.btn_template)

        self.btn_import = QPushButton("Import Template")
        self.btn_import.clicked.connect(self._import_template)
        header.addWidget(self.btn_import)

        self.btn_sync = QPushButton("Sync Profiles Now")
        self.btn_sync.clicked.connect(self._sync_now)
        header.addWidget(self.btn_sync)
        layout.addLayout(header)

        self.summary_lbl = QLabel(
            "Download the template, fill student profiles, then import it. "
            "Profiles sync immediately; face capture can be completed later."
        )
        self.summary_lbl.setWordWrap(True)
        layout.addWidget(self.summary_lbl)

        stats = QHBoxLayout()
        self.lbl_imported = self._stat_card("Last import", "0 saved")
        self.lbl_needs_face = self._stat_card("Needs face", "0")
        self.lbl_sync = self._stat_card("Last sync", "-")
        stats.addWidget(self.lbl_imported[0])
        stats.addWidget(self.lbl_needs_face[0])
        stats.addWidget(self.lbl_sync[0])
        stats.addStretch()
        layout.addLayout(stats)

        face_row = QHBoxLayout()
        face_title = QLabel("Students Waiting For Face Capture")
        face_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        face_row.addWidget(face_title)
        face_row.addStretch()
        self.btn_capture = QPushButton("Capture Selected Face")
        self.btn_capture.clicked.connect(self._capture_selected)
        face_row.addWidget(self.btn_capture)
        layout.addLayout(face_row)

        self.face_table = QTableWidget()
        self.face_table.setColumnCount(5)
        self.face_table.setHorizontalHeaderLabels([
            "Student ID", "Name", "Khmer Name", "Year/Section", "Photo"
        ])
        self.face_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.face_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.face_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.face_table.itemDoubleClicked.connect(self._capture_selected)
        layout.addWidget(self.face_table, 1)

        result_title = QLabel("Import Results")
        result_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        layout.addWidget(result_title)

        self.result_table = QTableWidget()
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels([
            "Row", "Student ID", "Name", "Status", "Message"
        ])
        self.result_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.result_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.result_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.result_table.setFixedHeight(190)
        layout.addWidget(self.result_table)

    def _stat_card(self, label, value):
        frame = QFrame()
        frame.setFixedHeight(70)
        frame.setMinimumWidth(160)
        vl = QVBoxLayout(frame)
        vl.setContentsMargins(14, 10, 14, 10)
        val_lbl = QLabel(value)
        val_lbl.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        lbl = QLabel(label)
        lbl.setFont(QFont("Segoe UI", 9))
        vl.addWidget(val_lbl)
        vl.addWidget(lbl)
        return frame, val_lbl

    def refresh(self):
        rows = get_students_needing_face()
        self.lbl_needs_face[1].setText(str(len(rows)))
        self.face_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            sid, name_en, name_kh, year, section, contact, photo_path = row
            self.face_table.setItem(i, 0, QTableWidgetItem(sid))
            self.face_table.setItem(i, 1, QTableWidgetItem(name_en))
            self.face_table.setItem(i, 2, QTableWidgetItem(name_kh or ""))
            self.face_table.setItem(i, 3, QTableWidgetItem(
                f"Y{year} {section}" if year else section or "-"
            ))
            self.face_table.setItem(i, 4, QTableWidgetItem(
                os.path.basename(photo_path) if photo_path else "-"
            ))

    def _download_template(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill
            from openpyxl.worksheet.datavalidation import DataValidation
        except Exception:
            QMessageBox.warning(
                self,
                "Missing dependency",
                "openpyxl is required to create Excel templates. "
                "Install it with: pip install openpyxl",
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Registration Template",
            "student_registration_template.xlsx",
            "Excel Workbook (*.xlsx)",
        )
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"

        wb = Workbook()
        ws = wb.active
        ws.title = "Students"
        ws.append(TEMPLATE_HEADERS)
        ws.append([
            "TEE001",
            "Sok Dara",
            "សុខ ដារ៉ា",
            1,
            "A",
            "012345678",
            r"C:\photos\TEE001.jpg",
        ])

        header_fill = PatternFill("solid", fgColor="1E2230")
        header_font = Font(color="FFFFFF", bold=True)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
        widths = [18, 24, 24, 10, 12, 18, 44]
        for idx, width in enumerate(widths, 1):
            ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = width
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = "A1:G200"

        year_validation = DataValidation(
            type="whole",
            operator="between",
            formula1="1",
            formula2="6",
            allow_blank=True,
        )
        ws.add_data_validation(year_validation)
        year_validation.add("D2:D500")

        info = wb.create_sheet("Instructions")
        info.append(["Column", "Required", "Notes"])
        info.append(["student_id", "Yes", "Unique student ID."])
        info.append(["name_en", "Yes", "Student name in English."])
        info.append(["name_kh", "No", "Student name in Khmer."])
        info.append(["year", "No", "Number from 1 to 6."])
        info.append(["section", "No", "Class/section label."])
        info.append(["contact", "No", "Phone, email, or guardian contact."])
        info.append([
            "picture_path",
            "No",
            "Absolute path, or path relative to this workbook file.",
        ])
        for cell in info[1]:
            cell.fill = header_fill
            cell.font = header_font
        info.column_dimensions["A"].width = 18
        info.column_dimensions["B"].width = 12
        info.column_dimensions["C"].width = 60

        wb.save(path)
        QMessageBox.information(self, "Template saved", f"Template saved to:\n{path}")

    def _import_template(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Registration Template",
            "",
            "Excel Workbook (*.xlsx)",
        )
        if not path:
            return

        try:
            from openpyxl import load_workbook
        except Exception:
            QMessageBox.warning(
                self,
                "Missing dependency",
                "openpyxl is required to import Excel templates. "
                "Install it with: pip install openpyxl",
            )
            return

        results = []
        saved = 0
        seen = set()
        base_dir = os.path.dirname(os.path.abspath(path))

        try:
            wb = load_workbook(path, data_only=True)
            ws = wb["Students"] if "Students" in wb.sheetnames else wb.active
            headers = self._normalize_headers(ws)
            missing = [h for h in ("student_id", "name_en") if h not in headers]
            if missing:
                QMessageBox.warning(
                    self,
                    "Invalid template",
                    f"Missing required column(s): {', '.join(missing)}",
                )
                return

            for row_idx in range(2, ws.max_row + 1):
                row = self._row_dict(ws, headers, row_idx)
                if not any(str(v).strip() for v in row.values() if v is not None):
                    continue

                sid = str(row.get("student_id") or "").strip()
                name_en = str(row.get("name_en") or "").strip()
                name_kh = str(row.get("name_kh") or "").strip()
                section = str(row.get("section") or "").strip()
                contact = str(row.get("contact") or "").strip()
                picture_path = str(row.get("picture_path") or "").strip()

                if not sid:
                    results.append((row_idx, "", name_en, "Error", "Student ID is required"))
                    continue
                if not name_en:
                    results.append((row_idx, sid, "", "Error", "English name is required"))
                    continue
                if sid in seen:
                    results.append((row_idx, sid, name_en, "Error", "Duplicate ID in file"))
                    continue
                seen.add(sid)

                try:
                    year = self._parse_year(row.get("year"))
                except ValueError as exc:
                    results.append((row_idx, sid, name_en, "Error", str(exc)))
                    continue

                if picture_path:
                    picture_path = os.path.expanduser(picture_path)
                    if not os.path.isabs(picture_path):
                        picture_path = os.path.join(base_dir, picture_path)
                    if not os.path.exists(picture_path):
                        results.append((row_idx, sid, name_en, "Error", "Picture path not found"))
                        continue

                ok = save_imported_student(
                    student_id=sid,
                    name_en=name_en,
                    name_kh=name_kh,
                    year=year,
                    section=section,
                    contact=contact,
                    photo_path=picture_path or None,
                )
                if ok:
                    saved += 1
                    results.append((row_idx, sid, name_en, "Saved", "Ready for profile sync"))
                else:
                    results.append((row_idx, sid, name_en, "Error", "Local save failed"))

        except Exception as exc:
            QMessageBox.critical(self, "Import failed", str(exc))
            return

        self._show_results(results)
        self.lbl_imported[1].setText(f"{saved} saved")
        self.refresh()
        self.import_done.emit()
        if saved:
            self._sync_now()

    def _normalize_headers(self, ws):
        aliases = {
            "studentid": "student_id",
            "student_id": "student_id",
            "id": "student_id",
            "nameen": "name_en",
            "name_eng": "name_en",
            "nameenglish": "name_en",
            "name_en": "name_en",
            "namekh": "name_kh",
            "name_kh": "name_kh",
            "namekhmer": "name_kh",
            "year": "year",
            "section": "section",
            "class": "section",
            "contact": "contact",
            "phone": "contact",
            "picture": "picture_path",
            "photo": "picture_path",
            "photo_path": "picture_path",
            "picture_path": "picture_path",
            "image_path": "picture_path",
        }
        headers = {}
        for col in range(1, ws.max_column + 1):
            raw = ws.cell(row=1, column=col).value
            key = str(raw or "").strip().lower().replace(" ", "").replace("-", "_")
            key = aliases.get(key, key)
            if key in TEMPLATE_HEADERS:
                headers[key] = col
        return headers

    def _row_dict(self, ws, headers, row_idx):
        data = {}
        for key, col in headers.items():
            data[key] = ws.cell(row=row_idx, column=col).value
        return data

    def _parse_year(self, value):
        if value in (None, ""):
            return None
        text = str(value).strip()
        if text.lower().startswith("year "):
            text = text[5:].strip()
        try:
            year = int(float(text))
        except Exception:
            raise ValueError("Year must be a number")
        if year < 1 or year > 6:
            raise ValueError("Year must be between 1 and 6")
        return year

    def _show_results(self, results):
        self.result_table.setRowCount(len(results))
        for i, (row_idx, sid, name, status, message) in enumerate(results):
            values = [row_idx, sid, name, status, message]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if status == "Saved":
                    item.setForeground(QColor("#4fffb0"))
                elif status == "Error":
                    item.setForeground(QColor("#ff5f5f"))
                self.result_table.setItem(i, col, item)

    def _sync_now(self):
        if self._sync_worker and self._sync_worker.isRunning():
            return
        self.btn_sync.setEnabled(False)
        self.btn_sync.setText("Syncing...")
        self.lbl_sync[1].setText("syncing...")
        self._sync_worker = ImportSyncWorker(self.uploader)
        self._sync_worker.done.connect(self._on_sync_done)
        self._sync_worker.start()

    @pyqtSlot(dict)
    def _on_sync_done(self, result):
        self.btn_sync.setEnabled(True)
        self.btn_sync.setText("Sync Profiles Now")
        profiles = result.get("profiles", 0)
        faces = result.get("faces", 0)
        failed = result.get("failed", 0)
        if profiles or faces:
            self.lbl_sync[1].setText(f"{profiles} profiles, {faces} faces")
        elif failed:
            self.lbl_sync[1].setText("sync failed")
        else:
            self.lbl_sync[1].setText("nothing pending")
        self.refresh()
        self.import_done.emit()

    def _capture_selected(self, *_):
        selected = self.face_table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Select student", "Select a student row first.")
            return
        row = selected[0].row()
        item = self.face_table.item(row, 0)
        if item:
            self.capture_requested.emit(item.text().strip())
