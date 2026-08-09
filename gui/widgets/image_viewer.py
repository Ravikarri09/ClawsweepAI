from PyQt6.QtWidgets import QLabel
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt


class ImageViewer(QLabel):

    def __init__(self):

        super().__init__()

        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.setText("No Screenshot")

        self.setStyleSheet("""
            QLabel{

                background:#1f1f1f;

                border-radius:15px;

                border:1px solid #444;

                color:gray;

                font-size:18px;

            }
        """)

        self.setMinimumSize(700, 450)

        self.current_pixmap = None

    def load_image(self, image_path):

        pixmap = QPixmap(image_path)

        if pixmap.isNull():

            self.setText("Unable to load image")

            self.current_pixmap = None

            return

        self.current_pixmap = pixmap

        self.update_image()

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if self.current_pixmap:

            self.update_image()

    def update_image(self):

        scaled = self.current_pixmap.scaled(

            self.size(),

            Qt.AspectRatioMode.KeepAspectRatio,

            Qt.TransformationMode.SmoothTransformation

        )

        self.setPixmap(scaled)