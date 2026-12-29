"""Main Frameless Desktop Widget for Windows 11."""

from datetime import date
from typing import Optional, List
from PyQt6.QtCore import Qt, QPoint, QRect, pyqtSlot
from PyQt6.QtWidgets import (
    QWidget,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QFrame,
    QGraphicsDropShadowEffect,
    QApplication,
    QSystemTrayIcon,
    QMenu,
    QMessageBox,
    QTabBar,
    QSizePolicy,
)
from PyQt6.QtGui import QColor, QIcon

from app.config import (
    DEFAULT_WIDGET_WIDTH,
    DEFAULT_WIDGET_HEIGHT,
    DEFAULT_POS_X,
    DEFAULT_POS_Y,
    STATUS_COMPLETED,
    STATUS_ADVANCED,
    STATUS_DELAYED,
)
from app.database.db_manager import DatabaseManager
from app.database.models import Project, DailyTask
from app.services.notification_service import NotificationService
from app.services.scheduler_service import ReminderScheduler
from app.ui.styles import MAIN_WIDGET_STYLE
from app.ui.components.progress_card import ProgressCard
from app.ui.components.task_item import TaskItemWidget
from app.ui.dialogs.goal_wizard import GoalWizardDialog
from app.ui.dialogs.task_detail_dialog import TaskDetailDialog
from app.ui.dialogs.settings_dialog import SettingsDialog
from app.ui.dialogs.milestones_editor_dialog import MilestonesEditorDialog


