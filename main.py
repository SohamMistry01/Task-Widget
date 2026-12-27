"""Main application entry point for Task Widget."""

import sys
import logging
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from app.config import APP_NAME, APP_ID
from app.database.db_manager import DatabaseManager
from app.services.notification_service import NotificationService
from app.services.scheduler_service import ReminderScheduler
from app.ui.widget import DesktopWidget

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("TaskWidgetApp")


def main():
    # Windows 11 App ID for toast notifications
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception as e:
        logger.debug("Could not set Windows AppUserModelID: %s", e)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("TaskWidget")
    app.setQuitOnLastWindowClosed(False)  # Keep running in system tray

    # Set default modern font
    font = QFont("Segoe UI", 10)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    app.setFont(font)

    # Initialize Backend Services
    db = DatabaseManager()
    notifier = NotificationService()
    scheduler = ReminderScheduler(db, notifier)
    scheduler.start()

    # Clean shutdown on application exit
    app.aboutToQuit.connect(scheduler.shutdown)

    # Initialize Main Desktop Widget
    widget = DesktopWidget(db, notifier, scheduler)
    widget.show()

    logger.info("Task Widget started successfully.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

