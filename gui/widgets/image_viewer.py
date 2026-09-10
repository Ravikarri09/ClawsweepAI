# gui/widgets/image_viewer.py

import os

from PyQt6.QtWidgets import QLabel
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt


class ImageViewer(QLabel):

    def __init__(self):

        super().__init__()

        self.current_pixmap = None

        self.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.setMinimumSize(400, 300)

        self.setStyleSheet("""
            QLabel {
                background: #f5f5f5;
                border: none;
                border-radius: 15px;
                color: #888;
                font-size: 16px;
            }
        """)

        self.show_message(
            "No screenshot loaded"
        )

    # =========================================================
    # LOAD IMAGE
    # =========================================================

    def load_image(self, filepath):

        if not filepath:

            self.current_pixmap = None

            self.show_message(
                "No screenshot selected"
            )

            return False

        if not os.path.exists(filepath):

            self.current_pixmap = None

            self.show_message(
                "⚠️ Screenshot not available\n\n"
                "The file may still be syncing with OneDrive."
            )

            return False

        pixmap = QPixmap(filepath)

        if pixmap.isNull():

            self.current_pixmap = None

            self.show_message(
                "⚠️ Unable to load screenshot"
            )

            return False

        self.current_pixmap = pixmap

        self.display_image()

        return True

    # =========================================================
    # DISPLAY IMAGE
    # =========================================================

    def display_image(self):

        if self.current_pixmap is None:

            return

        scaled_pixmap = self.current_pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.setPixmap(
            scaled_pixmap
        )

    # =========================================================
    # HANDLE WINDOW RESIZE
    # =========================================================

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if self.current_pixmap is not None:

            self.display_image()

    # =========================================================
    # SHOW MESSAGE
    # =========================================================

    def show_message(self, message):

        self.clear()

        self.setText(message)

        self.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

    # =========================================================
    # CLEAR IMAGE
    # =========================================================

    def clear_image(self):

        self.current_pixmap = None

        self.show_message(
            "No screenshot loaded"
        )