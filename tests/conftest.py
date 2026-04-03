import pytest
from fastapi.testclient import TestClient

from app.api import dependencies as deps
from app.core.flow_definition import build_flow_definition
from app.main import app
from app.services.flow_manager import FlowManager
from app.services.user_manager import UserManager
from app.storage.in_memory_store import InMemoryStore


@pytest.fixture(autouse=True)
def reset_state():
    """
    Reset the in-memory store and services before each test.
    This guarantees test isolation.
    """
    deps._store = InMemoryStore()
    deps._user_manager = UserManager(deps._store)
    deps._flow_manager = FlowManager(build_flow_definition())


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def create_user(client: TestClient):
    def _create(email: str = "test@example.com") -> str:
        response = client.post("/users", json={"email": email})
        assert response.status_code == 201
        return response.json()["user_id"]

    return _create