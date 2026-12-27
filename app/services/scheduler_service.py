"""Background scheduler for daily reminders using APScheduler."""

import logging
from typing import List, Callable, Optional
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.database.db_manager import DatabaseManager
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class ReminderScheduler:
    """Schedules and fires background reminders."""

    def __init__(
        self,
        db: DatabaseManager,
        notifier: NotificationService,
        on_reminder_fired: Optional[Callable[[str, str], None]] = None,
    ):
        self.db = db
        self.notifier = notifier
        self.on_reminder_fired = on_reminder_fired
        self.scheduler = BackgroundScheduler(daemon=True)
        self._is_running = False

    def start(self):
        """Starts the scheduler if not already running."""
        if not self._is_running:
            self._load_and_schedule_jobs()
            self.scheduler.start()
            self._is_running = True
            logger.info("ReminderScheduler started.")

    def shutdown(self):
        """Shuts down the scheduler gracefully."""
        if self._is_running:
            self.scheduler.shutdown(wait=False)
            self._is_running = False
            logger.info("ReminderScheduler stopped.")

    def _load_and_schedule_jobs(self):
        """Removes existing jobs and schedules from settings."""
        self.scheduler.remove_all_jobs()

        enabled = self.db.get_setting("notifications_enabled", "true").lower() == "true"
        if not enabled:
            logger.info("Notifications disabled in settings.")
            return

        time1 = self.db.get_setting("reminder_time_1", "09:00")
        time2 = self.db.get_setting("reminder_time_2", "20:00")

        for idx, t_str in enumerate([time1, time2], start=1):
            if not t_str:
                continue
            try:
                parts = t_str.split(":")
                hour = int(parts[0])
                minute = int(parts[1]) if len(parts) > 1 else 0
                job_id = f"reminder_job_{idx}"
                self.scheduler.add_job(
                    self.fire_daily_reminder,
                    trigger=CronTrigger(hour=hour, minute=minute),
                    id=job_id,
                    name=f"Daily Reminder {idx} ({t_str})",
                    replace_existing=True,
                )
                logger.info("Scheduled reminder job %s at %02d:%02d", job_id, hour, minute)
            except Exception as e:
                logger.error("Failed to parse reminder time '%s': %s", t_str, e)

    def reload_schedule(self):
        """Reloads jobs after settings change."""
        self._load_and_schedule_jobs()

    def fire_daily_reminder(self):
        """Executes the daily reminder notification."""
        project = self.db.get_active_project()
        if not project or not project.id:
            return

        task = self.db.get_today_task(project.id)
        if not task:
            return

        # Only remind if the task is not yet completed
        if not task.is_completed:
            self.notifier.send_daily_reminder(
                task_title=project.title,
                today_goal=task.goal_text,
                day_number=task.day_number,
            )
            if self.on_reminder_fired:
                self.on_reminder_fired(project.title, task.goal_text)

    def trigger_test_reminder(self) -> bool:
        """Manually triggers a test reminder immediately."""
        project = self.db.get_active_project()
        if project and project.id:
            task = self.db.get_today_task(project.id)
            title = project.title
            goal = task.goal_text if task else "Keep up the great momentum!"
            day_num = task.day_number if task else 1
            return self.notifier.send_daily_reminder(title, goal, day_num)
        else:
            return self.notifier.send_notification(
                "Task Widget Reminder",
                "Ready to achieve your goals today! Create a new goal to begin.",
            )

