import pytest
from fastapi.testclient import TestClient


def complete_happy_path(client: TestClient, user_id: str, email: str) -> None:
    steps = [
        ("personal_details_form", "submit_personal_details", {"first_name": "A", "last_name": "B", "email": email}),  
        ("iq_test", "iq_test", {"score": 80}),
        ("interview", "schedule_interview", {"interview_date": "2026-04-03"}),
        (
            "interview",
            "perform_interview",
            {"interview_date": "2026-04-03", "interviewer_id": "i1", "decision": "passed_interview"},
        ),
        ("sign_contract", "upload_identification_document", {"passport_number": "X123"}),
        ("sign_contract", "sign_contract", {}),
        ("payment", "payment", {"payment_id": "p1"}),
        ("join_slack", "join_slack", {"email": email}),
    ]

    for step_name, task_name, payload in steps:
        response = client.put(
            "/tasks/complete",
            json={
                "step_name": step_name,
                "task_name": task_name,
                "user_id": user_id,
                "task_payload": payload,
            },
        )
        assert response.status_code == 200, response.text


def test_create_user_and_email_validation(client: TestClient) -> None:
    response = client.post("/users", json={"email": "valid@example.com"})
    assert response.status_code == 201
    assert response.json()["email"] == "valid@example.com"

    invalid = client.post("/users", json={"email": "not-an-email"})
    assert invalid.status_code == 422
    body = invalid.json()
    assert "detail" in body
    assert "email" in body["detail"][0]["msg"].lower()


def test_flow_current_status_users_stats_and_timeline(client: TestClient, create_user) -> None:
    accepted_user_id = create_user("alice@example.com")
    rejected_user_id = create_user("bob@example.com")
    in_progress_user_id = create_user("carol@example.com")

    complete_happy_path(client, accepted_user_id, "alice@example.com")

    client.put(
        "/tasks/complete",
        json={
            "step_name": "personal_details_form",
            "task_name": "submit_personal_details",
            "user_id": rejected_user_id,
            "task_payload": {"email": "bob@example.com"},
        },
    )
    rejected_response = client.put(
        "/tasks/complete",
        json={
            "step_name": "iq_test",
            "task_name": "iq_test",
            "user_id": rejected_user_id,
            "task_payload": {"score": 50},
        },
    )
    assert rejected_response.status_code == 200
    assert rejected_response.json()["user_status"] == "rejected"

    flow_response = client.get("/flow", params={"user_id": in_progress_user_id})
    assert flow_response.status_code == 200
    flow = flow_response.json()
    first_task = flow["steps"][0]["tasks"][0]
    assert first_task["max_attempts"] == 1
    assert first_task["attempts_used"] == 0
    assert first_task["remaining_attempts"] == 1
    assert first_task["time_limit_seconds"] is None

    current_response = client.get(f"/users/{accepted_user_id}/current")
    assert current_response.status_code == 200
    current = current_response.json()
    assert current["status"] == "accepted"
    assert current["current_step_name"] is None
    assert current["current_task_name"] is None

    status_response = client.get(f"/users/{accepted_user_id}/status")
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "accepted"

    users_response = client.get("/users")
    assert users_response.status_code == 200
    users = users_response.json()
    assert users["total"] == 3
    assert len(users["users"]) == 3

    rejected_only = client.get("/users", params={"status": "rejected"})
    assert rejected_only.status_code == 200
    rejected_users = rejected_only.json()["users"]
    assert len(rejected_users) == 1
    assert rejected_users[0]["user_id"] == rejected_user_id
    assert rejected_users[0]["status"] == "rejected"

    stats_response = client.get("/stats")
    assert stats_response.status_code == 200
    stats = stats_response.json()
    assert stats["total_users"] == 3
    assert stats["accepted"] == 1
    assert stats["rejected"] == 1
    assert stats["in_progress"] == 1

    timeline_response = client.get(f"/users/{accepted_user_id}/timeline")
    assert timeline_response.status_code == 200
    timeline = timeline_response.json()
    assert timeline["user_id"] == accepted_user_id
    assert timeline["events"][0]["event_type"] == "user_created"
    timestamps = [event["timestamp"] for event in timeline["events"]]
    assert timestamps == sorted(timestamps)
    assert any(
        event["event_type"] == "task_attempt" and event["details"].get("score") == 80
        for event in timeline["events"]
    )

    in_progress_response = client.get(f"/users/{in_progress_user_id}/current")
    assert in_progress_response.status_code == 200
    assert in_progress_response.json()["status"] == "in_progress"