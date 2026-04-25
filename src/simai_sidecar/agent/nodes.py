"""LangGraph node functions. Each takes (state, deps) → state.

`deps` is a small dict carrying runtime collaborators (chain, memory) so nodes
stay pure-ish and easy to test. The graph wrapper passes them in via partial().
"""
from __future__ import annotations

import logging
from typing import Any

from ..llm.base import Message
from ..memory.base import MemoryProvider
from ..memory.hooks import consolidate, recall
from .prompts import build_system_prompt
from .state import AgentState

log = logging.getLogger(__name__)


async def recall_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    memory: MemoryProvider = deps["memory"]
    query = state.player_message or "greet the player"
    mems = await recall(memory, state.scope.as_key(), query=query, k=5)
    return state.model_copy(update={"recalled": mems})


async def plan_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Decide whether to call tools or go straight to the model.

    In Phase 5 there are no tools — pass through. Phase 6 fills this in.
    """
    _ = deps
    return state


async def model_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    chain = deps["chain"]
    system = build_system_prompt(state.recalled, state.sim_context)
    messages: list[Message] = []
    if state.player_message:
        messages.append(Message(role="user", content=state.player_message))
    else:
        messages.append(Message(role="user", content="(player just opened the chat — greet them)"))
    reply = await chain.generate(system=system, messages=messages)
    text = getattr(reply, "text", "")
    provider = getattr(reply, "provider", "unknown")
    return state.model_copy(update={"final_reply": text, "provider_used": provider})


async def consolidate_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    memory: MemoryProvider = deps["memory"]
    if state.final_reply:
        await consolidate(
            memory,
            state.scope.as_key(),
            player_msg=state.player_message,
            assistant_reply=state.final_reply,
        )
    return state
