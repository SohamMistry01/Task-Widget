"""SQLite Database manager for task widget."""

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple, Dict, Any, Generator
from pathlib import Path

from app.config import (
    DB_PATH,
    STATUS_PENDING,
    STATUS_COMPLETED,
    STATUS_ADVANCED,
    STATUS_DELAYED,
)
from app.database.models import Project, DailyTask


class DatabaseManager:
    """Handles all SQLite persistence operations."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
        finally:
            conn.close()

    def _init_db(self):
        """Initializes tables and indexes."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Projects Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    total_days INTEGER NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL
                )
            """)

            # Daily Tasks Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    day_number INTEGER NOT NULL,
                    target_date TEXT NOT NULL,
                    goal_text TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    completed_date TEXT,
                    notes TEXT DEFAULT '',
                    FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE
                )
            """)

            # App Settings Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_project ON daily_tasks(project_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_date ON daily_tasks(target_date);")
            conn.commit()

    # ---------------------------------------------------------
    # Settings Operations
    # ---------------------------------------------------------
    def get_setting(self, key: str, default: str = "") -> str:
        with self._get_connection() as conn:
            row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO app_settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )
            conn.commit()

    # ---------------------------------------------------------
    # Project Operations
    # ---------------------------------------------------------
    def create_project(
        self,
        title: str,
        start_date: str,
        end_date: str,
        daily_goals: List[str],
        set_active: bool = True,
    ) -> Project:
        """Creates a project and generates daily tasks for each day in range."""
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        total_days = (end - start).days + 1

        if total_days <= 0:
            raise ValueError("End date must be on or after start date.")

        now_iso = datetime.now().isoformat()

        with self._get_connection() as conn:
            cursor = conn.cursor()

            if set_active:
                cursor.execute("UPDATE projects SET is_active = 0")

            cursor.execute(
                """
                INSERT INTO projects (title, start_date, end_date, total_days, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (title, start_date, end_date, total_days, 1 if set_active else 0, now_iso),
            )
            project_id = cursor.lastrowid

            # Insert daily tasks
            for day_idx in range(total_days):
                day_num = day_idx + 1
                task_date = (start + timedelta(days=day_idx)).strftime("%Y-%m-%d")
                goal_text = (
                    daily_goals[day_idx]
                    if day_idx < len(daily_goals) and daily_goals[day_idx].strip()
                    else f"Day {day_num} Milestone"
                )

                cursor.execute(
                    """
                    INSERT INTO daily_tasks (project_id, day_number, target_date, goal_text, status)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (project_id, day_num, task_date, goal_text, STATUS_PENDING),
                )

            conn.commit()

        project = self.get_project_by_id(project_id)
        if not project:
            raise RuntimeError("Failed to retrieve created project.")
        self.refresh_delayed_tasks(project_id)
        return project

    def get_project_by_id(self, project_id: int) -> Optional[Project]:
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            if not row:
                return None
            return Project(
                id=row["id"],
                title=row["title"],
                start_date=row["start_date"],
                end_date=row["end_date"],
                total_days=row["total_days"],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
            )

    def get_active_project(self) -> Optional[Project]:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM projects WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            project = Project(
                id=row["id"],
                title=row["title"],
                start_date=row["start_date"],
                end_date=row["end_date"],
                total_days=row["total_days"],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
            )
        if project.id:
            self.refresh_delayed_tasks(project.id)
        return project

    def set_active_project(self, project_id: int):
        with self._get_connection() as conn:
            conn.execute("UPDATE projects SET is_active = 0")
            conn.execute("UPDATE projects SET is_active = 1 WHERE id = ?", (project_id,))
            conn.commit()

    def get_all_projects(self) -> List[Project]:
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
            return [
                Project(
                    id=row["id"],
                    title=row["title"],
                    start_date=row["start_date"],
                    end_date=row["end_date"],
                    total_days=row["total_days"],
                    is_active=bool(row["is_active"]),
                    created_at=row["created_at"],
                )
                for row in rows
            ]

    def delete_project(self, project_id: int):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            # Set another active if available
            conn.execute(
                "UPDATE projects SET is_active = 1 WHERE id = (SELECT id FROM projects ORDER BY id DESC LIMIT 1)"
            )
            conn.commit()

    # ---------------------------------------------------------
    # Task Operations
    # ---------------------------------------------------------
    def get_tasks_for_project(self, project_id: int) -> List[DailyTask]:
        self.refresh_delayed_tasks(project_id)
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM daily_tasks WHERE project_id = ? ORDER BY day_number ASC",
                (project_id,),
            ).fetchall()
            return [
                DailyTask(
                    id=row["id"],
                    project_id=row["project_id"],
                    day_number=row["day_number"],
                    target_date=row["target_date"],
                    goal_text=row["goal_text"],
                    status=row["status"],
                    completed_date=row["completed_date"],
                    notes=row["notes"] or "",
                )
                for row in rows
            ]

    def get_task_by_id(self, task_id: int) -> Optional[DailyTask]:
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM daily_tasks WHERE id = ?", (task_id,)).fetchone()
            if not row:
                return None
            return DailyTask(
                id=row["id"],
                project_id=row["project_id"],
                day_number=row["day_number"],
                target_date=row["target_date"],
                goal_text=row["goal_text"],
                status=row["status"],
                completed_date=row["completed_date"],
                notes=row["notes"] or "",
            )

    def get_today_task(self, project_id: int) -> Optional[DailyTask]:
        """Finds today's task, or next pending task."""
        today_str = date.today().strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM daily_tasks WHERE project_id = ? AND target_date = ?",
                (project_id, today_str),
            ).fetchone()
            if row:
                return DailyTask(
                    id=row["id"],
                    project_id=row["project_id"],
                    day_number=row["day_number"],
                    target_date=row["target_date"],
                    goal_text=row["goal_text"],
                    status=row["status"],
                    completed_date=row["completed_date"],
                    notes=row["notes"] or "",
                )
            # If no exact task for today, find first uncompleted task
            row = conn.execute(
                "SELECT * FROM daily_tasks WHERE project_id = ? AND status NOT IN (?, ?) ORDER BY day_number ASC LIMIT 1",
                (project_id, STATUS_COMPLETED, STATUS_ADVANCED),
            ).fetchone()
            if row:
                return DailyTask(
                    id=row["id"],
                    project_id=row["project_id"],
                    day_number=row["day_number"],
                    target_date=row["target_date"],
                    goal_text=row["goal_text"],
                    status=row["status"],
                    completed_date=row["completed_date"],
                    notes=row["notes"] or "",
                )
        return None

    def complete_task(self, task_id: int, custom_date: Optional[str] = None) -> DailyTask:
        """
        Marks task completed.
        If completed before target_date, status is 'advanced'.
        Otherwise, status is 'completed'.
        """
        today = date.today()
        today_str = custom_date or today.strftime("%Y-%m-%d")

        task = self.get_task_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found.")

        target = datetime.strptime(task.target_date, "%Y-%m-%d").date()
        status = STATUS_ADVANCED if target > today else STATUS_COMPLETED

        with self._get_connection() as conn:
            conn.execute(
                "UPDATE daily_tasks SET status = ?, completed_date = ? WHERE id = ?",
                (status, today_str, task_id),
            )
            conn.commit()

        updated_task = self.get_task_by_id(task_id)
        if not updated_task:
            raise RuntimeError("Failed to reload completed task.")
        return updated_task

    def uncomplete_task(self, task_id: int) -> DailyTask:
        """Resets a completed or advanced task back to pending or delayed."""
        task = self.get_task_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found.")

        target = datetime.strptime(task.target_date, "%Y-%m-%d").date()
        today = date.today()
        status = STATUS_DELAYED if target < today else STATUS_PENDING

        with self._get_connection() as conn:
            conn.execute(
                "UPDATE daily_tasks SET status = ?, completed_date = NULL WHERE id = ?",
                (status, task_id),
            )
            conn.commit()

        updated_task = self.get_task_by_id(task_id)
        if not updated_task:
            raise RuntimeError("Failed to reload uncompleted task.")
        return updated_task

    def update_task_text(self, task_id: int, goal_text: str, notes: str = ""):
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE daily_tasks SET goal_text = ?, notes = ? WHERE id = ?",
                (goal_text, notes, task_id),
            )
            conn.commit()

    def bulk_update_goals(self, updates: List[Tuple[int, str]]):
        """Updates goal_text for multiple tasks: list of (task_id, goal_text)."""
        with self._get_connection() as conn:
            conn.executemany(
                "UPDATE daily_tasks SET goal_text = ? WHERE id = ?",
                [(text, tid) for tid, text in updates],
            )
            conn.commit()

    def add_days_to_project(self, project_id: int, extra_days: int) -> Project:
        """Appends extra days to the end of an existing project."""
        if extra_days <= 0:
            return self.get_project_by_id(project_id)  # type: ignore

        project = self.get_project_by_id(project_id)
        if not project:
            raise ValueError(f"Project with id {project_id} not found.")

        with self._get_connection() as conn:
            last_task = conn.execute(
                "SELECT day_number, target_date FROM daily_tasks WHERE project_id = ? ORDER BY day_number DESC LIMIT 1",
                (project_id,),
            ).fetchone()

            if last_task:
                last_day_num = last_task["day_number"]
                last_date = datetime.strptime(last_task["target_date"], "%Y-%m-%d").date()
            else:
                last_day_num = 0
                last_date = datetime.strptime(project.start_date, "%Y-%m-%d").date() - timedelta(days=1)

            new_end_date = project.end_date
            for idx in range(1, extra_days + 1):
                new_day_num = last_day_num + idx
                new_date = (last_date + timedelta(days=idx)).strftime("%Y-%m-%d")
                new_end_date = new_date
                conn.execute(
                    """
                    INSERT INTO daily_tasks (project_id, day_number, target_date, goal_text, status)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (project_id, new_day_num, new_date, f"Day {new_day_num} Milestone", STATUS_PENDING),
                )

            new_total = last_day_num + extra_days
            conn.execute(
                "UPDATE projects SET end_date = ?, total_days = ? WHERE id = ?",
                (new_end_date, new_total, project_id),
            )
            conn.commit()

        return self.get_project_by_id(project_id)  # type: ignore

    def refresh_delayed_tasks(self, project_id: int):
        """Flags uncompleted tasks whose target_date is past today as delayed."""
        today_str = date.today().strftime("%Y-%m-%d")
        with self._get_connection() as conn:
            conn.execute(
                """
                UPDATE daily_tasks
                SET status = ?
                WHERE project_id = ?
                  AND target_date < ?
                  AND status = ?
                """,
                (STATUS_DELAYED, project_id, today_str, STATUS_PENDING),
            )
            conn.commit()

    # ---------------------------------------------------------
    # Schedule Shifting & Catch-Up (Edge Case Handling)
    # ---------------------------------------------------------
    def shift_schedule(self, project_id: int, days_to_shift: int = 1) -> Project:
        """
        Shifts all pending or delayed tasks forward by `days_to_shift` days.
        Preserves completed and advanced tasks.
        Updates the project end_date and total_days accordingly.
        """
        if days_to_shift <= 0:
            return self.get_project_by_id(project_id) # type: ignore

        with self._get_connection() as conn:
            tasks = conn.execute(
                """
                SELECT id, target_date FROM daily_tasks
                WHERE project_id = ? AND status NOT IN (?, ?)
                ORDER BY day_number ASC
                """,
                (project_id, STATUS_COMPLETED, STATUS_ADVANCED),
            ).fetchall()

            for t in tasks:
                old_date = datetime.strptime(t["target_date"], "%Y-%m-%d").date()
                new_date = (old_date + timedelta(days=days_to_shift)).strftime("%Y-%m-%d")
                conn.execute(
                    "UPDATE daily_tasks SET target_date = ?, status = ? WHERE id = ?",
                    (new_date, STATUS_PENDING, t["id"]),
                )

            # Recalculate project end date
            last_task = conn.execute(
                "SELECT target_date FROM daily_tasks WHERE project_id = ? ORDER BY target_date DESC LIMIT 1",
                (project_id,),
            ).fetchone()

            if last_task:
                conn.execute(
                    "UPDATE projects SET end_date = ? WHERE id = ?",
                    (last_task["target_date"], project_id),
                )

            conn.commit()

        self.refresh_delayed_tasks(project_id)
        proj = self.get_project_by_id(project_id)
        if not proj:
            raise RuntimeError("Project not found after shifting schedule.")
        return proj

    def realign_schedule_from_today(self, project_id: int) -> Project:
        """
        Graceful Resolution: Realigns all uncompleted tasks (delayed and pending)
        consecutively starting from TODAY onward.
        """
        today = date.today()
        with self._get_connection() as conn:
            tasks = conn.execute(
                """
                SELECT id FROM daily_tasks
                WHERE project_id = ? AND status NOT IN (?, ?)
                ORDER BY day_number ASC
                """,
                (project_id, STATUS_COMPLETED, STATUS_ADVANCED),
            ).fetchall()

            for idx, t in enumerate(tasks):
                new_date = (today + timedelta(days=idx)).strftime("%Y-%m-%d")
                conn.execute(
                    "UPDATE daily_tasks SET target_date = ?, status = ? WHERE id = ?",
                    (new_date, STATUS_PENDING, t["id"]),
                )

            last_task = conn.execute(
                "SELECT target_date FROM daily_tasks WHERE project_id = ? ORDER BY target_date DESC LIMIT 1",
                (project_id,),
            ).fetchone()

            if last_task:
                conn.execute(
                    "UPDATE projects SET end_date = ? WHERE id = ?",
                    (last_task["target_date"], project_id),
                )

            conn.commit()

        self.refresh_delayed_tasks(project_id)
        proj = self.get_project_by_id(project_id)
        if not proj:
            raise RuntimeError("Project not found after realigning schedule.")
        return proj

    # ---------------------------------------------------------
    # Progress Calculation
    # ---------------------------------------------------------
    def get_project_progress(self, project_id: int) -> Dict[str, Any]:
        """Calculates completed, advanced, delayed, pending and overall progress percentage."""
        self.refresh_delayed_tasks(project_id)
        with self._get_connection() as conn:
            total = conn.execute(
                "SELECT COUNT(*) as count FROM daily_tasks WHERE project_id = ?",
                (project_id,),
            ).fetchone()["count"]

            if total == 0:
                return {
                    "total": 0,
                    "completed": 0,
                    "advanced": 0,
                    "delayed": 0,
                    "pending": 0,
                    "percent": 0.0,
                    "effective_completed": 0,
                }

            completed = conn.execute(
                "SELECT COUNT(*) as count FROM daily_tasks WHERE project_id = ? AND status = ?",
                (project_id, STATUS_COMPLETED),
            ).fetchone()["count"]

            advanced = conn.execute(
                "SELECT COUNT(*) as count FROM daily_tasks WHERE project_id = ? AND status = ?",
                (project_id, STATUS_ADVANCED),
            ).fetchone()["count"]

            delayed = conn.execute(
                "SELECT COUNT(*) as count FROM daily_tasks WHERE project_id = ? AND status = ?",
                (project_id, STATUS_DELAYED),
            ).fetchone()["count"]

            pending = conn.execute(
                "SELECT COUNT(*) as count FROM daily_tasks WHERE project_id = ? AND status = ?",
                (project_id, STATUS_PENDING),
            ).fetchone()["count"]

            effective_completed = completed + advanced
            percent = round((effective_completed / total) * 100, 1)

            return {
                "total": total,
                "completed": completed,
                "advanced": advanced,
                "delayed": delayed,
                "pending": pending,
                "effective_completed": effective_completed,
                "percent": percent,
            }
