from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_flow_manager, get_user_manager
from app.models.domain import UserState
from app.models.schemas import (
    CompleteTaskRequest,
    CompleteTaskResponse,
    CreateUserRequest,
    CreateUserResponse,
    CurrentPositionResponse,
    FlowResponse,
    SystemStatsResponse,
    TimelineEventResponse,
    TimelineResponse,
    UserStatusResponse,
    UserSummaryResponse,
    UsersListResponse,
)
from app.services.flow_manager import FlowManager
from app.services.user_manager import UserManager

router = APIRouter()
StatusFilter = Literal["accepted", "rejected", "in_progress"]


def _get_user_or_404(user_manager: UserManager, user_id: str) -> UserState:
    user_state = user_manager.get_user(user_id)
    if user_state is None:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found")
    return user_state


def _to_user_summary(user_state: UserState, current: CurrentPositionResponse) -> UserSummaryResponse:
    return UserSummaryResponse(
        user_id=user_state.user_id,
        email=user_state.email,
        status=user_state.status,
        total_steps=current.total_steps,
        completed_steps=current.completed_steps,
        current_step_index=current.current_step_index,
        current_task_index=current.current_task_index,
        current_step_name=current.current_step_name,
        current_task_name=current.current_task_name,
        current_task_max_attempts=current.current_task_max_attempts,
        current_task_attempts_used=current.current_task_attempts_used,
        current_task_remaining_attempts=current.current_task_remaining_attempts,
        current_task_time_limit_seconds=current.current_task_time_limit_seconds,
        current_task_deadline_at=current.current_task_deadline_at,
    )


@router.post("/users", response_model=CreateUserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: CreateUserRequest,
    user_manager: UserManager = Depends(get_user_manager),
) -> CreateUserResponse:
    user = user_manager.create_user(payload.email)
    return CreateUserResponse(user_id=user.user_id, email=user.email)


@router.get("/flow", response_model=FlowResponse)
def get_flow(
    user_id: str | None = Query(default=None),
    user_manager: UserManager = Depends(get_user_manager),
    flow_manager: FlowManager = Depends(get_flow_manager),
) -> FlowResponse:
    if user_id is None:
        return flow_manager.resolve_flow()

    user_state = _get_user_or_404(user_manager, user_id)
    return flow_manager.resolve_flow(user_state)


@router.get("/users/{user_id}/current", response_model=CurrentPositionResponse)
def get_current_step(
    user_id: str,
    user_manager: UserManager = Depends(get_user_manager),
    flow_manager: FlowManager = Depends(get_flow_manager),
) -> CurrentPositionResponse:
    user_state = _get_user_or_404(user_manager, user_id)
    return flow_manager.get_current_position(user_state)


@router.put("/tasks/complete", response_model=CompleteTaskResponse)
def complete_task(
    payload: CompleteTaskRequest,
    user_manager: UserManager = Depends(get_user_manager),
    flow_manager: FlowManager = Depends(get_flow_manager),
) -> CompleteTaskResponse:
    user_state = _get_user_or_404(user_manager, payload.user_id)

    try:
        execution = flow_manager.complete_task(
            user_state=user_state,
            step_name=payload.step_name,
            task_name=payload.task_name,
            task_payload=payload.task_payload,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        message = str(exc)
        if "already completed" in message.lower() or "already accepted" in message.lower() or "already rejected" in message.lower():
            raise HTTPException(status_code=409, detail=message) from exc
        raise HTTPException(status_code=400, detail=message) from exc

    current_position = flow_manager.get_current_position(user_state)

    return CompleteTaskResponse(
        user_id=user_state.user_id,
        step_name=execution.step_name,
        task_name=execution.task_name,
        task_status="passed" if execution.passed else "failed",
        task_passed=execution.passed,
        user_status=user_state.status,
        attempts_used=execution.attempts_used,
        remaining_attempts=execution.remaining_attempts,
        current_step_name=current_position.current_step_name,
        current_task_name=current_position.current_task_name,
        current_task_max_attempts=current_position.current_task_max_attempts,
        current_task_attempts_used=current_position.current_task_attempts_used,
        current_task_remaining_attempts=current_position.current_task_remaining_attempts,
        current_task_time_limit_seconds=current_position.current_task_time_limit_seconds,
        current_task_deadline_at=current_position.current_task_deadline_at,
        note=execution.note,
    )


@router.get("/users/{user_id}/status", response_model=UserStatusResponse)
def get_user_status(
    user_id: str,
    user_manager: UserManager = Depends(get_user_manager),
    flow_manager: FlowManager = Depends(get_flow_manager),
) -> UserStatusResponse:
    user_state = _get_user_or_404(user_manager, user_id)
    return UserStatusResponse(**flow_manager.get_current_position(user_state).model_dump())


@router.get("/users", response_model=UsersListResponse)
def get_all_users(
    status: StatusFilter | None = Query(default=None),
    user_manager: UserManager = Depends(get_user_manager),
    flow_manager: FlowManager = Depends(get_flow_manager),
) -> UsersListResponse:
    users = sorted(user_manager.list_users(), key=lambda user: (user.created_at, user.user_id))

    items: list[UserSummaryResponse] = []
    for user in users:
        current = flow_manager.get_current_position(user)
        summary = _to_user_summary(user, current)
        if status is not None and summary.status != status:
            continue
        items.append(summary)

    return UsersListResponse(total=len(items), users=items)


@router.get("/stats", response_model=SystemStatsResponse)
def get_stats(
    user_manager: UserManager = Depends(get_user_manager),
    flow_manager: FlowManager = Depends(get_flow_manager),
) -> SystemStatsResponse:
    users = user_manager.list_users()
    for user in users:
        flow_manager.sync_user_state(user)

    counts = user_manager.count_users_by_status()
    return SystemStatsResponse(
        total_users=user_manager.count_users(),
        accepted=counts["accepted"],
        rejected=counts["rejected"],
        in_progress=counts["in_progress"],
    )


@router.get("/users/{user_id}/timeline", response_model=TimelineResponse)
def get_user_timeline(
    user_id: str,
    user_manager: UserManager = Depends(get_user_manager),
    flow_manager: FlowManager = Depends(get_flow_manager),
) -> TimelineResponse:
    user_state = _get_user_or_404(user_manager, user_id)
    flow_manager.sync_user_state(user_state)

    events = sorted(user_state.audit_log, key=lambda event: event.timestamp)
    return TimelineResponse(
        user_id=user_state.user_id,
        email=user_state.email,
        status=user_state.status,
        events=[
            TimelineEventResponse(
                timestamp=event.timestamp,
                event_type=event.event_type,
                message=event.message,
                step_name=event.step_name,
                task_name=event.task_name,
                details=event.details,
            )
            for event in events
        ],
    )