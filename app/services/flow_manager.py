from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.core.constants import STATUS_ACCEPTED, STATUS_IN_PROGRESS, STATUS_REJECTED, build_task_key
from app.models.domain import (
    AuditEvent,
    FlowDefinition,
    StepDefinition,
    TaskDefinition,
    TaskExecutionResult,
    TaskState,
    UserState,
)
from app.models.schemas import CurrentPositionResponse, FlowResponse, StepSchema, TaskSchema
from app.services.task_evaluators import evaluate_task, is_task_visible


@dataclass
class _CurrentTaskContext:
    step: StepDefinition
    task: TaskDefinition
    task_key: str
    task_state: Optional[TaskState]
    start_at: datetime
    deadline_at: Optional[datetime]
    attempts_used: int
    remaining_attempts: int


class FlowManager:
    def __init__(self, flow_definition: FlowDefinition) -> None:
        self._flow = flow_definition

    @property
    def flow_definition(self) -> FlowDefinition:
        return self._flow

    def _record_event(
        self,
        user_state: UserState,
        event_type: str,
        message: str,
        step_name: str | None = None,
        task_name: str | None = None,
        details: dict | None = None,
        timestamp: datetime | None = None,
    ) -> None:
        user_state.audit_log.append(
            AuditEvent(
                timestamp=timestamp or datetime.now(timezone.utc),
                event_type=event_type,
                message=message,
                step_name=step_name,
                task_name=task_name,
                details=details or {},
            )
        )

    def _deadline_at(self, start_at: datetime, task: TaskDefinition) -> Optional[datetime]:
        if task.time_limit_seconds is None:
            return None
        return start_at + timedelta(seconds=task.time_limit_seconds)

    def _find_current_task_context(self, user_state: UserState) -> Optional[_CurrentTaskContext]:
        last_completion_at = user_state.created_at

        for step in self._flow.steps:
            for task in step.tasks:
                task_key = build_task_key(step.name, task.name)
                if not is_task_visible(task.visibility_rule, user_state, task_key):
                    continue

                task_state = user_state.task_states.get(task_key)

                if task_state and task_state.completed:
                    if task_state.completed_at is not None:
                        last_completion_at = task_state.completed_at
                    continue

                attempts_used = task_state.attempts_used if task_state else 0
                remaining_attempts = max(task.max_attempts - attempts_used, 0)

                return _CurrentTaskContext(
                    step=step,
                    task=task,
                    task_key=task_key,
                    task_state=task_state,
                    start_at=last_completion_at,
                    deadline_at=self._deadline_at(last_completion_at, task),
                    attempts_used=attempts_used,
                    remaining_attempts=remaining_attempts,
                )

        return None

    def _is_step_completed(self, user_state: UserState, step: StepDefinition) -> bool:
        for task in step.tasks:
            task_key = build_task_key(step.name, task.name)
            if not is_task_visible(task.visibility_rule, user_state, task_key):
                continue
            task_state = user_state.task_states.get(task_key)
            if not task_state or not task_state.completed:
                return False
        return True

    def _is_flow_completed(self, user_state: UserState) -> bool:
        return self._find_current_task_context(user_state) is None

    def sync_user_state(self, user_state: UserState) -> bool:
        if user_state.status != STATUS_IN_PROGRESS:
            return False

        current = self._find_current_task_context(user_state)
        now = datetime.now(timezone.utc)

        if current is None:
            user_state.status = STATUS_ACCEPTED
            user_state.accepted_at = now
            self._record_event(
                user_state=user_state,
                event_type="user_accepted",
                message="User accepted",
                details={"reason": "flow_completed"},
                timestamp=now,
            )
            return True

        if current.deadline_at is not None and now > current.deadline_at:
            user_state.status = STATUS_REJECTED
            user_state.rejected_at = now
            self._record_event(
                user_state=user_state,
                event_type="user_rejected",
                message="User rejected",
                step_name=current.step.name,
                task_name=current.task.name,
                details={
                    "reason": "time_limit_expired",
                    "deadline_at": current.deadline_at.isoformat(),
                    "start_at": current.start_at.isoformat(),
                },
                timestamp=now,
            )
            return True

        if current.attempts_used >= current.task.max_attempts:
            user_state.status = STATUS_REJECTED
            user_state.rejected_at = now
            self._record_event(
                user_state=user_state,
                event_type="user_rejected",
                message="User rejected",
                step_name=current.step.name,
                task_name=current.task.name,
                details={
                    "reason": "attempts_exhausted",
                    "attempts_used": current.attempts_used,
                    "max_attempts": current.task.max_attempts,
                },
                timestamp=now,
            )
            return True

        return False

    def _build_flow_snapshot(self, user_state: UserState | None = None) -> FlowResponse:
        resolved_steps: list[StepSchema] = []
        visible_steps_count = 0
        last_completion_at = user_state.created_at if user_state is not None else None
        flow_blocked = False

        for step_index, step in enumerate(self._flow.steps, start=1):
            tasks: list[TaskSchema] = []
            step_visible = False
            step_completed = True

            for task_index, task in enumerate(step.tasks, start=1):
                task_key = build_task_key(step.name, task.name)
                visible = is_task_visible(task.visibility_rule, user_state, task_key)

                task_state = user_state.task_states.get(task_key) if user_state else None
                completed = bool(task_state and task_state.completed)
                passed = task_state.passed if task_state else None
                attempts_used = task_state.attempts_used if task_state else 0
                remaining_attempts = max(task.max_attempts - attempts_used, 0)

                deadline_at = None
                if (
                    user_state is not None
                    and visible
                    and not flow_blocked
                    and task.time_limit_seconds is not None
                    and last_completion_at is not None
                ):
                    deadline_at = self._deadline_at(last_completion_at, task)

                if visible:
                    step_visible = True

                if completed:
                    if task_state and task_state.completed_at is not None:
                        last_completion_at = task_state.completed_at
                else:
                    if visible:
                        step_completed = False
                        flow_blocked = True

                tasks.append(
                    TaskSchema(
                        index=task_index,
                        name=task.name,
                        display_name=task.display_name,
                        pass_rule=task.pass_rule,
                        visibility_rule=task.visibility_rule,
                        visible=visible,
                        completed=completed,
                        passed=passed,
                        max_attempts=task.max_attempts,
                        attempts_used=attempts_used,
                        remaining_attempts=remaining_attempts,
                        time_limit_seconds=task.time_limit_seconds,
                        deadline_at=deadline_at,
                    )
                )

            if step_visible:
                visible_steps_count += 1
            else:
                step_completed = False

            resolved_steps.append(
                StepSchema(
                    index=step_index,
                    name=step.name,
                    display_name=step.display_name,
                    visible=step_visible,
                    completed=step_completed,
                    tasks=tasks,
                )
            )

        return FlowResponse(
            version=self._flow.version,
            total_steps=len(self._flow.steps),
            visible_steps=visible_steps_count,
            resolved_for_user_id=user_state.user_id if user_state else None,
            steps=resolved_steps,
        )

    def resolve_flow(self, user_state: UserState | None = None) -> FlowResponse:
        if user_state is not None:
            self.sync_user_state(user_state)
        return self._build_flow_snapshot(user_state)

    def get_current_position(self, user_state: UserState) -> CurrentPositionResponse:
        self.sync_user_state(user_state)
        resolved = self._build_flow_snapshot(user_state)
        current = self._find_current_task_context(user_state) if user_state.status == STATUS_IN_PROGRESS else None

        completed_steps = 0
        for step in resolved.steps:
            visible_tasks = [task for task in step.tasks if task.visible]
            if visible_tasks and all(task.completed for task in visible_tasks):
                completed_steps += 1

        if current is None:
            return CurrentPositionResponse(
                user_id=user_state.user_id,
                email=user_state.email,
                status=user_state.status,
                total_steps=resolved.total_steps,
                completed_steps=completed_steps,
            )

        return CurrentPositionResponse(
            user_id=user_state.user_id,
            email=user_state.email,
            status=user_state.status,
            total_steps=resolved.total_steps,
            completed_steps=completed_steps,
            current_step_index=self._flow.steps.index(current.step) + 1,
            current_task_index=current.step.tasks.index(current.task) + 1,
            current_step_name=current.step.name,
            current_task_name=current.task.name,
            current_task_max_attempts=current.task.max_attempts,
            current_task_attempts_used=current.attempts_used,
            current_task_remaining_attempts=current.remaining_attempts,
            current_task_time_limit_seconds=current.task.time_limit_seconds,
            current_task_deadline_at=current.deadline_at,
        )

    def complete_task(
        self,
        user_state: UserState,
        step_name: str,
        task_name: str,
        task_payload: dict,
    ) -> TaskExecutionResult:
        self.sync_user_state(user_state)

        if user_state.status == STATUS_REJECTED:
            raise ValueError("User is already rejected")
        if user_state.status == STATUS_ACCEPTED:
            raise ValueError("User is already accepted")

        current = self._find_current_task_context(user_state)
        if current is None:
            raise ValueError("The user has already completed the flow")

        requested_step = self._flow.get_step(step_name)
        if requested_step.name != current.step.name:
            raise ValueError(f"The next step is '{current.step.display_name}'")

        requested_task = requested_step.get_task(task_name)
        if requested_task.name != current.task.name:
            raise ValueError(f"The next task is '{current.task.display_name}'")

        now = datetime.now(timezone.utc)

        if current.deadline_at is not None and now > current.deadline_at:
            user_state.status = STATUS_REJECTED
            user_state.rejected_at = now
            self._record_event(
                user_state=user_state,
                event_type="user_rejected",
                message="User rejected",
                step_name=current.step.name,
                task_name=current.task.name,
                details={
                    "reason": "time_limit_expired",
                    "deadline_at": current.deadline_at.isoformat(),
                    "start_at": current.start_at.isoformat(),
                },
                timestamp=now,
            )
            raise ValueError(
                f"The time limit for '{current.task.display_name}' has expired"
            )

        task_state = user_state.task_states.setdefault(current.task_key, TaskState())

        evaluation = evaluate_task(
            rule_name=current.task.pass_rule,
            task_payload=task_payload,
            user_state=user_state,
            step_name=current.step.name,
            task_name=current.task.name,
        )

        task_state.attempts_used += 1
        task_state.last_attempt_at = now
        task_state.last_payload = dict(task_payload or {})
        task_state.passed = evaluation.passed
        task_state.completed = evaluation.passed
        task_state.note = evaluation.note
        if evaluation.passed:
            task_state.completed_at = now

        current_attempts_used = task_state.attempts_used
        remaining_attempts = max(current.task.max_attempts - current_attempts_used, 0)

        self._record_event(
            user_state=user_state,
            event_type="task_attempt",
            message=(
                f"Task '{current.task.display_name}' "
                f"{'passed' if evaluation.passed else 'failed'}"
            ),
            step_name=current.step.name,
            task_name=current.task.name,
            details={
                "payload": dict(task_payload or {}),
                "passed": evaluation.passed,
                "attempts_used": current_attempts_used,
                "remaining_attempts": remaining_attempts,
                "max_attempts": current.task.max_attempts,
                "time_limit_seconds": current.task.time_limit_seconds,
                **(evaluation.details or {}),
            },
            timestamp=now,
        )

        if evaluation.passed:
            if self._is_step_completed(user_state, current.step):
                self._record_event(
                    user_state=user_state,
                    event_type="step_completed",
                    message=f"Step '{current.step.display_name}' completed",
                    step_name=current.step.name,
                    details={"step_name": current.step.name},
                    timestamp=now,
                )

            if self._is_flow_completed(user_state):
                user_state.status = STATUS_ACCEPTED
                user_state.accepted_at = now
                self._record_event(
                    user_state=user_state,
                    event_type="user_accepted",
                    message="User accepted",
                    details={"reason": "flow_completed"},
                    timestamp=now,
                )
            else:
                user_state.status = STATUS_IN_PROGRESS
        else:
            if current_attempts_used >= current.task.max_attempts:
                user_state.status = STATUS_REJECTED
                user_state.rejected_at = now
                self._record_event(
                    user_state=user_state,
                    event_type="user_rejected",
                    message="User rejected",
                    step_name=current.step.name,
                    task_name=current.task.name,
                    details={
                        "reason": "attempts_exhausted",
                        "attempts_used": current_attempts_used,
                        "max_attempts": current.task.max_attempts,
                    },
                    timestamp=now,
                )
            else:
                user_state.status = STATUS_IN_PROGRESS

        return TaskExecutionResult(
            user_id=user_state.user_id,
            step_name=current.step.name,
            task_name=current.task.name,
            task_key=current.task_key,
            passed=evaluation.passed,
            rejected=user_state.status == STATUS_REJECTED,
            attempts_used=current_attempts_used,
            remaining_attempts=remaining_attempts,
            note=evaluation.note,
        )