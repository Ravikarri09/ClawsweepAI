# from matplotlib import text
# from matplotlib.pyplot import title

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFrame
)

from PyQt6.QtCore import Qt
from gui.widgets.image_viewer import ImageViewer
from gui.controller import GUIController

from gui.widgets.stat_card import StatCard


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("🧹 ClawSweep")

        self.resize(1400, 850)

        # ------------------------
        # Central Widget
        # ------------------------

        central = QWidget()

        self.setCentralWidget(central)

        main_layout = QVBoxLayout()

        main_layout.setContentsMargins(20,20,20,20)

        main_layout.setSpacing(20)
        self.controller = GUIController()
        self.statusBar().showMessage("Ready")

        # ==========================================================
        # Header
        # ==========================================================

        header = QLabel("🧹 ClawSweep")

        header.setAlignment(Qt.AlignmentFlag.AlignCenter)

        header.setStyleSheet("""
            font-size:34px;
            font-weight:bold;
        """)

        subtitle = QLabel("AI Powered Screenshot Organizer")

        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle.setStyleSheet("""
            font-size:16px;
            color:gray;
        """)

        main_layout.addWidget(header)

        main_layout.addWidget(subtitle)

        # ==========================================================
        # Dashboard
        # ==========================================================

        dashboard = QHBoxLayout()

        dashboard.setSpacing(20)

        dashboard.addWidget(
            StatCard("Total Screenshots","520")
        )

        dashboard.addWidget(
            StatCard("Pending","18")
        )

        dashboard.addWidget(
            StatCard("Deleted","124")
        )

        dashboard.addWidget(
            StatCard("Saved","2.3 GB")
        )

        main_layout.addLayout(dashboard)

        # ==========================================================
        # Review Area
        # ==========================================================

        review_layout = QHBoxLayout()

        review_layout.setSpacing(20)

        # --------------------------
        # Image Preview
        # --------------------------

        image_frame = QFrame()

        image_frame.setMinimumWidth(700)

        image_frame.setStyleSheet("""
            QFrame{

                background:#202020;

                border:1px solid #444;

                border-radius:15px;

            }
        """)

        image_layout = QVBoxLayout()

        self.image_viewer = ImageViewer()

        image_layout.addWidget(self.image_viewer)

        image_frame.setLayout(image_layout)

        # --------------------------
        # Information Panel
        # --------------------------

        info_frame = QFrame()

        info_frame.setFixedWidth(350)

        info_frame.setStyleSheet("""
            QFrame{

                background:#2b2b2b;

                border:1px solid #444;

                border-radius:15px;

                color:white;

            }
        """)

        info_layout = QVBoxLayout()

        info_layout.setSpacing(15)

        self.category_label = QLabel("Category :")

        self.date_label = QLabel("Created :")

        self.status_label = QLabel("Status :")

        title = QLabel("OCR Preview")

        self.ocr_label = QLabel()

        self.ocr_label.setWordWrap(True)

        info_layout.addWidget(self.category_label)

        info_layout.addWidget(self.date_label)

        info_layout.addWidget(self.status_label)

        info_layout.addWidget(title)

        info_layout.addWidget(self.ocr_label)

        info_layout.addStretch()

        info_frame.setLayout(info_layout)

        # ==========================================================
        # Buttons
        # ==========================================================

        button_layout = QHBoxLayout()

        button_layout.setSpacing(20)

        keep = QPushButton("✅ Keep")

        delete = QPushButton("🗑 Delete")

        remind = QPushButton("⏰ Remind")

        next_btn = QPushButton("➡ Next")

        for btn in [keep, delete, remind, next_btn]:

            btn.setMinimumHeight(45)

            button_layout.addWidget(btn)

        main_layout.addLayout(button_layout)

        central.setLayout(main_layout)
        self.load_first_screenshot()
    def load_first_screenshot(self):

        screenshot = self.controller.get_first_pending()

        if screenshot is None:

            self.statusBar().showMessage(
            "No screenshots pending review."
        )

        return

        self.image_viewer.load_image(
        screenshot["filepath"]
    )

        self.category_label.setText(
        f"Category : {screenshot['category']}"
    )

        self.date_label.setText(
        f"Created : {screenshot['created_at']}"
    )

        self.status_label.setText(
        f"Status : {screenshot['status']}"
    )

        text = screenshot["ocr_text"] or "No text detected"

        self.ocr_label.setText(text[:400])