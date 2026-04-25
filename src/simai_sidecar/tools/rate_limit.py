"""Sliding-window rate limiter keyed by (player, save, sim)."""
from __future__ import annotations

import time
from collections import deque
from collections.abc import Hashable


class RateLimiter:
    def __init__(self, rate_per_min: int, window_s: float = 60.0) -> None:
        self.rate_per_min = rate_per_min
        self.window_s = window_s
        self._events: dict[Hashable, deque[float]] = {}

    def allow(self, key: Hashable) -> bool:
        if self.rate_per_min <= 0:
            return True
        now = time.monotonic()
        bucket = self._events.setdefault(key, deque())
        cutoff = now - self.window_s
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.rate_per_min:
            return False
        bucket.append(now)
        return True
