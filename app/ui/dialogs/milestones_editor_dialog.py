"""Dialog to batch edit, plan upcoming milestones, or extend project days."""

from typing import List, Tuple
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QWidget,
    QFrame,
    QSpinBox,
    QMessageBox,
)

from app.database.db_manager import DatabaseManager
from app.database.models import Project, DailyTask
from app.ui.styles import DIALOG_STYLE


class MilestonesEditorDialog(QDialog):
    """Allows viewing and updating all daily milestones at once, and adding extra days."""

    milestones_updated = pyqtSignal()

    def __init__(self, project: Project, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.project = project
        self.db = db
        self.setWindowTitle(f"Plan & Edit Milestones — {project.title}")
        self.setMinimumSize(480, 560)
        self.resize(520, 620)
        self.setStyleSheet(DIALOG_STYLE)

        self.input_rows: List[Tuple[int, QLineEdit]] = []
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # Header info
        header = QVBoxLayout()
        header.setSpacing(4)
        lbl_title = QLabel(self.project.title)
        lbl_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #0078D4;")
        lbl_subtitle = QLabel(
            f"Timeline: {self.project.start_date} → {self.project.end_date} ({self.project.total_days} Days)"
        )
        lbl_subtitle.setStyleSheet("color: #A0A0A5; font-size: 11px;")
        lbl_help = QLabel("Tip: You can edit or plan upcoming days anytime below. Click 'Save Plan' when done.")
        lbl_help.setStyleSheet("color: #8B5CF6; font-size: 11px; font-style: italic;")

        header.addWidget(lbl_title)
        header.addWidget(lbl_subtitle)
        header.addWidget(lbl_help)
        main_layout.addLayout(header)

        # Scrollable area of daily milestones
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.rows_container = QWidget()
        self.rows_layout = QVBoxLayout(self.rows_container)
        self.rows_layout.setContentsMargins(4, 4, 10, 4)
        self.rows_layout.setSpacing(8)
        self.scroll_area.setWidget(self.rows_container)

        self._populate_rows()
        main_layout.addWidget(self.scroll_area, stretch=1)

        # Extend project section
        extend_frame = QFrame()
        extend_frame.setStyleSheet(
            "background-color: rgba(35, 35, 42, 180); "
            "border: 1px dashed rgba(255, 255, 255, 0.15); "
            "border-radius: 8px; padding: 6px;"
        )
        ext_layout = QHBoxLayout(extend_frame)
        ext_layout.setContentsMargins(10, 6, 10, 6)
        ext_layout.setSpacing(10)

        lbl_ext = QLabel("Need more time?")
        lbl_ext.setStyleSheet("font-size: 11px; color: #D1D5DB;")

        self.spin_extra_days = QSpinBox()
        self.spin_extra_days.setRange(1, 60)
        self.spin_extra_days.setValue(5)
        self.spin_extra_days.setSuffix(" days")

        btn_extend = QPushButton("＋ Add Days to Plan")
        btn_extend.setStyleSheet("padding: 5px 12px; font-size: 11px;")
        btn_extend.clicked.connect(self._on_extend_project_clicked)

        ext_layout.addWidget(lbl_ext)
        ext_layout.addStretch()
        ext_layout.addWidget(self.spin_extra_days)
        ext_layout.addWidget(btn_extend)

        main_layout.addWidget(extend_frame)

        # Bottom buttons
        nav_layout = QHBoxLayout()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton("Save Plan ✓")
        btn_save.setObjectName("primaryAction")
        btn_save.clicked.connect(self._on_save_clicked)

        nav_layout.addWidget(btn_cancel)
        nav_layout.addStretch()
        nav_layout.addWidget(btn_save)
        main_layout.addLayout(nav_layout)

    def _populate_rows(self):
        # Clear existing
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.input_rows.clear()

        tasks = self.db.get_tasks_for_project(self.project.id) # type: ignore
        for task in tasks:
            row_frame = QFrame()
            row_frame.setStyleSheet(
                "background-color: rgba(30, 30, 35, 180); "
                "border: 1px solid rgba(255, 255, 255, 0.08); "
                "border-radius: 8px; padding: 4px;"
            )
            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(8, 4, 8, 4)
            row_layout.setSpacing(10)

            # Day label & date
            day_lbl = QLabel(f"Day {task.day_number}")
            day_lbl.setStyleSheet("font-weight: bold; min-width: 50px; color: #FFFFFF;")

            date_lbl = QLabel(task.target_date)
            date_lbl.setStyleSheet("color: #A0A0A5; min-width: 80px; font-size: 10px;")

            txt_input = QLineEdit(task.goal_text)
            txt_input.setPlaceholderText(f"Goal for Day {task.day_number}...")

            # Status pill
            if task.is_completed:
                status_pill = QLabel("✓ Done")
                status_pill.setStyleSheet("color: #10B981; font-weight: bold; min-width: 45px; font-size: 10px;")
            elif task.is_delayed:
                status_pill = QLabel("⚠️ Delayed")
                status_pill.setStyleSheet("color: #F59E0B; font-weight: bold; min-width: 55px; font-size: 10px;")
            else:
                status_pill = QLabel("Pending")
                status_pill.setStyleSheet("color: #94A3B8; min-width: 50px; font-size: 10px;")

            row_layout.addWidget(day_lbl)
            row_layout.addWidget(date_lbl)
            row_layout.addWidget(status_pill)
            row_layout.addWidget(txt_input, stretch=1)

            self.rows_layout.addWidget(row_frame)
            self.input_rows.append((task.id, txt_input)) # type: ignore

        self.rows_layout.addStretch()

    def _on_extend_project_clicked(self):
        extra = self.spin_extra_days.value()
        try:
            self.project = self.db.add_days_to_project(self.project.id, extra) # type: ignore
            self._populate_rows()
            self.milestones_updated.emit()
            QMessageBox.information(
                self,
                "Goal Extended",
                f"Added {extra} days to your goal! New end date is {self.project.end_date}.",
            )
        except Exception as e:
            QMessageBox.critical(self, "Error Extending Goal", str(e))

    def _on_save_clicked(self):
        updates: List[Tuple[int, str]] = []
        for task_id, line_edit in self.input_rows:
            new_text = line_edit.text().strip()
            if new_text:
                updates.append((task_id, new_text))

        if updates:
            self.db.bulk_update_goals(updates)

        self.milestones_updated.emit()
        self.accept()

