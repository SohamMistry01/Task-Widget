"""Goal setup wizard dialog with calendar range selection and dynamic daily breakdown."""

from datetime import date, timedelta
from typing import List, Optional
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QCalendarWidget,
    QDateEdit,
    QScrollArea,
    QWidget,
    QMessageBox,
    QFrame,
)

from app.ui.styles import DIALOG_STYLE


class GoalWizardDialog(QDialog):
    """Two-step wizard: 1) Goal title & calendar range, 2) Dynamic daily breakdown."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create New Goal - Task Widget")
        self.setMinimumSize(480, 580)
        self.resize(500, 620)
        self.setStyleSheet(DIALOG_STYLE)

        self.daily_goal_inputs: List[QLineEdit] = []
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(14)

        # Step indicator header
        self.lbl_step_header = QLabel("Step 1: Set Goal & Timeline")
        self.lbl_step_header.setStyleSheet("font-size: 16px; font-weight: bold; color: #0078D4;")
        main_layout.addWidget(self.lbl_step_header)

        # Stack for steps
        self.stack = QStackedWidget()

        # Step 1 Page
        self.page_setup = self._create_setup_page()
        self.stack.addWidget(self.page_setup)

        # Step 2 Page
        self.page_breakdown = self._create_breakdown_page()
        self.stack.addWidget(self.page_breakdown)

        main_layout.addWidget(self.stack, stretch=1)

        # Bottom navigation buttons
        nav_layout = QHBoxLayout()
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_back = QPushButton("← Back")
        self.btn_back.setVisible(False)
        self.btn_back.clicked.connect(self._go_back_to_step_1)

        self.btn_next = QPushButton("Next: Daily Breakdown →")
        self.btn_next.setObjectName("primaryAction")
        self.btn_next.clicked.connect(self._on_next_clicked)

        nav_layout.addWidget(self.btn_cancel)
        nav_layout.addStretch()
        nav_layout.addWidget(self.btn_back)
        nav_layout.addWidget(self.btn_next)

        main_layout.addLayout(nav_layout)

    def _create_setup_page(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Goal title
        lbl_title = QLabel("Goal / Task Title:")
        lbl_title.setStyleSheet("font-weight: 600;")
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("e.g. Master Python in 30 Days")
        layout.addWidget(lbl_title)
        layout.addWidget(self.txt_title)

        # Date Pickers
        dates_layout = QHBoxLayout()
        dates_layout.setSpacing(12)

        start_box = QVBoxLayout()
        lbl_start = QLabel("Start Date:")
        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDate(QDate.currentDate())
        self.date_start.setDisplayFormat("yyyy-MM-dd")
        start_box.addWidget(lbl_start)
        start_box.addWidget(self.date_start)

        end_box = QVBoxLayout()
        lbl_end = QLabel("End Date:")
        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDate(QDate.currentDate().addDays(6))  # Default 7 days
        self.date_end.setDisplayFormat("yyyy-MM-dd")
        end_box.addWidget(lbl_end)
        end_box.addWidget(self.date_end)

        dates_layout.addLayout(start_box)
        dates_layout.addLayout(end_box)
        layout.addLayout(dates_layout)

        # Quick duration presets
        presets_layout = QHBoxLayout()
        presets_layout.setSpacing(6)
        lbl_presets = QLabel("Quick Presets:")
        lbl_presets.setStyleSheet("color: #A0A0A5; font-size: 11px;")
        presets_layout.addWidget(lbl_presets)

        for days, label in [(7, "7 Days"), (14, "14 Days"), (30, "30 Days")]:
            btn = QPushButton(label)
            btn.setStyleSheet("padding: 4px 8px; font-size: 11px;")
            btn.clicked.connect(lambda _, d=days: self._apply_preset_days(d))
            presets_layout.addWidget(btn)

        presets_layout.addStretch()
        layout.addLayout(presets_layout)

        # Interactive Calendar Widget
        lbl_cal = QLabel("Interactive Calendar Preview:")
        lbl_cal.setStyleSheet("font-weight: 600; margin-top: 4px;")
        layout.addWidget(lbl_cal)

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setSelectedDate(self.date_end.date())
        self.calendar.clicked.connect(self._on_calendar_date_clicked)
        layout.addWidget(self.calendar, stretch=1)

        # Connect date changes
        self.date_start.dateChanged.connect(self._on_dates_changed)
        self.date_end.dateChanged.connect(self._on_dates_changed)

        self.lbl_duration_info = QLabel("Total: 7 Days")
        self.lbl_duration_info.setStyleSheet("font-weight: 600; color: #0078D4;")
        layout.addWidget(self.lbl_duration_info)

        return widget

    def _create_breakdown_page(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Info bar
        info_layout = QHBoxLayout()
        self.lbl_breakdown_summary = QLabel("")
        self.lbl_breakdown_summary.setStyleSheet("font-weight: 600;")
        info_layout.addWidget(self.lbl_breakdown_summary)
        info_layout.addStretch()

        btn_autofill = QPushButton("⚡ Auto-fill Defaults")
        btn_autofill.setStyleSheet("padding: 4px 10px; font-size: 11px;")
        btn_autofill.clicked.connect(self._autofill_goals)
        info_layout.addWidget(btn_autofill)
        layout.addLayout(info_layout)

        # Scrollable area with daily fields
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.breakdown_container = QWidget()
        self.breakdown_layout = QVBoxLayout(self.breakdown_container)
        self.breakdown_layout.setContentsMargins(4, 4, 10, 4)
        self.breakdown_layout.setSpacing(8)
        self.scroll_area.setWidget(self.breakdown_container)

        layout.addWidget(self.scroll_area, stretch=1)
        return widget

    def _apply_preset_days(self, days: int):
        start = self.date_start.date()
        new_end = start.addDays(days - 1)
        self.date_end.setDate(new_end)
        self.calendar.setSelectedDate(new_end)

    def _on_calendar_date_clicked(self, qdate: QDate):
        if qdate >= self.date_start.date():
            self.date_end.setDate(qdate)
        else:
            self.date_start.setDate(qdate)

    def _on_dates_changed(self):
        start = self.date_start.date()
        end = self.date_end.date()
        days = start.daysTo(end) + 1
        if days > 0:
            self.lbl_duration_info.setText(f"Total: {days} Days ({start.toString('yyyy-MM-dd')} to {end.toString('yyyy-MM-dd')})")
        else:
            self.lbl_duration_info.setText("⚠️ End date must be on or after start date.")

    def _on_next_clicked(self):
        if self.stack.currentIndex() == 0:
            # Validate Step 1
            title = self.txt_title.text().strip()
            if not title:
                QMessageBox.warning(self, "Title Required", "Please enter a title for your goal or task.")
                self.txt_title.setFocus()
                return

            start = self.date_start.date()
            end = self.date_end.date()
            days = start.daysTo(end) + 1
            if days <= 0:
                QMessageBox.warning(self, "Invalid Date Range", "End date must be on or after the start date.")
                return

            if days > 180:
                QMessageBox.warning(self, "Range Too Long", "Please choose a timeframe under 180 days for daily tracking.")
                return

            # Build step 2 dynamic fields
            self._build_daily_breakdown_fields(days)

            # Switch view
            self.lbl_step_header.setText(f"Step 2: Daily Breakdown ({days} Days)")
            self.lbl_breakdown_summary.setText(f"Define milestone for each of the {days} days:")
            self.btn_back.setVisible(True)
            self.btn_next.setText("Create Goal & Set Widget ✓")
            self.stack.setCurrentIndex(1)
        else:
            # Confirm and finish
            self.accept()

    def _go_back_to_step_1(self):
        self.lbl_step_header.setText("Step 1: Set Goal & Timeline")
        self.btn_back.setVisible(False)
        self.btn_next.setText("Next: Daily Breakdown →")
        self.stack.setCurrentIndex(0)

    def _build_daily_breakdown_fields(self, total_days: int):
        # Clear existing
        while self.breakdown_layout.count():
            item = self.breakdown_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.daily_goal_inputs.clear()

        start_date = self.date_start.date().toPyDate()

        for idx in range(total_days):
            day_num = idx + 1
            cur_date = start_date + timedelta(days=idx)
            row_frame = QFrame()
            row_frame.setStyleSheet(
                "background-color: rgba(30, 30, 34, 180); "
                "border: 1px solid rgba(255, 255, 255, 0.08); "
                "border-radius: 8px; padding: 4px;"
            )
            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(8, 4, 8, 4)
            row_layout.setSpacing(10)

            lbl_day = QLabel(f"Day {day_num}")
            lbl_day.setStyleSheet("font-weight: bold; min-width: 50px; color: #FFFFFF;")

            lbl_date = QLabel(cur_date.strftime("%a, %b %d"))
            lbl_date.setStyleSheet("color: #A0A0A5; min-width: 90px; font-size: 11px;")

            txt_input = QLineEdit()
            txt_input.setPlaceholderText(f"Goal for Day {day_num}...")
            self.daily_goal_inputs.append(txt_input)

            row_layout.addWidget(lbl_day)
            row_layout.addWidget(lbl_date)
            row_layout.addWidget(txt_input, stretch=1)

            self.breakdown_layout.addWidget(row_frame)

        self.breakdown_layout.addStretch()

    def _autofill_goals(self):
        title = self.txt_title.text().strip() or "Milestone"
        for idx, field in enumerate(self.daily_goal_inputs):
            if not field.text().strip():
                field.setText(f"{title} - Part {idx + 1}")

    def get_goal_data(self):
        """Returns collected setup data."""
        title = self.txt_title.text().strip()
        start_date = self.date_start.date().toString("yyyy-MM-dd")
        end_date = self.date_end.date().toString("yyyy-MM-dd")
        daily_goals = [field.text().strip() for field in self.daily_goal_inputs]
        return {
            "title": title,
            "start_date": start_date,
            "end_date": end_date,
            "daily_goals": daily_goals,
        }

