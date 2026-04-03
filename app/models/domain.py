from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from app.core.constants import (
    DEFAULT_TASK_MAX_ATTEMPTS,
    DEFAULT_TASK_TIME_LIMIT_SECONDS,
    STATUS_IN_PROGRESS,
    normalize_name,
)


@dataclass(frozen=True)
class TaskDefinition:
    name: str
    display_name: str
    pass_rule: str
    visibility_rule: str = "always_visible"
    time_limit_seconds: Optional[int] = DEFAULT_TASK_TIME_LIMIT_SECONDS
    max_attempts: int = DEFAULT_TASK_MAX_ATTEMPTS
    description: Optional[str] = None


@dataclass(frozen=True)
class StepDefinition:
    name: str
    display_name: str
    tasks: list[TaskDefinition]
    description: Optional[str] = None

    def get_task(self, task_name: str) -> TaskDefinition:
        target = normalize_name(task_name)
        for task in self.tasks:
            if normalize_name(task.name) == target or normalize_name(task.display_name) == target:
                return task
        raise KeyError(f"Task '{task_name}' not found in step '{self.name}'")


@dataclass(frozen=True)
class FlowDefinition:
    version: str
    steps: list[StepDefinition]

    def get_step(self, step_name: str) -> StepDefinition:
        target = normalize_name(step_name)
        for step in self.steps:
            if normalize_name(step.name) == target or normalize_name(step.display_name) == target:
                return step
        raise KeyError(f"Step '{step_name}' not found")

    def get_task(self, step_name: str, task_name: str) -> TaskDefinition:
        step = self.get_step(step_name)
        return step.get_task(task_name)


@dataclass
class EvaluationResult:
    passed: bool
    note: Optional[str] = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditEvent:
    timestamp: datetime
    event_type: str
    message: str
    step_name: Optional[str] = None
    task_name: Optional[str] = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskState:
    completed: bool = False
    passed: Optional[bool] = None
    attempts_used: int = 0
    completed_at: Optional[datetime] = None
    last_attempt_at: Optional[datetime] = None
    note: Optional[str] = None
    last_payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class UserState:
    user_id: str
    email: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = STATUS_IN_PROGRESS
    task_states: dict[str, TaskState] = field(default_factory=dict)
    audit_log: list[AuditEvent] = field(default_factory=list)
    accepted_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None
    unlocked_task_keys: set[str] = field(default_factory=set)

    def get_task_state(self, task_key: str) -> Optional[TaskState]:
        return self.task_states.get(task_key)

    def is_task_completed(self, task_key: str) -> bool:
        state = self.task_states.get(task_key)
        return bool(state and state.completed)


@dataclass
class TaskExecutionResult:
    user_id: str
    step_name: str
    task_name: str
    task_key: str
    passed: bool
    rejected: bool
    attempts_used: int
    remaining_attempts: int
    note: Optional[str] = None