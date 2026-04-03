import pytest

from app.core.constants import VIS_ALWAYS_VISIBLE, VIS_VISIBLE_AFTER_MEDIUM_IQ, build_task_key
from app.models.domain import UserState
from app.services.task_evaluators import evaluate_task, is_task_visible


def test_always_visible_rule_returns_true() -> None:
    assert is_task_visible(VIS_ALWAYS_VISIBLE, None, "any::task")


def test_conditional_visibility_rule_uses_unlocked_tasks() -> None:
    user = UserState(user_id="u1", email="user@example.com")
    hidden_task_key = build_task_key("iq_test", "second_chance_iq_test")

    assert is_task_visible(VIS_VISIBLE_AFTER_MEDIUM_IQ, user, hidden_task_key) is False

    user.unlocked_task_keys.add(hidden_task_key)
    assert is_task_visible(VIS_VISIBLE_AFTER_MEDIUM_IQ, user, hidden_task_key) is True


def test_iq_rule_requires_score() -> None:
    user = UserState(user_id="u1", email="user@example.com")

    with pytest.raises(ValueError, match="score"):
        evaluate_task("iq_main", {}, user, "iq_test", "iq_test")


def test_iq_rule_passes_only_above_75() -> None:
    user = UserState(user_id="u1", email="user@example.com")

    passed = evaluate_task("iq_main", {"score": 80}, user, "iq_test", "iq_test")
    failed = evaluate_task("iq_main", {"score": 75}, user, "iq_test", "iq_test")

    assert passed.passed is True
    assert failed.passed is False


def test_interview_rule_requires_decision() -> None:
    user = UserState(user_id="u1", email="user@example.com")

    with pytest.raises(ValueError, match="decision"):
        evaluate_task("interview_decision", {}, user, "interview", "perform_interview")


def test_interview_rule_passes_only_with_passed_interview() -> None:
    user = UserState(user_id="u1", email="user@example.com")

    passed = evaluate_task(
        "interview_decision",
        {"decision": "passed_interview"},
        user,
        "interview",
        "perform_interview",
    )
    failed = evaluate_task(
        "interview_decision",
        {"decision": "failed_interview"},
        user,
        "interview",
        "perform_interview",
    )

    assert passed.passed is True
    assert failed.passed is False