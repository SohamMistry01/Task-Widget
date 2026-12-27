"""Task item component representing a single day milestone in the timeline."""

from datetime import date
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
)

from app.config import (
    STATUS_PENDING,
    STATUS_COMPLETED,
    STATUS_ADVANCED,
    STATUS_DELAYED,
)
from app.database.models import DailyTask


class TaskItemWidget(QFrame):
    """List item for a single day task with status badges and quick-action buttons."""

    status_toggled = pyqtSignal(int, bool)  # task_id, is_completed
    item_clicked = pyqtSignal(int)          # task_id

    def __init__(self, task: DailyTask, parent=None):
        super().__init__(parent)
        self.task = task
        self.setObjectName("taskItem")
        self.setProperty("class", "contentCard")
        self._init_ui()

    def _init_ui(self):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Click card to view details, update goal, or add notes")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        # Left: Day indicator
        day_box = QVBoxLayout()
        day_box.setSpacing(2)
        day_box.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_day = QLabel(f"Day {self.task.day_number}")
        self.lbl_day.setStyleSheet("font-size: 11px; font-weight: 700; color: #FFFFFF;")

        self.lbl_date = QLabel(self._format_date(self.task.target_date))
        self.lbl_date.setStyleSheet("font-size: 10px; color: #A0A0A5;")

        day_box.addWidget(self.lbl_day)
        day_box.addWidget(self.lbl_date)
        layout.addLayout(day_box)

        # Center: Goal description & status tag
        center_box = QVBoxLayout()
        center_box.setSpacing(3)

        self.lbl_goal = QLabel(self.task.goal_text)
        self.lbl_goal.setWordWrap(True)

        status_box = QHBoxLayout()
        status_box.setSpacing(6)

        self.lbl_badge = QLabel()
        self._apply_status_badge()
        status_box.addWidget(self.lbl_badge)

        if self.task.is_due_today and not self.task.is_completed:
            lbl_today_tag = QLabel("TODAY")
            lbl_today_tag.setStyleSheet(
                "background-color: #0078D4; color: #FFFFFF; font-size: 9px; "
                "font-weight: 800; border-radius: 4px; padding: 1px 5px;"
            )
            status_box.addWidget(lbl_today_tag)

        status_box.addStretch()

        center_box.addWidget(self.lbl_goal)
        center_box.addLayout(status_box)
        layout.addLayout(center_box, stretch=1)

        # Right: Quick Check Action Button
        self.btn_toggle = QPushButton()
        self.btn_toggle.setFixedSize(30, 30)
        self._update_toggle_button()
        self.btn_toggle.clicked.connect(self._on_toggle_clicked)
        layout.addWidget(self.btn_toggle)

    def _format_date(self, date_str: str) -> str:
        try:
            parts = date_str.split("-")
            return f"{parts[1]}/{parts[2]}"
        except Exception:
            return date_str

    def _apply_status_badge(self):
        if self.task.status == STATUS_COMPLETED:
            self.lbl_badge.setText("✓ Completed")
            self.lbl_badge.setProperty("class", "badgeCompleted")
            self.lbl_goal.setStyleSheet("font-size: 12px; color: #707075; text-decoration: line-through;")
        elif self.task.status == STATUS_ADVANCED:
            self.lbl_badge.setText("⭐ Banked Early")
            self.lbl_badge.setProperty("class", "badgeAdvanced")
            self.lbl_goal.setStyleSheet("font-size: 12px; color: #C4B5FD; text-decoration: line-through;")
        elif self.task.status == STATUS_DELAYED:
            self.lbl_badge.setText("⚠️ Delayed")
            self.lbl_badge.setProperty("class", "badgeDelayed")
            self.lbl_goal.setStyleSheet("font-size: 12px; color: #FCD34D; font-weight: 600;")
        else:
            self.lbl_badge.setText("Pending")
            self.lbl_badge.setProperty("class", "badgePending")
            self.lbl_goal.setStyleSheet("font-size: 12px; color: #FFFFFF;")

    def _update_toggle_button(self):
        if self.task.is_completed:
            self.btn_toggle.setText("✓")
            self.btn_toggle.setToolTip("Mark as Incomplete")
            self.btn_toggle.setStyleSheet(
                "QPushButton { background-color: #10B981; color: #FFFFFF; font-weight: bold; border-radius: 15px; border: none; } "
                "QPushButton:hover { background-color: #059669; }"
            )
        else:
            is_future = self.task.target_date_obj > date.today()
            if is_future:
                self.btn_toggle.setText("⚡")
                self.btn_toggle.setToolTip("Complete Early (Bank in advance)")
                self.btn_toggle.setStyleSheet(
                    "QPushButton { background-color: rgba(139, 92, 246, 0.25); color: #C4B5FD; font-size: 12px; border-radius: 15px; border: 1px solid rgba(139, 92, 246, 0.5); } "
                    "QPushButton:hover { background-color: #8B5CF6; color: #FFFFFF; }"
                )
            else:
                self.btn_toggle.setText("○")
                self.btn_toggle.setToolTip("Mark as Completed")
                self.btn_toggle.setStyleSheet(
                    "QPushButton { background-color: rgba(255, 255, 255, 0.08); color: #FFFFFF; font-size: 14px; border-radius: 15px; border: 1px solid rgba(255, 255, 255, 0.2); } "
                    "QPushButton:hover { background-color: #0078D4; border-color: #0078D4; }"
                )

    def _on_toggle_clicked(self):
        if self.task.id is not None:
            self.status_toggled.emit(self.task.id, not self.task.is_completed)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.task.id is not None:
                self.item_clicked.emit(self.task.id)
        super().mousePressEvent(event)

