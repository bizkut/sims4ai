"""LangGraph node functions. Each takes (state, deps) → state."""
from __future__ import annotations

import logging
from typing import Any

from ..config import SidecarConfig
from ..llm.base import Message, ToolCallReply
from ..memory.base import MemoryProvider
from ..memory.hooks import consolidate, recall
from ..tools.registry import bound_tools
from .prompts import build_system_prompt
from .state import AgentState, ToolCall

log = logging.getLogger(__name__)


async def recall_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    memory: MemoryProvider = deps["memory"]
    cfg: SidecarConfig = deps["cfg"]
    query = state.player_message or "greet the player"
    mems = await recall(
        memory,
        state.scope.as_key(),
        query=query,
        k=5,
        share_household=cfg.memory.share_household,
    )
    return state.model_copy(update={"recalled": mems})


async def plan_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Call the model with bound tools. Either returns a final reply or pending tool calls."""
    chain = deps["chain"]
    cfg: SidecarConfig = deps["cfg"]
    tools = bound_tools(state.autonomy, cfg.agent.blocked_tools)

    system = build_system_prompt(state.recalled, state.sim_context)

    messages: list[Message] = []
    if state.player_message:
        messages.append(Message(role="user", content=state.player_message))
    else:
        messages.append(Message(role="user", content="(player just opened the chat — greet them)"))

    if state.tool_results:
        rendered = "\n".join(f"{tid}: {result}" for tid, result in state.tool_results.items())
        messages.append(Message(role="user", content=f"[tool results]\n{rendered}"))

    reply = await chain.generate(
        system=system,
        messages=messages,
        tools=tools if state.autonomy != "off" else None,
    )

    if isinstance(reply, ToolCallReply):
        return state.model_copy(update={
            "pending_tool_calls": [
                ToolCall(id=tc.get("id", ""), name=tc["name"], args=tc.get("args", {}))
                for tc in reply.tool_calls
            ],
            "provider_used": reply.provider,
            # Clear tool_results so a subsequent loop iteration starts fresh
            "tool_results": {},
        })
    text = getattr(reply, "text", "")
    return state.model_copy(update={
        "final_reply": text,
        "provider_used": reply.provider,
        "pending_tool_calls": [],
    })


async def model_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Kept for backwards compatibility with Phase 5 tests; same as plan_node now."""
    return await plan_node(state, deps)


async def tools_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Park the state and surface the tool calls to the caller."""
    pending = deps["pending"]
    pending.park(state)
    return state


async def consolidate_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    memory: MemoryProvider = deps["memory"]
    cfg: SidecarConfig = deps["cfg"]
    if state.final_reply:
        await consolidate(
            memory,
            state.scope.as_key(),
            player_msg=state.player_message,
            assistant_reply=state.final_reply,
            share_household=cfg.memory.share_household,
        )
    return state
