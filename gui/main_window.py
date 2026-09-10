# gui/main_window.py

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
)

from PyQt6.QtCore import Qt

from gui.controller import GUIController
from gui.widgets.image_viewer import ImageViewer


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("ClawSweep")

        self.resize(1300, 800)

        self.controller = GUIController()

        self.setup_ui()

        self.load_current_screenshot()

        self.update_statistics()

    # =========================================================
    # SETUP UI
    # =========================================================

    def setup_ui(self):

        central = QWidget()

        self.setCentralWidget(central)

        main_layout = QVBoxLayout()

        main_layout.setContentsMargins(
            30,
            25,
            30,
            25
        )

        main_layout.setSpacing(20)

        central.setLayout(main_layout)

        # =====================================================
        # HEADER
        # =====================================================

        header_layout = QHBoxLayout()

        title_layout = QVBoxLayout()

        title = QLabel("🧹 ClawSweep")

        title.setStyleSheet("""
            QLabel {
                font-size: 32px;
                font-weight: bold;
            }
        """)

        subtitle = QLabel(
            "Smart Screenshot Cleanup"
        )

        subtitle.setStyleSheet("""
            QLabel {
                font-size: 15px;
                color: #777;
            }
        """)

        title_layout.addWidget(title)

        title_layout.addWidget(subtitle)

        header_layout.addLayout(
            title_layout
        )

        header_layout.addStretch()

        self.monitoring_label = QLabel(
            "● Ready"
        )

        self.monitoring_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                font-weight: bold;
                padding: 8px 14px;
            }
        """)

        header_layout.addWidget(
            self.monitoring_label
        )

        main_layout.addLayout(
            header_layout
        )

        # =====================================================
        # STATISTICS
        # =====================================================

        stats_layout = QHBoxLayout()

        self.total_card, self.total_value = self.create_stat_card(
            "Total Screenshots",
            "0"
        )

        self.pending_card,self.pending_value = self.create_stat_card(
            "To Review",
            "0"
        )

        self.kept_card,self.kept_value = self.create_stat_card(
            "Kept",
            "0"
        )

        self.deleted_card,self.deleted_value = self.create_stat_card(
            "Deleted",
            "0"
        )

        stats_layout.addWidget(
            self.total_card
        )

        stats_layout.addWidget(
            self.pending_card
        )

        stats_layout.addWidget(
            self.kept_card
        )

        stats_layout.addWidget(
            self.deleted_card
        )

        main_layout.addLayout(
            stats_layout
        )

        # =====================================================
        # REVIEW TITLE
        # =====================================================

        self.review_title = QLabel(
            "Screenshots ready for review"
        )

        self.review_title.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: bold;
            }
        """)

        main_layout.addWidget(
            self.review_title
        )

        # =====================================================
        # REVIEW AREA
        # =====================================================

        review_layout = QHBoxLayout()

        review_layout.setSpacing(20)

        # -----------------------------------------------------
        # IMAGE
        # -----------------------------------------------------

        image_frame = QFrame()

        image_frame.setStyleSheet("""
            QFrame {
                border: 1px solid #dddddd;
                border-radius: 15px;
                background: #f5f5f5;
            }
        """)

        image_layout = QVBoxLayout()

        self.image_viewer = ImageViewer()

        image_layout.addWidget(
            self.image_viewer
        )

        image_frame.setLayout(
            image_layout
        )

        review_layout.addWidget(
            image_frame,
            3
        )

        # -----------------------------------------------------
        # INFORMATION
        # -----------------------------------------------------

        info_frame = QFrame()

        info_frame.setStyleSheet("""
            QFrame {
                border: 1px solid #dddddd;
                border-radius: 15px;
                background: white;
            }
        """)

        info_layout = QVBoxLayout()

        info_layout.setContentsMargins(
            20,
            20,
            20,
            20
        )

        # Category

        category_title = QLabel(
            "CATEGORY"
        )

        category_title.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #888;
                font-weight: bold;
            }
        """)

        self.category_label = QLabel(
            "—"
        )

        self.category_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: bold;
            }
        """)

        # Date

        date_title = QLabel(
            "CREATED"
        )

        date_title.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #888;
                font-weight: bold;
            }
        """)

        self.date_label = QLabel(
            "—"
        )

        # Status

        status_title = QLabel(
            "STATUS"
        )

        status_title.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #888;
                font-weight: bold;
            }
        """)

        self.status_label = QLabel(
            "—"
        )

        # OCR

        ocr_title = QLabel(
            "OCR PREVIEW"
        )

        ocr_title.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #888;
                font-weight: bold;
            }
        """)

        self.ocr_label = QLabel(
            "No OCR text available."
        )

        self.ocr_label.setWordWrap(True)

        self.ocr_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
            }
        """)

        # Add widgets

        info_layout.addWidget(
            category_title
        )

        info_layout.addWidget(
            self.category_label
        )

        info_layout.addSpacing(15)

        info_layout.addWidget(
            date_title
        )

        info_layout.addWidget(
            self.date_label
        )

        info_layout.addSpacing(15)

        info_layout.addWidget(
            status_title
        )

        info_layout.addWidget(
            self.status_label
        )

        info_layout.addSpacing(20)

        info_layout.addWidget(
            ocr_title
        )

        info_layout.addWidget(
            self.ocr_label
        )

        info_layout.addStretch()

        info_frame.setLayout(
            info_layout
        )

        review_layout.addWidget(
            info_frame,
            1
        )

        main_layout.addLayout(
            review_layout,
            1
        )

        # =====================================================
        # BUTTONS
        # =====================================================

        button_layout = QHBoxLayout()

        button_layout.setSpacing(12)

        self.previous_button = QPushButton(
            "← Previous"
        )

        self.remind_button = QPushButton(
            "⏰ Remind"
        )

        self.delete_button = QPushButton(
            "🗑 Delete"
        )

        self.keep_button = QPushButton(
            "✓ Keep"
        )

        self.next_button = QPushButton(
            "Next →"
        )

        buttons = [
            self.previous_button,
            self.remind_button,
            self.delete_button,
            self.keep_button,
            self.next_button
        ]

        for button in buttons:

            button.setMinimumHeight(
                48
            )

            button.setStyleSheet("""
                QPushButton {
                    border: 1px solid #dddddd;
                    border-radius: 10px;
                    padding: 10px 20px;
                    font-size: 14px;
                    font-weight: bold;
                    background: white;
                }

                QPushButton:hover {
                    background: #f0f0f0;
                }

                QPushButton:pressed {
                    background: #e5e5e5;
                }
            """)

            button_layout.addWidget(
                button
            )

        main_layout.addLayout(
            button_layout
        )

        # =====================================================
        # SIGNALS
        # =====================================================

        self.next_button.clicked.connect(
            self.next_screenshot
        )

        self.previous_button.clicked.connect(
            self.previous_screenshot
        )

        self.keep_button.clicked.connect(
            self.keep_screenshot
        )

        self.delete_button.clicked.connect(
            self.delete_screenshot
        )

        self.remind_button.clicked.connect(
            self.remind_screenshot
        )

        # =====================================================
        # STATUS BAR
        # =====================================================

        self.statusBar().showMessage(
            "Ready"
        )

    # =========================================================
    # STAT CARD
    # =========================================================

    def create_stat_card(
        self,
        title,
        value
    ):

        frame = QFrame()

        frame.setMinimumHeight(
            100
        )

        frame.setStyleSheet("""
            QFrame {
                border: 1px solid #dddddd;
                border-radius: 12px;
                background: white;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(
            15,
            15,
            15,
            15
        )

        title_label = QLabel(
            title
        )

        title_label.setStyleSheet("""
            QLabel {
                color: #777777;
                font-size: 13px;
                border:none;
                background: transparent;
            }
        """)

        value_label = QLabel(
            value
        )
        value_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft |
            Qt.AlignmentFlag.AlignCenter
        )

        value_label.setStyleSheet("""
            QLabel {
                color: #222222;
                font-size: 28px;
                font-weight: bold;
                border:none;
                background: transparent;
            }
        """)

        layout.addWidget(
            title_label
        )

        layout.addWidget(
            value_label
        )

        frame.setLayout(
            layout
        )

        return frame,value_label

    # =========================================================
    # LOAD CURRENT SCREENSHOT
    # =========================================================

    def load_current_screenshot(self):

        screenshot = (
            self.controller
            .get_current_screenshot()
        )

        if screenshot is None:

            self.show_empty_state()

            return

        filepath = screenshot["filepath"]

        self.image_viewer.load_image(
            filepath
        )

        # Category

        category = (
            screenshot["category"]
            or "Uncategorized"
        )

        self.category_label.setText(
            category
        )

        # Date

        self.date_label.setText(
            screenshot["created_at"]
        )

        # Status

        self.status_label.setText(
            screenshot["status"]
        )

        # OCR

        ocr_text = (
            screenshot["ocr_text"]
            or "No text detected."
        )

        if len(ocr_text) > 600:

            ocr_text = (
                ocr_text[:600]
                + "..."
            )

        self.ocr_label.setText(
            ocr_text
        )

        # Progress

        current = (
            self.controller.current_index + 1
        )

        total = len(
            self.controller.pending
        )

        self.review_title.setText(
            f"Screenshots ready for review "
            f"({current} / {total})"
        )

        self.statusBar().showMessage(
            "Screenshot loaded"
        )

        self.previous_button.setEnabled(
            current > 1
        )

    # =========================================================
    # EMPTY STATE
    # =========================================================

    def show_empty_state(self):

        self.category_label.setText(
            "—"
        )

        self.date_label.setText(
            "—"
        )

        self.status_label.setText(
            "Nothing to review"
        )

        self.ocr_label.setText(
            "🎉 You have no screenshots "
            "waiting for review."
        )

        self.review_title.setText(
            "You're all caught up!"
        )

        self.previous_button.setEnabled(
            False
        )

        self.next_button.setEnabled(
            False
        )

        self.keep_button.setEnabled(
            False
        )

        self.delete_button.setEnabled(
            False
        )

        self.remind_button.setEnabled(
            False
        )

        self.statusBar().showMessage(
            "No screenshots pending review"
        )

    # =========================================================
    # NEXT
    # =========================================================

    def next_screenshot(self):

        screenshot = (
            self.controller
            .next_screenshot()
        )

        if screenshot is None:

            self.load_current_screenshot()

            return

        self.load_current_screenshot()

    # =========================================================
    # PREVIOUS
    # =========================================================

    def previous_screenshot(self):

        screenshot = (
            self.controller
            .previous_screenshot()
        )

        if screenshot is None:

            return

        self.load_current_screenshot()

    # =========================================================
    # KEEP
    # =========================================================

    def keep_screenshot(self):

        success = (
            self.controller
            .keep_current()
        )

        if success:

            self.statusBar().showMessage(
                "✓ Screenshot kept"
            )

            self.update_statistics()

            self.load_current_screenshot()

    # =========================================================
    # DELETE
    # =========================================================

    def delete_screenshot(self):

        success = (
            self.controller
            .delete_current()
        )

        if success:

            self.statusBar().showMessage(
                "🗑 Screenshot deleted"
            )

            self.update_statistics()

            self.load_current_screenshot()

        else:

            self.statusBar().showMessage(
                "❌ Could not delete screenshot"
            )

    # =========================================================
    # REMIND
    # =========================================================

    def remind_screenshot(self):

        success = (
            self.controller
            .remind_current()
        )

        if success:

            self.statusBar().showMessage(
                "⏰ Screenshot moved to later"
            )

            self.update_statistics()

            self.load_current_screenshot()

    # =========================================================
    # UPDATE STATISTICS
    # =========================================================

    def update_statistics(self):

        stats = self.controller.get_statistics()

        self.total_value.setText(
        str(stats["total"])
        )

        self.pending_value.setText(
        str(stats["pending"])
        )

        self.kept_value.setText(
        str(stats["kept"])
        )

        self.deleted_value.setText(
        str(stats["deleted"])
        )

        # Force the labels to repaint immediately
        self.total_value.repaint()
        self.pending_value.repaint()
        self.kept_value.repaint()
        self.deleted_value.repaint()

    # =========================================================
    # CLOSE
    # =========================================================

    def closeEvent(self, event):

        self.controller.close()

        event.accept()