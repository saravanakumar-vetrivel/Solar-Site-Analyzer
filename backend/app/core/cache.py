import time
from typing import Any, Optional


class TTLCache:
    """Lightweight in-memory TTL cache for expensive aggregation queries."""

    def __init__(self, default_ttl: int = 120):
        self.default_ttl = default_ttl
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        item = self._store.get(key)
        if not item:
            return None
        expires_at, value = item
        if time.time() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        expires_at = time.time() + (ttl if ttl is not None else self.default_ttl)
        self._store[key] = (expires_at, value)

    def invalidate_all(self) -> None:
        self._store.clear()


stats_cache = TTLCache(default_ttl=120)
