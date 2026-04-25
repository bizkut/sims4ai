"""Memory provider interface and types."""
from __future__ import annotations

from typing import Any, Literal, Protocol, runtime_checkable

from pydantic import BaseModel

MemKey = tuple[str, str, str]   # (player_id, save_id, sim_id)
ResetScope = Literal["session", "sim", "save", "all"]


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Memory(BaseModel):
    text: str
    score: float = 0.0
    metadata: dict[str, Any] = {}


@runtime_checkable
class MemoryProvider(Protocol):
    name: str

    async def add(self, key: MemKey, turns: list[Turn], metadata: dict[str, Any] | None = None) -> None: ...

    async def search(self, key: MemKey, query: str, k: int = 5) -> list[Memory]: ...

    async def reset(self, key: MemKey, scope: ResetScope = "session") -> None: ...
