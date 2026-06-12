"""
Registration_App/register_app.py
==================================
FaceTrack Student Registration Desktop App
Run: python register_app.py

Requirements:
  pip install PyQt6 opencv-python insightface onnxruntime numpy requests pillow
"""

import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

# Add parent to path so we can import shared config if needed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow
from core.local_db import init_db


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("FaceTrack Registration")
    app.setStyle("Fusion")

    # Default font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Init local SQLite database
    init_db()

    # Create and show main window
    window = MainWindow(app)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
