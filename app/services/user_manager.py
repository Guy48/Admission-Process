from datetime import timezone

from app.models.domain import AuditEvent, UserState
from app.storage.in_memory_store import InMemoryStore


class UserManager:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def create_user(self, email: str) -> UserState:
        user_id = self._store.next_user_id()
        user = UserState(user_id=user_id, email=email)

        user.audit_log.append(
            AuditEvent(
                timestamp=user.created_at,
                event_type="user_created",
                message=f"User created with email '{email}'",
                details={"email": email},
            )
        )

        self._store.save_user(user)
        return user

    def get_user(self, user_id: str) -> UserState | None:
        return self._store.get_user(user_id)

    def save_user(self, user_state: UserState) -> None:
        self._store.save_user(user_state)

    def list_users(self) -> list[UserState]:
        return self._store.list_users()

    def count_users(self) -> int:
        return self._store.count_users()

    def count_users_by_status(self) -> dict[str, int]:
        return self._store.count_users_by_status()