"""
Edge_desk/edge_app.py
Entry point — launch the Edge Attendance Monitor desktop application.

Usage:
    cd Edge_desk
    python edge_app.py
"""

import os
import sys

os.environ["OPENCV_LOG_LEVEL"]      = "SILENT"
os.environ["OPENCV_FFMPEG_LOGLEVEL"] = "-8"

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    app.setApplicationName("Edge Attendance Monitor")

    win = MainWindow()
    win.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
