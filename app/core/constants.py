from typing import Optional

STATUS_IN_PROGRESS = "in_progress"
STATUS_ACCEPTED = "accepted"
STATUS_REJECTED = "rejected"

FLOW_VERSION = "1.0"

DEFAULT_TASK_TIME_LIMIT_SECONDS: Optional[int] = None
DEFAULT_TASK_MAX_ATTEMPTS = 1

RULE_ALWAYS_PASS = "always_pass"
RULE_IQ_MAIN = "iq_main"
RULE_INTERVIEW_DECISION = "interview_decision"

VIS_ALWAYS_VISIBLE = "always_visible"
VIS_VISIBLE_AFTER_MEDIUM_IQ = "visible_after_medium_iq"


def normalize_name(value: str) -> str:
    return "_".join(value.strip().lower().split())


def build_task_key(step_name: str, task_name: str) -> str:
    return f"{normalize_name(step_name)}::{normalize_name(task_name)}"