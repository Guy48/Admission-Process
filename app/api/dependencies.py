from app.core.flow_definition import build_flow_definition
from app.services.flow_manager import FlowManager
from app.services.user_manager import UserManager
from app.storage.in_memory_store import InMemoryStore

_store = InMemoryStore()
_user_manager = UserManager(_store)
_flow_manager = FlowManager(build_flow_definition())


def get_user_manager() -> UserManager:
    return _user_manager


def get_flow_manager() -> FlowManager:
    return _flow_manager