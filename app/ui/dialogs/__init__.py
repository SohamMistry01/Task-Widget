"""Dialogs package."""

from app.ui.dialogs.goal_wizard import GoalWizardDialog
from app.ui.dialogs.task_detail_dialog import TaskDetailDialog
from app.ui.dialogs.settings_dialog import SettingsDialog
from app.ui.dialogs.milestones_editor_dialog import MilestonesEditorDialog

__all__ = [
    "GoalWizardDialog",
    "TaskDetailDialog",
    "SettingsDialog",
    "MilestonesEditorDialog",
]