class DesktopWidget(QWidget):
    """Frameless, translucent Windows 11 desktop widget."""

    def __init__(
        self,
        db: DatabaseManager,
        notifier: NotificationService,
        scheduler: ReminderScheduler,
        parent=None,
    ):
        super().__init__(parent)
        self.db = db
        self.notifier = notifier
        self.scheduler = scheduler

        self._drag_position: Optional[QPoint] = None
        self._is_maximized: bool = False
        self._normal_geometry: Optional[QRect] = None
        self._updating_tabs: bool = False
        self.all_projects: List[Project] = []
        self.active_project: Optional[Project] = None

        self._init_window_flags()
        self._init_ui()
        self._setup_tray()
        self.reload_data()
        self._restore_position()

    def _init_window_flags(self):
        """Sets frameless, translucent, and layer hints."""
        mode = self.db.get_setting("window_pin_mode", "bottom")
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool

        if mode == "top":
            flags |= Qt.WindowType.WindowStaysOnTopHint
        elif mode == "bottom":
            flags |= Qt.WindowType.WindowStaysOnBottomHint

        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        if not self._is_maximized:
            self.resize(DEFAULT_WIDGET_WIDTH, DEFAULT_WIDGET_HEIGHT)

    def _init_ui(self):
        # Outer layout to support rounded shadow margin
        self.outer_layout = QVBoxLayout(self)
        self.outer_layout.setContentsMargins(12, 12, 12, 12)

        # Root Card Container
        self.root_card = QFrame()
        self.root_card.setObjectName("widgetRoot")
        self.root_card.setProperty("isMaxView", False)
        self.root_card.setStyleSheet(MAIN_WIDGET_STYLE)

        # Drop shadow effect
        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(24)
        self.shadow.setColor(QColor(0, 0, 0, 180))
        self.shadow.setOffset(0, 6)
        self.root_card.setGraphicsEffect(self.shadow)

        card_layout = QVBoxLayout(self.root_card)
        card_layout.setContentsMargins(14, 12, 14, 14)
        card_layout.setSpacing(10)

        # 1. Custom Title / Drag Bar
        self.title_bar = self._create_title_bar()
        card_layout.addWidget(self.title_bar)

        # 1b. Hint banner shown only in Restore Down view when multiple goals exist
        self.multi_goal_hint = self._create_multi_goal_hint()
        self.multi_goal_hint.setVisible(False)
        card_layout.addWidget(self.multi_goal_hint)

        # 2. Today's Spotlight Card
        self.today_card = self._create_today_card()
        card_layout.addWidget(self.today_card)

        # 3. Overall Progress Card
        self.progress_card = ProgressCard()
        self.progress_card.shift_requested.connect(self._on_shift_schedule)
        self.progress_card.realign_requested.connect(self._on_realign_schedule)
        card_layout.addWidget(self.progress_card)

        # 4. Scrollable Daily Timeline Header
        timeline_header = QHBoxLayout()
        timeline_header.setContentsMargins(0, 4, 0, 0)
        lbl_timeline = QLabel("Daily Schedule Breakdown")
        lbl_timeline.setStyleSheet("font-size: 11px; font-weight: 700; color: #A0A0A5;")

        self.btn_edit_plan = QPushButton("✏️ Edit Plan")
        self.btn_edit_plan.setProperty("class", "actionBtn")
        self.btn_edit_plan.setToolTip("Plan upcoming days, edit goals, or add more days")
        self.btn_edit_plan.clicked.connect(self.open_milestones_editor)

        timeline_header.addWidget(lbl_timeline)
        timeline_header.addStretch()
        timeline_header.addWidget(self.btn_edit_plan)
        card_layout.addLayout(timeline_header)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.timeline_container = QWidget()
        self.timeline_layout = QVBoxLayout(self.timeline_container)
        self.timeline_layout.setContentsMargins(2, 2, 2, 2)
        self.timeline_layout.setSpacing(6)
        self.scroll_area.setWidget(self.timeline_container)

        card_layout.addWidget(self.scroll_area, stretch=1)
        self.outer_layout.addWidget(self.root_card)

    def _create_title_bar(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("titleBar")
        frame.setProperty("isMaxView", False)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(4, 2, 4, 6)
        layout.setSpacing(6)

        lbl_icon = QLabel("🎯")
        lbl_icon.setStyleSheet("font-size: 14px;")
        self.lbl_header_title = QLabel("Task Widget")
        self.lbl_header_title.setObjectName("appTitle")
        self.lbl_header_title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.lbl_header_title.setMinimumWidth(0)

        # Chrome-style goal tabs (visible only in maximized view)
        self.goal_tab_bar = QTabBar()
        self.goal_tab_bar.setObjectName("goalTabBar")
        self.goal_tab_bar.setExpanding(False)
        self.goal_tab_bar.setDrawBase(False)
        self.goal_tab_bar.setUsesScrollButtons(True)
        self.goal_tab_bar.setElideMode(Qt.TextElideMode.ElideRight)
        self.goal_tab_bar.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.goal_tab_bar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.goal_tab_bar.setVisible(False)
        self.goal_tab_bar.currentChanged.connect(self._on_goal_tab_changed)

        layout.addWidget(lbl_icon)
        layout.addWidget(self.lbl_header_title, 1)
        layout.addWidget(self.goal_tab_bar)
        layout.addStretch(1)

        # Action Buttons
        self.btn_new = QPushButton("＋")
        self.btn_new.setProperty("class", "titleBtn")
        self.btn_new.setToolTip("New Goal / Setup Wizard")
        self.btn_new.clicked.connect(self.open_goal_wizard)

        self.btn_settings = QPushButton("⚙")
        self.btn_settings.setProperty("class", "titleBtn")
        self.btn_settings.setToolTip("Settings & Preferences")
        self.btn_settings.clicked.connect(self.open_settings)

        self.btn_minimize = QPushButton("🗕")
        self.btn_minimize.setProperty("class", "titleBtn")
        self.btn_minimize.setToolTip("Minimize to Tray")
        self.btn_minimize.clicked.connect(self.hide)

        self.btn_maximize = QPushButton("🗖")
        self.btn_maximize.setProperty("class", "titleBtn")
        self.btn_maximize.setToolTip("Maximize")
        self.btn_maximize.clicked.connect(self.toggle_maximize)

        self.btn_close = QPushButton("✕")
        self.btn_close.setProperty("class", "titleBtn")
        self.btn_close.setToolTip("Close Application")
        self.btn_close.clicked.connect(self._confirm_exit)

        layout.addWidget(self.btn_new)
        layout.addWidget(self.btn_settings)
        layout.addWidget(self.btn_minimize)
        layout.addWidget(self.btn_maximize)
        layout.addWidget(self.btn_close)

        return frame

    def _create_multi_goal_hint(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("multiGoalHint")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(10, 5, 8, 5)
        layout.setSpacing(6)

        self.lbl_multi_goal_hint = QLabel("Multiple goals saved — maximize to switch.")
        self.lbl_multi_goal_hint.setStyleSheet("font-size: 11px; color: #BFDBFE;")
        self.lbl_multi_goal_hint.setWordWrap(True)

        btn_go_max = QPushButton("🗖 Maximize")
        btn_go_max.setProperty("class", "actionBtn")
        btn_go_max.setStyleSheet("padding: 2px 8px; font-size: 10px;")
        btn_go_max.clicked.connect(self.toggle_maximize)

        layout.addWidget(self.lbl_multi_goal_hint, stretch=1)
        layout.addWidget(btn_go_max)
        return frame

    def _create_today_card(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("todayCard")
        frame.setProperty("class", "contentCard")
        frame.setStyleSheet(
            "background-color: rgba(36, 44, 58, 220); "
            "border: 1px solid rgba(0, 120, 212, 0.4); "
            "border-radius: 12px; padding: 6px;"
        )
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        top_row = QHBoxLayout()
        self.lbl_today_header = QLabel("TODAY'S TARGET")
        self.lbl_today_header.setStyleSheet("font-size: 10px; font-weight: 800; color: #60A5FA; letter-spacing: 0.5px;")

        self.lbl_today_date = QLabel(date.today().strftime("%a, %b %d"))
        self.lbl_today_date.setStyleSheet("font-size: 11px; color: #94A3B8;")

        top_row.addWidget(self.lbl_today_header)
        top_row.addStretch()
        top_row.addWidget(self.lbl_today_date)
        layout.addLayout(top_row)

        self.lbl_today_goal = QLabel("No active task for today.")
        self.lbl_today_goal.setStyleSheet("font-size: 13px; font-weight: 600; color: #FFFFFF;")
        self.lbl_today_goal.setWordWrap(True)
        layout.addWidget(self.lbl_today_goal)

        bottom_row = QHBoxLayout()
        self.btn_today_complete = QPushButton("Mark Today Completed ✓")
        self.btn_today_complete.setProperty("class", "primaryBtn")
        self.btn_today_complete.clicked.connect(self._on_today_complete_clicked)

        bottom_row.addStretch()
        bottom_row.addWidget(self.btn_today_complete)
        layout.addLayout(bottom_row)

        return frame

    def _setup_tray(self):
        """Creates system tray icon and menu."""
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_FileDialogInfoView))
        self.notifier.set_tray_icon(self.tray)

        tray_menu = QMenu()
        act_show = tray_menu.addAction("Show Task Widget")
        act_show.triggered.connect(self._show_widget)

        self.act_tray_maximize = tray_menu.addAction("Maximize Window")
        self.act_tray_maximize.triggered.connect(self._toggle_maximize_from_tray)

        act_new = tray_menu.addAction("Create New Goal")
        act_new.triggered.connect(self.open_goal_wizard)

        act_edit = tray_menu.addAction("Edit Milestones Plan")
        act_edit.triggered.connect(self.open_milestones_editor)

        act_test = tray_menu.addAction("Send Test Reminder")
        act_test.triggered.connect(self.scheduler.trigger_test_reminder)

        act_settings = tray_menu.addAction("Settings")
        act_settings.triggered.connect(self.open_settings)

        tray_menu.addSeparator()
        act_exit = tray_menu.addAction("Exit")
        act_exit.triggered.connect(QApplication.instance().quit)

        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _show_widget(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self._show_widget()

    # ---------------------------------------------------------
    # Maximize / Restore & Drag Persistence
    # ---------------------------------------------------------
    def _set_maximized_chrome(self, maximized: bool):
        """Updates margins, shadow, corners, and icons for maximized vs normal state."""
        if maximized:
            self.outer_layout.setContentsMargins(0, 0, 0, 0)
            self.shadow.setEnabled(False)
            self.btn_maximize.setText("🗗")
            self.btn_maximize.setToolTip("Restore Down")
            self.act_tray_maximize.setText("Restore Window Size")
        else:
            self.outer_layout.setContentsMargins(12, 12, 12, 12)
            self.shadow.setEnabled(True)
            self.btn_maximize.setText("🗖")
            self.btn_maximize.setToolTip("Maximize")
            self.act_tray_maximize.setText("Maximize Window")

        for w in (self.root_card, self.title_bar):
            w.setProperty("isMaxView", maximized)
            w.style().unpolish(w)
            w.style().polish(w)
            w.update()

        self._update_goal_tabs_visibility()

    def _apply_maximized_geometry(self):
        screen = self.screen() or QApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.availableGeometry())

    def toggle_maximize(self):
        """Toggles between normal widget geometry and full available screen area."""
        if self._is_maximized:
            self._is_maximized = False
            self._set_maximized_chrome(False)
            if self._normal_geometry is not None:
                self.setGeometry(self._normal_geometry)
            else:
                self.resize(DEFAULT_WIDGET_WIDTH, DEFAULT_WIDGET_HEIGHT)
                self._restore_position()
        else:
            self._normal_geometry = self.geometry()
            self._is_maximized = True
            self._drag_position = None
            self._set_maximized_chrome(True)
            self._apply_maximized_geometry()

    def _toggle_maximize_from_tray(self):
        if not self.isVisible():
            self._show_widget()
        self.toggle_maximize()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos_in_card = self.root_card.mapFrom(self, event.position().toPoint())
            if self.title_bar.geometry().contains(pos_in_card):
                if self.goal_tab_bar.isVisible():
                    pos_in_title = self.title_bar.mapFrom(self, event.position().toPoint())
                    if self.goal_tab_bar.geometry().contains(pos_in_title):
                        return
                self.toggle_maximize()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self._is_maximized:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if (
            not self._is_maximized
            and event.buttons() == Qt.MouseButton.LeftButton
            and self._drag_position is not None
        ):
            new_pos = event.globalPosition().toPoint() - self._drag_position
            self.move(new_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        if self._drag_position is not None:
            self._drag_position = None
            if not self._is_maximized:
                pos = self.pos()
                self.db.set_setting("window_pos_x", str(pos.x()))
                self.db.set_setting("window_pos_y", str(pos.y()))
            event.accept()

    def _restore_position(self):
        try:
            x = int(self.db.get_setting("window_pos_x", str(DEFAULT_POS_X)))
            y = int(self.db.get_setting("window_pos_y", str(DEFAULT_POS_Y)))
            # Keep within screen bounds
            screen = QApplication.primaryScreen()
            if screen:
                geom = screen.availableGeometry()
                x = max(0, min(x, geom.width() - self.width()))
                y = max(0, min(y, geom.height() - self.height()))
            self.move(x, y)
        except Exception:
            self.move(DEFAULT_POS_X, DEFAULT_POS_Y)

    def _refresh_goal_tabs(self):
        """Rebuilds the Chrome-style tab bar in creation order (oldest -> newest)."""
        self._updating_tabs = True
        try:
            while self.goal_tab_bar.count() > 0:
                self.goal_tab_bar.removeTab(0)

            active_id = self.active_project.id if self.active_project else None
            active_index = -1

            for idx, proj in enumerate(self.all_projects):
                tab_idx = self.goal_tab_bar.addTab(proj.title)
                self.goal_tab_bar.setTabData(tab_idx, proj.id)
                self.goal_tab_bar.setTabToolTip(
                    tab_idx,
                    f"{proj.title}\n{proj.start_date} → {proj.end_date} ({proj.total_days} days)",
                )
                if proj.id == active_id:
                    active_index = tab_idx

            if active_index >= 0:
                self.goal_tab_bar.setCurrentIndex(active_index)
        finally:
            self._updating_tabs = False

        self._update_goal_tabs_visibility()

    def _update_goal_tabs_visibility(self):
        """Shows goal tabs in maximized view; shows guidance banner in normal view."""
        count = len(self.all_projects)
        if self._is_maximized and count > 0:
            self.goal_tab_bar.setVisible(True)
            self.lbl_header_title.setVisible(False)
            self.multi_goal_hint.setVisible(False)
            self.lbl_header_title.setToolTip("")
        else:
            self.goal_tab_bar.setVisible(False)
            self.lbl_header_title.setVisible(True)
            show_hint = (not self._is_maximized) and count > 1
            self.multi_goal_hint.setVisible(show_hint)
            if show_hint:
                self.lbl_multi_goal_hint.setText(
                    f"{count} goals — maximize to switch tabs."
                )
                self.lbl_header_title.setToolTip(
                    f"{count} goals available. Maximize window to switch between goal tabs."
                )
            else:
                self.lbl_header_title.setToolTip("")

    def _on_goal_tab_changed(self, index: int):
        """Switches the active project when a user clicks a different goal tab."""
        if self._updating_tabs or not self._is_maximized or index < 0:
            return
        project_id = self.goal_tab_bar.tabData(index)
        if project_id is None:
            return
        if self.active_project and self.active_project.id == project_id:
            return
        self.db.set_active_project(project_id)
        self.reload_data()

    # ---------------------------------------------------------
    # Data Loading & Rendering
    # ---------------------------------------------------------
    def reload_data(self):
        """Refreshes all project tasks, progress, and spotlight."""
        # Sort oldest -> newest so new goals appear to the right of existing tabs
        self.all_projects = sorted(
            self.db.get_all_projects(),
            key=lambda p: p.id or 0,
        )
        self.active_project = self.db.get_active_project()

        # Clear timeline widgets
        while self.timeline_layout.count():
            item = self.timeline_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.active_project or not self.active_project.id:
            self._refresh_goal_tabs()
            self._render_empty_state()
            return

        self.lbl_header_title.setText(self.active_project.title)
        self.btn_edit_plan.setVisible(True)
        self._refresh_goal_tabs()

        # Load metrics
        metrics = self.db.get_project_progress(self.active_project.id)
        self.progress_card.update_data(
            title=self.active_project.title,
            start_date=self.active_project.start_date,
            end_date=self.active_project.end_date,
            metrics=metrics,
        )

        # Load today's task
        today_task = self.db.get_today_task(self.active_project.id)
        self._update_today_card(today_task)

        # Load all tasks into timeline
        tasks = self.db.get_tasks_for_project(self.active_project.id)
        for task in tasks:
            item_widget = TaskItemWidget(task)
            item_widget.status_toggled.connect(self._on_task_status_toggled)
            item_widget.item_clicked.connect(self._on_task_item_clicked)
            self.timeline_layout.addWidget(item_widget)

        self.timeline_layout.addStretch()

    def _render_empty_state(self):
        self.lbl_header_title.setText("Task Widget")
        self.btn_edit_plan.setVisible(False)
        self.progress_card.update_data(
            title="No Active Goal",
            start_date="",
            end_date="",
            metrics={"percent": 0, "completed": 0, "pending": 0, "delayed": 0, "advanced": 0},
        )
        self.lbl_today_header.setText("GET STARTED")
        self.lbl_today_goal.setText("No active goal found. Click '+' above or the button below to set your first goal!")
        self.btn_today_complete.setText("+ Create Goal Now")
        try:
            self.btn_today_complete.clicked.disconnect()
        except Exception:
            pass
        self.btn_today_complete.clicked.connect(self.open_goal_wizard)

        empty_lbl = QLabel("No tasks to display.")
        empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_lbl.setStyleSheet("color: #707075; padding: 20px; font-size: 12px;")
        self.timeline_layout.addWidget(empty_lbl)
        self.timeline_layout.addStretch()

    def _update_today_card(self, task: Optional[DailyTask]):
        try:
            self.btn_today_complete.clicked.disconnect()
        except Exception:
            pass
        self.btn_today_complete.clicked.connect(self._on_today_complete_clicked)

        if not task:
            self.lbl_today_header.setText("ALL CAUGHT UP 🎉")
            self.lbl_today_goal.setText("All planned milestones are completed! Incredible work.")
            self.btn_today_complete.setVisible(False)
            return

        self.btn_today_complete.setVisible(True)
        self.current_today_task_id = task.id

        if task.is_completed:
            status_text = "BANKED EARLY ⭐" if task.is_advanced else "COMPLETED ✓"
            self.lbl_today_header.setText(f"DAY {task.day_number} • {status_text}")
            self.lbl_today_goal.setText(task.goal_text)
            self.btn_today_complete.setText("Completed ✓ (Click to Undo)")
            self.btn_today_complete.setStyleSheet("background-color: #059669; color: white;")
        elif task.is_delayed:
            self.lbl_today_header.setText(f"DAY {task.day_number} • OVERDUE / DELAYED ⚠️")
            self.lbl_today_goal.setText(task.goal_text)
            self.btn_today_complete.setText("Catch Up & Mark Done ✓")
            self.btn_today_complete.setStyleSheet("background-color: #F59E0B; color: black; font-weight: bold;")
        else:
            self.lbl_today_header.setText(f"DAY {task.day_number} OF {self.active_project.total_days if self.active_project else ''}")
            self.lbl_today_goal.setText(task.goal_text)
            self.btn_today_complete.setText("Mark Today Completed ✓")
            self.btn_today_complete.setStyleSheet("background-color: #0078D4; color: white; font-weight: bold;")

    # ---------------------------------------------------------
    # Actions & Edge Cases
    # ---------------------------------------------------------
    def _on_today_complete_clicked(self):
        if not hasattr(self, "current_today_task_id") or self.current_today_task_id is None:
            return
        task = self.db.get_task_by_id(self.current_today_task_id)
        if not task:
            return
        if task.is_completed:
            self.db.uncomplete_task(task.id) # type: ignore
        else:
            self.db.complete_task(task.id) # type: ignore
        self.reload_data()

    def _on_task_status_toggled(self, task_id: int, mark_completed: bool):
        """
        Handles instant checking/unchecking of any day in the list.
        Supports Advance Completion (e.g. checking off Day 3 early).
        """
        if mark_completed:
            self.db.complete_task(task_id)
        else:
            self.db.uncomplete_task(task_id)
        self.reload_data()

    def _on_task_item_clicked(self, task_id: int):
        task = self.db.get_task_by_id(task_id)
        if not task:
            return
        dialog = TaskDetailDialog(task, self)
        res = dialog.exec()
        if res == 10:  # Toggle completion
            if task.is_completed:
                self.db.uncomplete_task(task.id) # type: ignore
            else:
                self.db.complete_task(task.id) # type: ignore
            self.reload_data()
        elif res == QDialog.DialogCode.Accepted:
            edited = dialog.get_edited_data()
            self.db.update_task_text(task_id, edited["goal_text"], edited["notes"])
            self.reload_data()

    def _on_shift_schedule(self):
        if not self.active_project or not self.active_project.id:
            return
        self.db.shift_schedule(self.active_project.id, days_to_shift=1)
        self.reload_data()

    def _on_realign_schedule(self):
        if not self.active_project or not self.active_project.id:
            return
        self.db.realign_schedule_from_today(self.active_project.id)
        self.reload_data()

    # ---------------------------------------------------------
    # Dialog Openers
    # ---------------------------------------------------------
    def open_goal_wizard(self):
        dialog = GoalWizardDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_goal_data()
            try:
                self.db.create_project(
                    title=data["title"],
                    start_date=data["start_date"],
                    end_date=data["end_date"],
                    daily_goals=data["daily_goals"],
                    set_active=True,
                )
                self.reload_data()
                # Send immediate confirmation toast
                self.notifier.send_notification(
                    "Goal Initialized!",
                    f"'{data['title']}' is now set. You're ready to tackle Day 1!",
                )
            except Exception as e:
                QMessageBox.critical(self, "Error Creating Goal", str(e))

    def open_milestones_editor(self):
        if not self.active_project or not self.active_project.id:
            QMessageBox.information(self, "No Active Goal", "Create a goal first before editing milestones.")
            return
        dialog = MilestonesEditorDialog(self.active_project, self.db, self)
        dialog.milestones_updated.connect(self.reload_data)
        dialog.exec()

    def open_settings(self):
        dialog = SettingsDialog(self.db, self.scheduler, self)
        dialog.settings_changed.connect(self._apply_settings_update)
        dialog.schedule_shifted.connect(self.reload_data)
        dialog.realign_requested.connect(self.reload_data)
        dialog.project_cleared.connect(self.reload_data)
        dialog.exec()

    def _apply_settings_update(self):
        self._init_window_flags()
        self.show()
        if self._is_maximized:
            self._set_maximized_chrome(True)
            self._apply_maximized_geometry()
        else:
            self._restore_position()
        self.reload_data()

    def _confirm_exit(self):
        box = QMessageBox(self)
        box.setWindowTitle("Exit Task Widget")
        box.setText("Choose an action:")
        btn_minimize = box.addButton("Minimize to Tray", QMessageBox.ButtonRole.AcceptRole)
        btn_exit = box.addButton("Exit App", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        box.exec()

        if box.clickedButton() == btn_minimize:
            self.hide()
        elif box.clickedButton() == btn_exit:
            self.scheduler.shutdown()
            QApplication.instance().quit()

