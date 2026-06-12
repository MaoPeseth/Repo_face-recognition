"""
Registration_App/ui/theme.py
==============================
Dark and light theme stylesheets.
Applied to the whole QApplication.
"""

from ui.font_util import KHMER_QSS_FONT_STACK


DARK = """
QWidget {
    background-color: #0d0f14;
    color: #e8eaf2;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog {
    background-color: #0d0f14;
}
QFrame#topbar {
    background-color: #0d0f14;
    border-radius: 0;
    border-bottom: 1px solid #2a2f42;
}
QTabWidget::pane {
    border-top: 1px solid #2a2f42;
    background-color: #0d0f14;
}
QTabBar::tab {
    background-color: #161921;
    border: 1px solid #2a2f42;
    border-bottom: none;
    color: #6b7292;
    padding: 8px 20px;
}
QTabBar::tab:selected {
    background-color: #0d0f14;
    color: #e8eaf2;
}
QTabBar::tab:hover {
    color: #4fffb0;
}
QFrame {
    background-color: #161921;
    border: 1px solid #2a2f42;
    border-radius: 8px;
}
QLabel {
    background: transparent;
    border: none;
    color: #e8eaf2;
}
QLineEdit, QComboBox, QSpinBox {
    background-color: #1e2230;
    border: 1px solid #2a2f42;
    border-radius: 6px;
    padding: 7px 10px;
    color: #e8eaf2;
    font-size: 13px;
}
QLabel#khmerLabel {
    font-family: __KHMER_QSS_FONT_STACK__;
    font-size: 14px;
    font-weight: 700;
}
QLineEdit#khmerInput {
    font-family: __KHMER_QSS_FONT_STACK__;
    font-size: 16px;
    padding: 8px 10px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #4fffb0;
}
QLineEdit::placeholder {
    color: #6b7292;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #1e2230;
    border: 1px solid #2a2f42;
    selection-background-color: #2a3550;
    color: #e8eaf2;
}
QPushButton {
    background-color: #1e2230;
    border: 1px solid #2a2f42;
    border-radius: 7px;
    padding: 8px 18px;
    color: #e8eaf2;
    font-weight: 600;
    font-size: 12px;
}
QPushButton:hover {
    border-color: #4fffb0;
    color: #4fffb0;
    background-color: rgba(79,255,176,0.08);
}
QPushButton:pressed {
    background-color: rgba(79,255,176,0.15);
}
QPushButton:disabled {
    color: #3a3f55;
    border-color: #2a2f42;
    background-color: #161921;
}
QPushButton#btnCapture {
    background-color: rgba(79,255,176,0.12);
    border-color: #4fffb0;
    color: #4fffb0;
    font-size: 13px;
    padding: 10px;
}
QPushButton#btnCapture:hover {
    background-color: #4fffb0;
    color: #0d0f14;
}
QPushButton#btnSubmit {
    background-color: #4fffb0;
    border: none;
    color: #0d0f14;
    font-size: 14px;
    font-weight: 700;
    padding: 12px;
}
QPushButton#btnSubmit:hover {
    background-color: #3de8a0;
}
QPushButton#btnSubmit:disabled {
    background-color: #1e2230;
    color: #3a3f55;
}
QPushButton#btnSkip {
    background: transparent;
    border-color: #2a2f42;
    color: #6b7292;
}
QPushButton#btnSkip:hover {
    border-color: #ffb84f;
    color: #ffb84f;
}
QProgressBar {
    background-color: #1e2230;
    border: none;
    border-radius: 3px;
    height: 6px;
}
QProgressBar::chunk {
    background-color: #4fffb0;
    border-radius: 3px;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollBar:vertical {
    background: #161921;
    width: 6px;
    border-radius: 3px;
}
QScrollBar::handle:vertical {
    background: #2a2f42;
    border-radius: 3px;
}
QScrollBar::handle:vertical:hover {
    background: #4fffb0;
}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical { height: 0; }
QTableWidget {
    background-color: #161921;
    border: 1px solid #2a2f42;
    border-radius: 8px;
    gridline-color: #2a2f42;
}
QTableWidget::item {
    padding: 6px;
    border: none;
}
QTableWidget::item:selected {
    background-color: #2a3550;
    color: #e8eaf2;
}
QHeaderView::section {
    background-color: #1e2230;
    color: #6b7292;
    border: none;
    border-bottom: 1px solid #2a2f42;
    padding: 6px 10px;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}
QStatusBar {
    background-color: #161921;
    border-top: 1px solid #2a2f42;
    color: #6b7292;
    font-size: 11px;
}
QToolTip {
    background-color: #1e2230;
    border: 1px solid #2a2f42;
    color: #e8eaf2;
    padding: 4px 8px;
    border-radius: 4px;
}
""".replace("__KHMER_QSS_FONT_STACK__", KHMER_QSS_FONT_STACK)

