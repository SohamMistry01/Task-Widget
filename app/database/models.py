"""Data models for Projects and Daily Tasks."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional
from app.config import (
    STATUS_PENDING,
    STATUS_COMPLETED,
    STATUS_ADVANCED,
    STATUS_DELAYED,
)


@dataclass
class DailyTask:
    id: Optional[int]
    project_id: int
    day_number: int
    target_date: str  # YYYY-MM-DD
    goal_text: str
    status: str = STATUS_PENDING  # pending, completed, advanced, delayed, skipped
    completed_date: Optional[str] = None
    notes: str = ""

    @property
    def is_completed(self) -> bool:
        return self.status in (STATUS_COMPLETED, STATUS_ADVANCED)

    @property
    def is_advanced(self) -> bool:
        return self.status == STATUS_ADVANCED

    @property
    def is_delayed(self) -> bool:
        return self.status == STATUS_DELAYED

    @property
    def target_date_obj(self) -> date:
        return datetime.strptime(self.target_date, "%Y-%m-%d").date()

    @property
    def is_due_today(self) -> bool:
        return self.target_date_obj == date.today()

    @property
    def is_past_due(self) -> bool:
        return self.target_date_obj < date.today() and not self.is_completed


@dataclass
class Project:
    id: Optional[int]
    title: str
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD
    total_days: int
    is_active: bool = True
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def start_date_obj(self) -> date:
        return datetime.strptime(self.start_date, "%Y-%m-%d").date()

    @property
    def end_date_obj(self) -> date:
        return datetime.strptime(self.end_date, "%Y-%m-%d").date()

