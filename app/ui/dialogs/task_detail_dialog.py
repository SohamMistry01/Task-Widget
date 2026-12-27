"""Dialog for viewing and editing a single day milestone details."""

from datetime import date
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QFrame,
)

from app.database.models import DailyTask
from app.ui.styles import DIALOG_STYLE


class TaskDetailDialog(QDialog):
    """Detailed inspection and status update for a specific day task."""

    task_updated = pyqtSignal(int)  # task_id

    def __init__(self, task: DailyTask, parent=None):
        super().__init__(parent)
        self.task = task
        self.setWindowTitle(f"Day {task.day_number} Milestone")
        self.setMinimumWidth(380)
        self.setStyleSheet(DIALOG_STYLE)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Header info
        header = QHBoxLayout()
        lbl_day = QLabel(f"Day {self.task.day_number}")
        lbl_day.setStyleSheet("font-size: 16px; font-weight: bold; color: #0078D4;")

        lbl_date = QLabel(f"Target: {self.task.target_date}")
        lbl_date.setStyleSheet("color: #A0A0A5; font-size: 12px;")

        header.addWidget(lbl_day)
        header.addStretch()
        header.addWidget(lbl_date)
        layout.addLayout(header)

        # Status badge frame
        status_frame = QFrame()
        status_frame.setStyleSheet(
            "background-color: rgba(40, 40, 45, 180); "
            "border: 1px solid rgba(255, 255, 255, 0.1); "
            "border-radius: 8px; padding: 6px;"
        )
        s_layout = QHBoxLayout(status_frame)
        s_layout.setContentsMargins(8, 4, 8, 4)

        lbl_status_desc = QLabel(f"Current Status: <b>{self.task.status.upper()}</b>")
        if self.task.completed_date:
            lbl_status_desc.setText(f"Status: <b>{self.task.status.upper()}</b> on {self.task.completed_date}")
        s_layout.addWidget(lbl_status_desc)
        layout.addWidget(status_frame)

        # Goal text field
        lbl_goal = QLabel("Milestone Goal:")
        self.txt_goal = QLineEdit(self.task.goal_text)
        layout.addWidget(lbl_goal)
        layout.addWidget(self.txt_goal)

        # Notes
        lbl_notes = QLabel("Personal Notes / Progress Logs:")
        self.txt_notes = QTextEdit(self.task.notes)
        self.txt_notes.setPlaceholderText("Write any thoughts, lessons, or notes here...")
        self.txt_notes.setMaximumHeight(90)
        layout.addWidget(lbl_notes)
        layout.addWidget(self.txt_notes)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_toggle_complete = QPushButton()
        self._update_toggle_btn_text()
        self.btn_toggle_complete.clicked.connect(self._toggle_completion)

        self.btn_save = QPushButton("Save Changes")
        self.btn_save.setObjectName("primaryAction")
        self.btn_save.clicked.connect(self._save_changes)

        btn_layout.addWidget(self.btn_toggle_complete)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_save)

        layout.addLayout(btn_layout)

    def _update_toggle_btn_text(self):
        if self.task.is_completed:
            self.btn_toggle_complete.setText("↺ Undo Completion")
            self.btn_toggle_complete.setStyleSheet("background-color: #EF4444; color: white;")
        else:
            is_future = self.task.target_date_obj > date.today()
            if is_future:
                self.btn_toggle_complete.setText("⚡ Complete Early (Advance)")
                self.btn_toggle_complete.setStyleSheet("background-color: #8B5CF6; color: white;")
            else:
                self.btn_toggle_complete.setText("✓ Mark as Completed")
                self.btn_toggle_complete.setStyleSheet("background-color: #10B981; color: white;")

    def _toggle_completion(self):
        # We indicate to caller that status toggle was requested
        self.done(10)  # Custom exit code 10 = toggle completion

    def _save_changes(self):
        self.accept()

    def get_edited_data(self):
        return {
            "goal_text": self.txt_goal.text().strip() or self.task.goal_text,
            "notes": self.txt_notes.toPlainText().strip(),
        }

