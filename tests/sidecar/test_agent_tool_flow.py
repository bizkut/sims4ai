from unittest.mock import AsyncMock

import pytest

from simai_sidecar.agent.graph import resume_graph, run_until_pause
from simai_sidecar.agent.pending import PendingRegistry
from simai_sidecar.agent.state import AgentState, Scope
from simai_sidecar.llm.base import TextReply, ToolCallReply
from simai_sidecar.memory.none import NoneMemoryProvider


@pytest.mark.asyncio
async def test_no_tool_path_returns_reply_directly():
    chain = AsyncMock()
    chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="anthropic"))
    state = AgentState(
        request_id="r1",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={},
        player_message="hi",
    )
    pending = PendingRegistry()
    out = await run_until_pause(state, chain=chain, memory=NoneMemoryProvider(), pending=pending)
    assert out.final_reply == "*waves*"
    assert out.pending_tool_calls == []
    assert pending.is_pending("r1") is False


@pytest.mark.asyncio
async def test_tool_path_pauses_and_resumes():
    chain = AsyncMock()
    calls = {"n": 0}

    async def _gen(system, messages, tools=None, max_tokens=512):
        _ = system, messages, tools, max_tokens
        calls["n"] += 1
        if calls["n"] == 1:
            return ToolCallReply(
                tool_calls=[{"id": "t1", "name": "get_needs", "args": {}}],
                provider="anthropic",
            )
        return TextReply(text="*hides because hungry*", provider="anthropic")

    chain.generate = _gen
    state = AgentState(
        request_id="r1",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={},
        player_message="how are you",
    )
    pending = PendingRegistry()
    paused = await run_until_pause(state, chain=chain, memory=NoneMemoryProvider(), pending=pending)
    assert paused.final_reply is None
    assert paused.pending_tool_calls and paused.pending_tool_calls[0].name == "get_needs"
    assert pending.is_pending("r1") is True

    resumed = await resume_graph(
        request_id="r1",
        results={"t1": {"Hunger": 10}},
        chain=chain,
        memory=NoneMemoryProvider(),
        pending=pending,
    )
    assert resumed.final_reply == "*hides because hungry*"
    assert pending.is_pending("r1") is False


@pytest.mark.asyncio
async def test_observe_level_does_not_bind_tools():
    chain = AsyncMock()
    captured_kwargs = {}

    async def _gen(system, messages, tools=None, max_tokens=512):
        _ = system, messages, max_tokens
        captured_kwargs["tools"] = tools
        return TextReply(text="*nods*", provider="anthropic")

    chain.generate = _gen
    state = AgentState(
        request_id="r1",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="observe",
        sim_context={},
        player_message="hi",
    )
    pending = PendingRegistry()
    out = await run_until_pause(state, chain=chain, memory=NoneMemoryProvider(), pending=pending)
    assert out.final_reply == "*nods*"
    bound = captured_kwargs["tools"] or []
    names = {t.name for t in bound}
    # observe binds read tools but not propose/queue/cancel
    assert "get_needs" in names
    assert "propose_action" not in names
    assert "queue_interaction" not in names