LIGHT = """
QWidget {
    background-color: #f0f4f8;
    color: #1a2030;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog {
    background-color: #f0f4f8;
}
QFrame#topbar {
    background-color: #ffffff;
    border-radius: 0;
    border-bottom: 1px solid #c8d4e0;
}
QTabWidget::pane {
    border-top: 1px solid #c8d4e0;
    background-color: #f0f4f8;
}
QTabBar::tab {
    background-color: #e8eef4;
    border: 1px solid #c8d4e0;
    border-bottom: none;
    color: #1a2030;
    padding: 8px 20px;
}
QTabBar::tab:selected {
    background-color: #ffffff;
    color: #1a2030;
}
QTabBar::tab:hover {
    color: #0088aa;
}
QFrame {
    background-color: #ffffff;
    border: 1px solid #c8d4e0;
    border-radius: 8px;
}
QLabel {
    background: transparent;
    border: none;
    color: #1a2030;
}
QLineEdit, QComboBox, QSpinBox {
    background-color: #ffffff;
    border: 1px solid #c8d4e0;
    border-radius: 6px;
    padding: 7px 10px;
    color: #1a2030;
    font-size: 13px;
}
QLabel#khmerLabel {
    font-family: __KHMER_QSS_FONT_STACK__;
    font-size: 15px;
    font-weight: 700;
}
QLineEdit#khmerInput {
    font-family: __KHMER_QSS_FONT_STACK__;
    font-size: 16px;
    padding: 8px 10px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #0088aa;
}
QLineEdit::placeholder {
    color: #8aa0b8;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    border: 1px solid #c8d4e0;
    selection-background-color: #ddeef5;
    color: #1a2030;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #c8d4e0;
    border-radius: 7px;
    padding: 8px 18px;
    color: #1a2030;
    font-weight: 600;
    font-size: 12px;
}
QPushButton:hover {
    border-color: #0088aa;
    color: #0088aa;
    background-color: rgba(0,136,170,0.06);
}
QPushButton:pressed {
    background-color: rgba(0,136,170,0.12);
}
QPushButton:disabled {
    color: #b0bcc8;
    border-color: #dde4ec;
    background-color: #f5f8fa;
}
QPushButton#btnCapture {
    background-color: rgba(0,136,170,0.08);
    border-color: #0088aa;
    color: #0088aa;
    font-size: 13px;
    padding: 10px;
}
QPushButton#btnCapture:hover {
    background-color: #0088aa;
    color: #ffffff;
}
QPushButton#btnSubmit {
    background-color: #0088aa;
    border: none;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    padding: 12px;
}
QPushButton#btnSubmit:hover {
    background-color: #006688;
}
QPushButton#btnSubmit:disabled {
    background-color: #dde4ec;
    color: #b0bcc8;
}
QPushButton#btnSkip {
    background: transparent;
    border-color: #c8d4e0;
    color: #8aa0b8;
}
QPushButton#btnSkip:hover {
    border-color: #e07020;
    color: #e07020;
}
QProgressBar {
    background-color: #dde4ec;
    border: none;
    border-radius: 3px;
    height: 6px;
}
QProgressBar::chunk {
    background-color: #0088aa;
    border-radius: 3px;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollBar:vertical {
    background: #e8eef4;
    width: 6px;
    border-radius: 3px;
}
QScrollBar::handle:vertical {
    background: #b0bcc8;
    border-radius: 3px;
}
QScrollBar::handle:vertical:hover {
    background: #0088aa;
}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical { height: 0; }
QTableWidget {
    background-color: #ffffff;
    border: 1px solid #c8d4e0;
    border-radius: 8px;
    gridline-color: #e8eef4;
}
QTableWidget::item {
    padding: 6px;
    border: none;
}
QTableWidget::item:selected {
    background-color: #ddeef5;
    color: #1a2030;
}
QHeaderView::section {
    background-color: #f0f4f8;
    color: #8aa0b8;
    border: none;
    border-bottom: 1px solid #c8d4e0;
    padding: 6px 10px;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
}
QStatusBar {
    background-color: #ffffff;
    border-top: 1px solid #c8d4e0;
    color: #8aa0b8;
    font-size: 11px;
}
QToolTip {
    background-color: #ffffff;
    border: 1px solid #c8d4e0;
    color: #1a2030;
    padding: 4px 8px;
    border-radius: 4px;
}
""".replace("__KHMER_QSS_FONT_STACK__", KHMER_QSS_FONT_STACK)


def apply_dark(app):
    app.setStyleSheet(DARK)


def apply_light(app):
    app.setStyleSheet(LIGHT)
