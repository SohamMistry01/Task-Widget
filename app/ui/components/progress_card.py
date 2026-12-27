"""Progress card component displaying completion metrics and status."""

from typing import Dict, Any, Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
)


class ProgressCard(QFrame):
    """Visual card displaying goal title, progress bar, and metrics."""

    shift_requested = pyqtSignal()
    realign_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("progressCard")
        self.setProperty("class", "contentCard")
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        # Header: Title & Total Days
        header_layout = QHBoxLayout()
        self.lbl_title = QLabel("No Active Goal")
        self.lbl_title.setStyleSheet("font-size: 14px; font-weight: 700; color: #FFFFFF;")
        self.lbl_title.setWordWrap(True)

        self.lbl_dates = QLabel("")
        self.lbl_dates.setStyleSheet("font-size: 11px; color: #A0A0A5;")
        self.lbl_dates.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        header_layout.addWidget(self.lbl_title, stretch=1)
        header_layout.addWidget(self.lbl_dates)
        layout.addLayout(header_layout)

        # Progress Bar & Percentage
        bar_layout = QHBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)

        self.lbl_percentage = QLabel("0%")
        self.lbl_percentage.setStyleSheet("font-size: 12px; font-weight: 700; color: #0078D4; min-width: 36px;")
        self.lbl_percentage.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        bar_layout.addWidget(self.progress_bar, stretch=1)
        bar_layout.addWidget(self.lbl_percentage)
        layout.addLayout(bar_layout)

        # Stats Badges Layout
        self.stats_layout = QHBoxLayout()
        self.stats_layout.setSpacing(6)

        self.badge_done = QLabel("Done: 0")
        self.badge_done.setProperty("class", "badgeCompleted")

        self.badge_advanced = QLabel("Banked: 0")
        self.badge_advanced.setProperty("class", "badgeAdvanced")
        self.badge_advanced.setVisible(False)

        self.badge_delayed = QLabel("Delayed: 0")
        self.badge_delayed.setProperty("class", "badgeDelayed")
        self.badge_delayed.setVisible(False)

        self.badge_pending = QLabel("Left: 0")
        self.badge_pending.setProperty("class", "badgePending")

        self.stats_layout.addWidget(self.badge_done)
        self.stats_layout.addWidget(self.badge_advanced)
        self.stats_layout.addWidget(self.badge_delayed)
        self.stats_layout.addWidget(self.badge_pending)
        self.stats_layout.addStretch()

        layout.addLayout(self.stats_layout)

        # Delay warning & Graceful Resolution buttons
        self.warning_frame = QFrame()
        self.warning_frame.setStyleSheet(
            "background-color: rgba(245, 158, 11, 0.12); "
            "border: 1px solid rgba(245, 158, 11, 0.3); "
            "border-radius: 8px; padding: 4px;"
        )
        self.warning_frame.setVisible(False)
        warn_layout = QHBoxLayout(self.warning_frame)
        warn_layout.setContentsMargins(6, 4, 6, 4)
        warn_layout.setSpacing(6)

        self.lbl_warn = QLabel("⚠️ Behind schedule?")
        self.lbl_warn.setStyleSheet("font-size: 11px; color: #FCD34D;")

        self.btn_shift = QPushButton("Shift +1 Day")
        self.btn_shift.setProperty("class", "actionBtn")
        self.btn_shift.clicked.connect(self.shift_requested.emit)

        self.btn_realign = QPushButton("Catch-Up Today")
        self.btn_realign.setProperty("class", "actionBtn")
        self.btn_realign.clicked.connect(self.realign_requested.emit)

        warn_layout.addWidget(self.lbl_warn)
        warn_layout.addStretch()
        warn_layout.addWidget(self.btn_shift)
        warn_layout.addWidget(self.btn_realign)

        layout.addWidget(self.warning_frame)

    def update_data(self, title: str, start_date: str, end_date: str, metrics: Dict[str, Any]):
        """Updates UI with active project metrics."""
        self.lbl_title.setText(title or "No Active Goal")
        if start_date and end_date:
            self.lbl_dates.setText(f"{start_date} → {end_date}")
        else:
            self.lbl_dates.setText("")

        percent = int(metrics.get("percent", 0))
        self.progress_bar.setValue(percent)
        self.lbl_percentage.setText(f"{percent}%")

        completed = metrics.get("completed", 0)
        advanced = metrics.get("advanced", 0)
        delayed = metrics.get("delayed", 0)
        pending = metrics.get("pending", 0)

        self.badge_done.setText(f"Done: {completed}")
        self.badge_pending.setText(f"Left: {pending}")

        if advanced > 0:
            self.badge_advanced.setText(f"⭐ Banked: {advanced}")
            self.badge_advanced.setVisible(True)
        else:
            self.badge_advanced.setVisible(False)

        if delayed > 0:
            self.badge_delayed.setText(f"⚠️ Delayed: {delayed}")
            self.badge_delayed.setVisible(True)
            self.warning_frame.setVisible(True)
        else:
            self.badge_delayed.setVisible(False)
            self.warning_frame.setVisible(False)

