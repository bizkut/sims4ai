"""Tracks recent player actions to gate agent overrides for `lock_window_s`."""
from __future__ import annotations

import time
from collections.abc import Hashable


class PlayerActionLock:
    def __init__(self, window_s: float) -> None:
        self.window_s = window_s
        self._last: dict[Hashable, float] = {}

    def record_player_action(self, key: Hashable) -> None:
        self._last[key] = time.monotonic()

    def is_locked(self, key: Hashable) -> bool:
        ts = self._last.get(key)
        if ts is None:
            return False
        return (time.monotonic() - ts) < self.window_s
