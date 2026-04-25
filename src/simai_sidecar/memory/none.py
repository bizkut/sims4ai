"""Session-only in-memory provider — equivalent to v0.1 behavior."""
from __future__ import annotations

from typing import Any

from .base import MemKey, Memory, ResetScope, Turn


class NoneMemoryProvider:
    name = "none"

    def __init__(self, max_per_key: int = 100) -> None:
        self._store: dict[MemKey, list[str]] = {}
        self._max = max_per_key

    async def add(self, key: MemKey, turns: list[Turn], metadata: dict[str, Any] | None = None) -> None:
        _ = metadata
        bucket = self._store.setdefault(key, [])
        for t in turns:
            bucket.append(f"{t.role}: {t.content}")
        # Trim FIFO
        if len(bucket) > self._max:
            del bucket[: len(bucket) - self._max]

    async def search(self, key: MemKey, query: str, k: int = 5) -> list[Memory]:
        bucket = self._store.get(key, [])
        # Naive substring match for the `none` provider — no embeddings.
        q = query.lower()
        matches = [Memory(text=item, score=1.0 if q in item.lower() else 0.1) for item in bucket]
        matches.sort(key=lambda m: m.score, reverse=True)
        return matches[:k]

    async def reset(self, key: MemKey, scope: ResetScope = "session") -> None:
        if scope == "all":
            self._store.clear()
            return
        player, save, sim = key
        for k in list(self._store):
            kp, ks, ksm = k
            if scope == "save":
                if (player == "*" or kp == player) and ks == save:
                    self._store.pop(k, None)
            else:  # session or sim
                if (player == "*" or kp == player) and ks == save and ksm == sim:
                    self._store.pop(k, None)
