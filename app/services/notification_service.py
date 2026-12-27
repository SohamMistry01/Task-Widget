"""Notification service utilizing winotify and QSystemTrayIcon fallback."""

import logging
from typing import Optional
from PyQt6.QtWidgets import QSystemTrayIcon

from app.config import APP_NAME

logger = logging.getLogger(__name__)


class NotificationService:
    """Manages Windows 11 native toast notifications with system tray fallback."""

    def __init__(self, tray_icon: Optional[QSystemTrayIcon] = None):
        self.tray_icon = tray_icon
        self.app_id = APP_NAME

    def set_tray_icon(self, tray_icon: QSystemTrayIcon):
        self.tray_icon = tray_icon

    def send_notification(
        self,
        title: str,
        message: str,
        duration: str = "long",
        sound: bool = True,
    ) -> bool:
        """Sends a native Windows 11 toast notification, falling back to tray icon if needed."""
        # 1. Attempt winotify native toast
        try:
            from winotify import Notification, audio

            toast = Notification(
                app_id=self.app_id,
                title=title,
                msg=message,
                duration=duration,
            )
            if sound:
                toast.set_audio(audio.Default, loop=False)
            else:
                toast.set_audio(audio.Silent, loop=False)

            toast.show()
            return True
        except Exception as e:
            logger.warning("winotify notification failed: %s. Falling back to tray icon.", e)

        # 2. Fallback to QSystemTrayIcon
        if self.tray_icon and self.tray_icon.isSystemTrayAvailable():
            try:
                self.tray_icon.showMessage(
                    title,
                    message,
                    QSystemTrayIcon.MessageIcon.Information,
                    5000,
                )
                return True
            except Exception as e:
                logger.error("Tray notification fallback failed: %s", e)

        return False

    def send_daily_reminder(self, task_title: str, today_goal: str, day_number: Optional[int] = None) -> bool:
        """Helper to send the daily task reminder as specified in the implementation plan."""
        prefix = f"Day {day_number} Reminder" if day_number else "Daily Reminder"
        title = f"{prefix}: {task_title}"
        message = f"🎯 Today's Goal: {today_goal}"
        return self.send_notification(title, message)

