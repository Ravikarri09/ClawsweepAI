from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QVBoxLayout
)

from PyQt6.QtCore import Qt


class StatCard(QFrame):

    def __init__(self, title, value):

        super().__init__()

        self.setFixedHeight(100)

        self.setStyleSheet("""
            QFrame{
                background:#2d2d2d;
                border-radius:15px;
                border:1px solid #444;
            }

            QLabel{
                color:white;
                border:none;
            }
        """)

        layout = QVBoxLayout()

        layout.setContentsMargins(15,15,15,15)

        title_label = QLabel(title)

        title_label.setStyleSheet("""
            font-size:15px;
            color:#aaaaaa;
        """)

        value_label = QLabel(value)

        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        value_label.setStyleSheet("""
            font-size:28px;
            font-weight:bold;
        """)

        layout.addWidget(title_label)

        layout.addStretch()

        layout.addWidget(value_label)

        self.setLayout(layout)