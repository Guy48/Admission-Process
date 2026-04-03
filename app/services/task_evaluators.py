from typing import Any, Dict

from app.core.constants import (
    RULE_ALWAYS_PASS,
    RULE_INTERVIEW_DECISION,
    RULE_IQ_MAIN,
    VIS_ALWAYS_VISIBLE,
    VIS_VISIBLE_AFTER_MEDIUM_IQ,
)
from app.models.domain import EvaluationResult, UserState


def is_task_visible(rule_name: str, user_state: UserState | None, task_key: str) -> bool:
    if rule_name == VIS_ALWAYS_VISIBLE:
        return True

    if rule_name == VIS_VISIBLE_AFTER_MEDIUM_IQ:
        if user_state is None:
            return False
        return task_key in user_state.unlocked_task_keys

    raise ValueError(f"Unknown visibility rule: {rule_name}")


def evaluate_task(
    rule_name: str,
    task_payload: Dict[str, Any],
    user_state: UserState,
    step_name: str,
    task_name: str,
) -> EvaluationResult:
    payload = task_payload or {}

    if rule_name == RULE_ALWAYS_PASS:
        return EvaluationResult(passed=True, note="Task completed successfully")

    if rule_name == RULE_IQ_MAIN:
        if "score" not in payload:
            raise ValueError("IQ Test payload must include a numeric 'score'")

        score = payload.get("score")
        if not isinstance(score, (int, float)):
            raise ValueError("IQ Test payload must include a numeric 'score'")

        if score > 75:
            return EvaluationResult(
                passed=True,
                note=f"IQ score {score} passed",
                details={"score": score},
            )

        return EvaluationResult(
            passed=False,
            note=f"IQ score {score} rejected",
            details={"score": score},
        )

    if rule_name == RULE_INTERVIEW_DECISION:
        if "decision" not in payload:
            raise ValueError("Interview payload must include a 'decision' value")

        decision = str(payload.get("decision", "")).strip()
        if decision == "passed_interview":
            return EvaluationResult(
                passed=True,
                note="Interview passed",
                details={"decision": decision},
            )

        return EvaluationResult(
            passed=False,
            note=f"Interview decision '{decision}' rejected",
            details={"decision": decision},
        )

    raise ValueError(f"Unknown pass rule: {rule_name}")