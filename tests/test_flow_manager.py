from datetime import datetime, timedelta, timezone

import pytest

from app.core.constants import STATUS_ACCEPTED, STATUS_IN_PROGRESS, STATUS_REJECTED, RULE_IQ_MAIN
from app.core.flow_definition import build_flow_definition
from app.models.domain import FlowDefinition, StepDefinition, TaskDefinition, TaskState, UserState
from app.services.flow_manager import FlowManager


def make_default_manager() -> FlowManager:
    return FlowManager(build_flow_definition())


def test_initial_position_starts_at_first_step() -> None:
    manager = make_default_manager()
    user = UserState(user_id="u1", email="user@example.com")

    current = manager.get_current_position(user)
    flow = manager.resolve_flow(user)

    assert current.status == STATUS_IN_PROGRESS
    assert current.current_step_name == "personal_details_form"
    assert current.current_task_name == "submit_personal_details"

    assert flow.steps[0].tasks[0].max_attempts == 1
    assert flow.steps[0].tasks[0].attempts_used == 0
    assert flow.steps[0].tasks[0].remaining_attempts == 1
    assert flow.steps[0].tasks[0].time_limit_seconds is None


def test_complete_flow_in_order_accepts_user() -> None:
    manager = make_default_manager()
    user = UserState(user_id="u1", email="user@example.com")

    manager.complete_task(user, "personal_details_form", "submit_personal_details", {})
    manager.complete_task(user, "iq_test", "iq_test", {"score": 80})
    manager.complete_task(user, "interview", "schedule_interview", {"interview_date": "2026-04-03"})
    manager.complete_task(
        user,
        "interview",
        "perform_interview",
        {"interview_date": "2026-04-03", "interviewer_id": "i1", "decision": "passed_interview"},
    )
    manager.complete_task(user, "sign_contract", "upload_identification_document", {"passport_number": "X123"})       
    manager.complete_task(user, "sign_contract", "sign_contract", {})
    manager.complete_task(user, "payment", "payment", {"payment_id": "p1"})
    manager.complete_task(user, "join_slack", "join_slack", {"email": "user@example.com"})

    assert user.status == STATUS_ACCEPTED
    assert manager.get_current_position(user).current_step_name is None
    assert manager.get_current_position(user).current_task_name is None


def test_cannot_skip_ahead_of_next_step() -> None:
    manager = make_default_manager()
    user = UserState(user_id="u1", email="user@example.com")

    with pytest.raises(ValueError, match="Personal Details Form"):
        manager.complete_task(user, "iq_test", "iq_test", {"score": 80})


def test_interview_requires_decision_parameter() -> None:
    manager = make_default_manager()
    user = UserState(user_id="u1", email="user@example.com")

    manager.complete_task(user, "personal_details_form", "submit_personal_details", {})
    manager.complete_task(user, "iq_test", "iq_test", {"score": 80})
    manager.complete_task(user, "interview", "schedule_interview", {"interview_date": "2026-04-03"})

    with pytest.raises(ValueError, match="decision"):
        manager.complete_task(user, "interview", "perform_interview", {"interview_date": "2026-04-03"})


def test_attempt_limit_rejects_user_after_max_attempts() -> None:
    flow = FlowDefinition(
        version="1.0",
        steps=[
            StepDefinition(
                name="personal_details_form",
                display_name="Personal Details Form",
                tasks=[
                    TaskDefinition(
                        name="submit_personal_details",
                        display_name="Submit Personal Details",
                        pass_rule="always_pass",
                    )
                ],
            ),
            StepDefinition(
                name="iq_test",
                display_name="IQ Test",
                tasks=[
                    TaskDefinition(
                        name="iq_test",
                        display_name="IQ Test",
                        pass_rule=RULE_IQ_MAIN,
                        max_attempts=2,
                    )
                ],
            ),
        ],
    )
    manager = FlowManager(flow)
    user = UserState(user_id="u1", email="user@example.com")

    manager.complete_task(user, "personal_details_form", "submit_personal_details", {})
    first = manager.complete_task(user, "iq_test", "iq_test", {"score": 50})

    assert first.passed is False
    assert first.rejected is False
    assert user.status == STATUS_IN_PROGRESS
    assert manager.get_current_position(user).current_task_attempts_used == 1
    assert manager.get_current_position(user).current_task_remaining_attempts == 1

    second = manager.complete_task(user, "iq_test", "iq_test", {"score": 50})

    assert second.passed is False
    assert second.rejected is True
    assert user.status == STATUS_REJECTED


def test_time_limit_expiry_rejects_user() -> None:
    now = datetime.now(timezone.utc)

    flow = FlowDefinition(
        version="1.0",
        steps=[
            StepDefinition(
                name="step_1",
                display_name="Step 1",
                tasks=[
                    TaskDefinition(
                        name="task_1",
                        display_name="Task 1",
                        pass_rule="always_pass",
                    )
                ],
            ),
            StepDefinition(
                name="step_2",
                display_name="Step 2",
                tasks=[
                    TaskDefinition(
                        name="task_2",
                        display_name="Task 2",
                        pass_rule="always_pass",
                        time_limit_seconds=60,
                    )
                ],
            ),
        ],
    )
    manager = FlowManager(flow)
    user = UserState(user_id="u1", email="user@example.com")

    user.task_states["step_1::task_1"] = TaskState(
        completed=True,
        passed=True,
        completed_at=now - timedelta(hours=2),
        last_attempt_at=now - timedelta(hours=2),
    )

    manager.sync_user_state(user)

    assert user.status == STATUS_REJECTED
    assert user.rejected_at is not None