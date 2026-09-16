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

from PyQt6.QtCore import Qt, QTimer

from gui.controller import GUIController
from gui.widgets.image_viewer import ImageViewer


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        # =====================================================
        # WINDOW
        # =====================================================

        self.setWindowTitle("ClawSweep")

        self.resize(1300, 800)

        # =====================================================
        # CONTROLLER
        # =====================================================

        self.controller = GUIController()

        # =====================================================
        # UI
        # =====================================================

        self.setup_ui()

        self.load_current_screenshot()

        self.update_statistics()

        # =====================================================
        # AUTOMATIC API REFRESH
        # =====================================================

        self.refresh_timer = QTimer(self)

        self.refresh_timer.timeout.connect(
            self.auto_refresh
        )

        # Check API/database every 5 seconds.
        #
        # This does NOT perform OCR or image processing.
        # It only checks the pending-review list and statistics.

        self.refresh_timer.start(5000)

        self.update_api_status()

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
            "● Checking API..."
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

        self.pending_card, self.pending_value = self.create_stat_card(
            "To Review",
            "0"
        )

        self.kept_card, self.kept_value = self.create_stat_card(
            "Kept",
            "0"
        )

        self.deleted_card, self.deleted_value = self.create_stat_card(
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

        # -----------------------------------------------------
        # CATEGORY
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # DATE
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # STATUS
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # OCR
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # ADD WIDGETS
        # -----------------------------------------------------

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
                border: none;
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
                border: none;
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

        return frame, value_label

    # =========================================================
    # API STATUS
    # =========================================================

    def update_api_status(self):

        if self.controller.is_api_connected():

            self.monitoring_label.setText(
                "● API Connected"
            )

            self.monitoring_label.setStyleSheet("""
                QLabel {
                    font-size: 14px;
                    font-weight: bold;
                    padding: 8px 14px;
                    color: #228B22;
                }
            """)

        else:

            self.monitoring_label.setText(
                "● API Offline"
            )

            self.monitoring_label.setStyleSheet("""
                QLabel {
                    font-size: 14px;
                    font-weight: bold;
                    padding: 8px 14px;
                    color: #cc3333;
                }
            """)

    # =========================================================
    # AUTOMATIC REFRESH
    # =========================================================

    def auto_refresh(self):

        # Remember the screenshot currently displayed.
        current = self.controller.get_current_screenshot()

        current_filepath = None

        if current is not None:

            current_filepath = current["filepath"]

        # -----------------------------------------------------
        # Ask FastAPI for latest pending reviews.
        # -----------------------------------------------------

        success = self.controller.refresh_pending(
            preserve_current=True
        )

        # -----------------------------------------------------
        # API connection failed.
        # -----------------------------------------------------

        if not success:

            self.update_api_status()

            self.statusBar().showMessage(
                "❌ Cannot connect to ClawSweep API"
            )

            return

        # -----------------------------------------------------
        # API connected.
        # -----------------------------------------------------

        self.update_api_status()

        # -----------------------------------------------------
        # Update statistics.
        # -----------------------------------------------------

        self.update_statistics()

        # -----------------------------------------------------
        # Determine whether the currently displayed
        # screenshot changed.
        # -----------------------------------------------------

        new_current = self.controller.get_current_screenshot()

        new_filepath = None

        if new_current is not None:

            new_filepath = new_current["filepath"]

        # -----------------------------------------------------
        # Only reload the image if necessary.
        #
        # This prevents the GUI from reloading the same
        # screenshot every 5 seconds.
        # -----------------------------------------------------

        if current_filepath != new_filepath:

            self.load_current_screenshot()

        elif new_current is None:

            self.load_current_screenshot()

        # -----------------------------------------------------
        # Update queue title even if the current screenshot
        # hasn't changed.
        # -----------------------------------------------------

        if self.controller.pending:

            current_number = (
                self.controller.current_index + 1
            )

            total = len(
                self.controller.pending
            )

            self.review_title.setText(
                f"Screenshots ready for review "
                f"({current_number} / {total})"
            )

        else:

            self.show_empty_state()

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

        # -----------------------------------------------------
        # Check that the file still exists.
        # -----------------------------------------------------

        if not filepath:

            self.show_empty_state()

            return

        if not __import__("os").path.exists(filepath):

            self.statusBar().showMessage(
                "⚠ Screenshot file no longer exists"
            )

            self.controller.remove_current_from_queue()

            self.load_current_screenshot()

            return

        # -----------------------------------------------------
        # IMAGE
        # -----------------------------------------------------

        self.image_viewer.load_image(
            filepath
        )

        # -----------------------------------------------------
        # CATEGORY
        # -----------------------------------------------------

        category = (
            screenshot["category"]
            or "Uncategorized"
        )

        self.category_label.setText(
            category
        )

        # -----------------------------------------------------
        # DATE
        # -----------------------------------------------------

        self.date_label.setText(
            screenshot["created_at"]
        )

        # -----------------------------------------------------
        # STATUS
        # -----------------------------------------------------

        self.status_label.setText(
            screenshot["status"]
        )

        # -----------------------------------------------------
        # OCR
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # PROGRESS
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # NAVIGATION
        # -----------------------------------------------------

        self.previous_button.setEnabled(
            current > 1
        )

        self.next_button.setEnabled(
            current < total
        )

        # -----------------------------------------------------
        # REVIEW BUTTONS
        # -----------------------------------------------------

        self.keep_button.setEnabled(
            True
        )

        self.delete_button.setEnabled(
            True
        )

        self.remind_button.setEnabled(
            True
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

        else:

            self.statusBar().showMessage(
                "❌ Could not keep screenshot"
            )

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

        else:

            self.statusBar().showMessage(
                "❌ Could not postpone screenshot"
            )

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

        # Force labels to repaint immediately.

        self.total_value.repaint()

        self.pending_value.repaint()

        self.kept_value.repaint()

        self.deleted_value.repaint()

    # =========================================================
    # CLOSE
    # =========================================================

    def closeEvent(self, event):

        if hasattr(
            self,
            "refresh_timer"
        ):

            self.refresh_timer.stop()

        self.controller.close()

        event.accept()