from __future__ import annotations

import itertools
import threading

from app.models.domain import UserState


class InMemoryStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._counter = itertools.count(1)
        self._users: dict[str, UserState] = {}

    def next_user_id(self) -> str:
        with self._lock:
            return f"user_{next(self._counter)}"

    def save_user(self, user_state: UserState) -> None:
        with self._lock:
            self._users[user_state.user_id] = user_state

    def get_user(self, user_id: str) -> UserState | None:
        with self._lock:
            return self._users.get(user_id)

    def list_users(self) -> list[UserState]:
        with self._lock:
            return list(self._users.values())

    def count_users(self) -> int:
        with self._lock:
            return len(self._users)

    def count_users_by_status(self) -> dict[str, int]:
        with self._lock:
            counts = {
                "accepted": 0,
                "rejected": 0,
                "in_progress": 0,
            }
            for user in self._users.values():
                if user.status in counts:
                    counts[user.status] += 1
            return counts