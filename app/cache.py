"""In-memory cache with a time limit, used in front of the TMDB calls."""

import threading
import time
from typing import Any, Optional


class TTLCache:
    def __init__(self, ttl: int = 900, max_entries: int = 2000):
        self._ttl = ttl
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at < time.time():
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            if len(self._store) >= self._max_entries:
                self._make_room()
            self._store[key] = (time.time() + self._ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def _make_room(self) -> None:
        """Drop the expired entries, and if that was not enough the oldest one."""
        now = time.time()
        for key in [k for k, (expires_at, _) in self._store.items() if expires_at < now]:
            del self._store[key]
        if len(self._store) >= self._max_entries:
            del self._store[min(self._store, key=lambda k: self._store[k][0])]
