from app.core.constants import (
    FLOW_VERSION,
    RULE_ALWAYS_PASS,
    RULE_INTERVIEW_DECISION,
    RULE_IQ_MAIN,
    VIS_ALWAYS_VISIBLE,
)
from app.models.domain import FlowDefinition, StepDefinition, TaskDefinition


def build_flow_definition() -> FlowDefinition:
    return FlowDefinition(
        version=FLOW_VERSION,
        steps=[
            StepDefinition(
                name="personal_details_form",
                display_name="Personal Details Form",
                tasks=[
                    TaskDefinition(
                        name="submit_personal_details",
                        display_name="Submit Personal Details",
                        pass_rule=RULE_ALWAYS_PASS,
                        visibility_rule=VIS_ALWAYS_VISIBLE,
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
                        visibility_rule=VIS_ALWAYS_VISIBLE,
                    )
                ],
            ),
            StepDefinition(
                name="interview",
                display_name="Interview",
                tasks=[
                    TaskDefinition(
                        name="schedule_interview",
                        display_name="Schedule Interview",
                        pass_rule=RULE_ALWAYS_PASS,
                        visibility_rule=VIS_ALWAYS_VISIBLE,
                    ),
                    TaskDefinition(
                        name="perform_interview",
                        display_name="Perform Interview",
                        pass_rule=RULE_INTERVIEW_DECISION,
                        visibility_rule=VIS_ALWAYS_VISIBLE,
                    ),
                ],
            ),
            StepDefinition(
                name="sign_contract",
                display_name="Sign Contract",
                tasks=[
                    TaskDefinition(
                        name="upload_identification_document",
                        display_name="Upload Identification Document",
                        pass_rule=RULE_ALWAYS_PASS,
                        visibility_rule=VIS_ALWAYS_VISIBLE,
                    ),
                    TaskDefinition(
                        name="sign_contract",
                        display_name="Sign Contract",
                        pass_rule=RULE_ALWAYS_PASS,
                        visibility_rule=VIS_ALWAYS_VISIBLE,
                    ),
                ],
            ),
            StepDefinition(
                name="payment",
                display_name="Payment",
                tasks=[
                    TaskDefinition(
                        name="payment",
                        display_name="Payment",
                        pass_rule=RULE_ALWAYS_PASS,
                        visibility_rule=VIS_ALWAYS_VISIBLE,
                    )
                ],
            ),
            StepDefinition(
                name="join_slack",
                display_name="Join Slack",
                tasks=[
                    TaskDefinition(
                        name="join_slack",
                        display_name="Join Slack",
                        pass_rule=RULE_ALWAYS_PASS,
                        visibility_rule=VIS_ALWAYS_VISIBLE,
                    )
                ],
            ),
        ],
    )