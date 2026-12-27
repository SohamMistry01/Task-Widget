"""Settings dialog for notifications, window pinning, and schedule adjustments."""

from PyQt6.QtCore import Qt, QTime, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QCheckBox,
    QTimeEdit,
    QPushButton,
    QComboBox,
    QFrame,
    QMessageBox,
)

from app.database.db_manager import DatabaseManager
from app.services.scheduler_service import ReminderScheduler
from app.ui.styles import DIALOG_STYLE


class SettingsDialog(QDialog):
    """User preferences for notifications, window pinning, and schedule controls."""

    settings_changed = pyqtSignal()
    schedule_shifted = pyqtSignal()
    realign_requested = pyqtSignal()
    project_cleared = pyqtSignal()

    def __init__(self, db: DatabaseManager, scheduler: ReminderScheduler, parent=None):
        super().__init__(parent)
        self.db = db
        self.scheduler = scheduler
        self.setWindowTitle("Widget Settings & Preferences")
        self.setMinimumWidth(380)
        self.setStyleSheet(DIALOG_STYLE)
        self._init_ui()
        self._load_settings()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # 1. Notifications Section
        lbl_notif_section = QLabel("Windows 11 Native Notifications")
        lbl_notif_section.setStyleSheet("font-size: 14px; font-weight: bold; color: #0078D4;")
        layout.addWidget(lbl_notif_section)

        self.chk_notif_enabled = QCheckBox("Enable Daily Action Center Reminders")
        layout.addWidget(self.chk_notif_enabled)

        # Time pickers
        times_layout = QHBoxLayout()
        lbl_time1 = QLabel("Morning Time:")
        self.time_morning = QTimeEdit()
        self.time_morning.setDisplayFormat("HH:mm")

        lbl_time2 = QLabel("Evening Time:")
        self.time_evening = QTimeEdit()
        self.time_evening.setDisplayFormat("HH:mm")

        times_layout.addWidget(lbl_time1)
        times_layout.addWidget(self.time_morning)
        times_layout.addSpacing(10)
        times_layout.addWidget(lbl_time2)
        times_layout.addWidget(self.time_evening)
        layout.addLayout(times_layout)

        # Test Notification button
        btn_test_notif = QPushButton("🔔 Send Test Notification Toast")
        btn_test_notif.clicked.connect(self._send_test_toast)
        layout.addWidget(btn_test_notif)

        layout.addSpacing(6)

        # 2. Window Layer Section
        lbl_win_section = QLabel("Desktop Widget Behavior")
        lbl_win_section.setStyleSheet("font-size: 14px; font-weight: bold; color: #0078D4;")
        layout.addWidget(lbl_win_section)

        pin_layout = QHBoxLayout()
        lbl_pin = QLabel("Pinning Mode:")
        self.combo_pin = QComboBox()
        self.combo_pin.addItems([
            "Pinned to Desktop (Bottom Layer)",
            "Normal Floating Window",
            "Always on Top",
        ])
        pin_layout.addWidget(lbl_pin)
        pin_layout.addWidget(self.combo_pin, stretch=1)
        layout.addLayout(pin_layout)

        btn_reset_pos = QPushButton("Reset Position to Top-Right Corner")
        btn_reset_pos.clicked.connect(self._reset_position)
        layout.addWidget(btn_reset_pos)

        layout.addSpacing(6)

        # 3. Schedule & Goal Tools
        lbl_sched_section = QLabel("Schedule Recovery & Maintenance")
        lbl_sched_section.setStyleSheet("font-size: 14px; font-weight: bold; color: #0078D4;")
        layout.addWidget(lbl_sched_section)

        sched_btn_layout = QHBoxLayout()
        btn_shift = QPushButton("Shift +1 Day")
        btn_shift.setToolTip("Push pending tasks forward by 1 day")
        btn_shift.clicked.connect(self._shift_schedule)

        btn_catchup = QPushButton("Catch-Up Today")
        btn_catchup.setToolTip("Realign uncompleted tasks starting today")
        btn_catchup.clicked.connect(self._realign_today)

        sched_btn_layout.addWidget(btn_shift)
        sched_btn_layout.addWidget(btn_catchup)
        layout.addLayout(sched_btn_layout)

        btn_delete_goal = QPushButton("🗑 Delete Current Goal")
        btn_delete_goal.setStyleSheet("background-color: rgba(239, 68, 68, 0.2); border: 1px solid #EF4444; color: #FCA5A5;")
        btn_delete_goal.clicked.connect(self._delete_current_goal)
        layout.addWidget(btn_delete_goal)

        layout.addStretch()

        # Bottom buttons
        bottom_layout = QHBoxLayout()
        btn_close = QPushButton("Cancel")
        btn_close.clicked.connect(self.reject)

        btn_save = QPushButton("Save Settings")
        btn_save.setObjectName("primaryAction")
        btn_save.clicked.connect(self._save_settings)

        bottom_layout.addWidget(btn_close)
        bottom_layout.addStretch()
        bottom_layout.addWidget(btn_save)
        layout.addLayout(bottom_layout)

    def _load_settings(self):
        enabled = self.db.get_setting("notifications_enabled", "true").lower() == "true"
        self.chk_notif_enabled.setChecked(enabled)

        time1 = self.db.get_setting("reminder_time_1", "09:00")
        time2 = self.db.get_setting("reminder_time_2", "20:00")

        self.time_morning.setTime(QTime.fromString(time1, "HH:mm") if time1 else QTime(9, 0))
        self.time_evening.setTime(QTime.fromString(time2, "HH:mm") if time2 else QTime(20, 0))

        mode = self.db.get_setting("window_pin_mode", "bottom")
        if mode == "top":
            self.combo_pin.setCurrentIndex(2)
        elif mode == "normal":
            self.combo_pin.setCurrentIndex(1)
        else:
            self.combo_pin.setCurrentIndex(0)

    def _save_settings(self):
        self.db.set_setting("notifications_enabled", str(self.chk_notif_enabled.isChecked()).lower())
        self.db.set_setting("reminder_time_1", self.time_morning.time().toString("HH:mm"))
        self.db.set_setting("reminder_time_2", self.time_evening.time().toString("HH:mm"))

        idx = self.combo_pin.currentIndex()
        mode = "bottom" if idx == 0 else ("normal" if idx == 1 else "top")
        self.db.set_setting("window_pin_mode", mode)

        self.scheduler.reload_schedule()
        self.settings_changed.emit()
        self.accept()

    def _send_test_toast(self):
        success = self.scheduler.trigger_test_reminder()
        if success:
            QMessageBox.information(self, "Notification Sent", "Check your Windows 11 Action Center for the toast reminder!")
        else:
            QMessageBox.warning(self, "Notification Notice", "Sent toast; check notification settings if it was silenced.")

    def _reset_position(self):
        self.db.set_setting("window_pos_x", "1480")
        self.db.set_setting("window_pos_y", "120")
        self.settings_changed.emit()

    def _shift_schedule(self):
        project = self.db.get_active_project()
        if not project or not project.id:
            QMessageBox.information(self, "No Active Goal", "Create a goal first.")
            return
        self.db.shift_schedule(project.id, days_to_shift=1)
        self.schedule_shifted.emit()
        QMessageBox.information(self, "Schedule Shifted", "Uncompleted tasks have been shifted forward by 1 day.")

    def _realign_today(self):
        project = self.db.get_active_project()
        if not project or not project.id:
            QMessageBox.information(self, "No Active Goal", "Create a goal first.")
            return
        self.db.realign_schedule_from_today(project.id)
        self.realign_requested.emit()
        QMessageBox.information(self, "Schedule Realigned", "All uncompleted tasks have been aligned consecutively starting from today.")

    def _delete_current_goal(self):
        project = self.db.get_active_project()
        if not project or not project.id:
            return
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete goal '{project.title}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_project(project.id)
            self.project_cleared.emit()
            self.accept()

