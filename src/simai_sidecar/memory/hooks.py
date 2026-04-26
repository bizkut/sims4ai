"""Recall + consolidate helpers used by the agent graph (and stub /v1/chat in Phase 4)."""
from __future__ import annotations

import logging

from .base import MemKey, Memory, MemoryProvider, Turn

log = logging.getLogger(__name__)

HOUSEHOLD_SIM_ID = "__household__"


async def recall(
    provider: MemoryProvider,
    scope: MemKey,
    query: str,
    k: int = 5,
    share_household: bool = False,
) -> list[Memory]:
    private_memories: list[Memory] = []
    try:
        private_memories = await provider.search(scope, query=query, k=k)
    except Exception as e:
        log.warning("memory recall (private) failed: %s", e)

    if not share_household:
        return private_memories[:k]

    player_id, save_id, _sim_id = scope
    household_scope = (player_id, save_id, HOUSEHOLD_SIM_ID)
    household_memories: list[Memory] = []
    try:
        household_memories = await provider.search(household_scope, query=query, k=k)
    except Exception as e:
        log.warning("memory recall (household) failed: %s", e)

    # Merge, dedupe by text, sort by score descending, top-k
    seen: set[str] = set()
    merged: list[Memory] = []
    for m in (*private_memories, *household_memories):
        if m.text not in seen:
            seen.add(m.text)
            merged.append(m)
    merged.sort(key=lambda m: m.score, reverse=True)
    return merged[:k]


async def consolidate(
    provider: MemoryProvider,
    scope: MemKey,
    player_msg: str | None,
    assistant_reply: str,
    share_household: bool = False,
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
        log.warning("memory consolidate (private) failed: %s", e)

    if share_household:
        player_id, save_id, _ = scope
        household_scope = (player_id, save_id, HOUSEHOLD_SIM_ID)
        try:
            await provider.add(household_scope, turns)
        except Exception as e:
            log.warning("memory consolidate (household) failed: %s", e)


def format_memories_for_prompt(memories: list[Memory]) -> str:
    if not memories:
        return ""
    lines = ["", "=== YOUR MEMORIES ==="]
    for m in memories:
        lines.append(f"- {m.text}")
    return "\n".join(lines)
