"""Recall + consolidate helpers used by the agent graph (and stub /v1/chat in Phase 4)."""
from __future__ import annotations

import logging

from .base import MemKey, Memory, MemoryProvider, Turn

log = logging.getLogger(__name__)


async def recall(
    provider: MemoryProvider,
    scope: MemKey,
    query: str,
    k: int = 5,
) -> list[Memory]:
    try:
        return await provider.search(scope, query=query, k=k)
    except Exception as e:
        log.warning("memory recall failed: %s", e)
        return []


async def consolidate(
    provider: MemoryProvider,
    scope: MemKey,
    player_msg: str | None,
    assistant_reply: str,
) -> None:
    turns: list[Turn] = []
    if player_msg:
        turns.append(Turn(role="user", content=player_msg))
    if assistant_reply:
        turns.append(Turn(role="assistant", content=assistant_reply))
    if not turns:
        return
    try:
        await provider.add(scope, turns)
    except Exception as e:
        log.warning("memory consolidate failed: %s", e)


def format_memories_for_prompt(memories: list[Memory]) -> str:
    if not memories:
        return ""
    lines = ["", "=== YOUR MEMORIES ==="]
    for m in memories:
        lines.append(f"- {m.text}")
    return "\n".join(lines)
