"""Configuration settings and constants for the Task Widget application."""

import sys
from pathlib import Path

# Paths (store data beside the .exe when bundled with PyInstaller)
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "tasks.db"

# App Metadata
APP_NAME = "PC Goal Widget"
APP_ID = "PCGoalWidget.DesktopApp"
APP_VERSION = "1.0.0"

# UI Defaults
DEFAULT_WIDGET_WIDTH = 360
DEFAULT_WIDGET_HEIGHT = 560
DEFAULT_POS_X = 1480
DEFAULT_POS_Y = 120

# Notification Defaults
DEFAULT_REMINDER_TIME_1 = "09:00"
DEFAULT_REMINDER_TIME_2 = "20:00"
NOTIFICATIONS_ENABLED_DEFAULT = True

# Task Status Constants
STATUS_PENDING = "pending"
STATUS_COMPLETED = "completed"
STATUS_ADVANCED = "advanced"
STATUS_DELAYED = "delayed"
STATUS_SKIPPED = "skipped"

