from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field

StatusFilter = Literal["accepted", "rejected", "in_progress"]


class CreateUserRequest(BaseModel):
    email: EmailStr


class CreateUserResponse(BaseModel):
    user_id: str
    email: str


class CompleteTaskRequest(BaseModel):
    step_name: str
    task_name: str
    user_id: str
    task_payload: Dict[str, Any] = Field(
        default_factory=dict,
        json_schema_extra={
            "example": {
                "__INSTRUCTIONS__": "Replace this with the task data (e.g., for IQ Test use {'score': 85}, for Interview use {'decision': 'passed_interview'})."
            }
        }
    )


class CompleteTaskResponse(BaseModel):
    user_id: str
    step_name: str
    task_name: str
    task_status: str
    task_passed: bool
    user_status: str
    attempts_used: int
    remaining_attempts: int
    current_step_name: Optional[str] = None
    current_task_name: Optional[str] = None
    current_task_max_attempts: Optional[int] = None
    current_task_attempts_used: Optional[int] = None
    current_task_remaining_attempts: Optional[int] = None
    current_task_time_limit_seconds: Optional[int] = None
    current_task_deadline_at: Optional[datetime] = None
    note: Optional[str] = None


class TaskSchema(BaseModel):
    index: int
    name: str
    display_name: str
    pass_rule: str
    visibility_rule: str
    visible: bool
    completed: bool = False
    passed: Optional[bool] = None
    max_attempts: int
    attempts_used: int
    remaining_attempts: int
    time_limit_seconds: Optional[int] = None
    deadline_at: Optional[datetime] = None


class StepSchema(BaseModel):
    index: int
    name: str
    display_name: str
    visible: bool
    completed: bool
    tasks: List[TaskSchema]


class FlowResponse(BaseModel):
    version: str
    total_steps: int
    visible_steps: Optional[int] = None
    resolved_for_user_id: Optional[str] = None
    steps: List[StepSchema]


class CurrentPositionResponse(BaseModel):
    user_id: str
    email: str
    status: str
    total_steps: int
    completed_steps: int
    current_step_index: Optional[int] = None
    current_task_index: Optional[int] = None
    current_step_name: Optional[str] = None
    current_task_name: Optional[str] = None
    current_task_max_attempts: Optional[int] = None
    current_task_attempts_used: Optional[int] = None
    current_task_remaining_attempts: Optional[int] = None
    current_task_time_limit_seconds: Optional[int] = None
    current_task_deadline_at: Optional[datetime] = None


class UserStatusResponse(CurrentPositionResponse):
    pass


class UserSummaryResponse(BaseModel):
    user_id: str
    email: str
    status: str
    total_steps: int
    completed_steps: int
    current_step_index: Optional[int] = None
    current_task_index: Optional[int] = None
    current_step_name: Optional[str] = None
    current_task_name: Optional[str] = None
    current_task_max_attempts: Optional[int] = None
    current_task_attempts_used: Optional[int] = None
    current_task_remaining_attempts: Optional[int] = None
    current_task_time_limit_seconds: Optional[int] = None
    current_task_deadline_at: Optional[datetime] = None


class UsersListResponse(BaseModel):
    total: int
    users: List[UserSummaryResponse]


class SystemStatsResponse(BaseModel):
    total_users: int
    accepted: int
    rejected: int
    in_progress: int


class TimelineEventResponse(BaseModel):
    timestamp: datetime
    event_type: str
    message: str
    step_name: Optional[str] = None
    task_name: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)


class TimelineResponse(BaseModel):
    user_id: str
    email: str
    status: str
    events: List[TimelineEventResponse]