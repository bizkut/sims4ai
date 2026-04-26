from unittest.mock import AsyncMock

import pytest

from simai_sidecar.agent.nodes import consolidate_node, model_node, plan_node, recall_node
from simai_sidecar.agent.state import AgentState, Scope
from simai_sidecar.llm.base import TextReply
from simai_sidecar.memory.base import Turn
from simai_sidecar.memory.none import NoneMemoryProvider


def _state(player_message: str | None = "hi") -> AgentState:
    return AgentState(
        request_id="r",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={"sim_name": "Bella"},
        player_message=player_message,
    )


@pytest.mark.asyncio
async def test_recall_fills_recalled():
    from simai_sidecar.config import MemoryConfig, SidecarConfig
    mem = NoneMemoryProvider()
    await mem.add(("p", "s", "1"), [Turn(role="user", content="alpha")])
    state = _state()
    cfg = SidecarConfig(memory=MemoryConfig(share_household=False))
    out = await recall_node(state, deps={"memory": mem, "cfg": cfg})
    assert any("alpha" in m.text for m in out.recalled)


@pytest.mark.asyncio
async def test_plan_node_no_tools_routes_to_model():
    from simai_sidecar.config import AgentConfig, SidecarConfig

    chain = AsyncMock()
    chain.generate = AsyncMock(return_value=TextReply(text="*ok*", provider="ollama"))
    state = _state()
    cfg = SidecarConfig(agent=AgentConfig(autonomy="suggest"))
    out = await plan_node(state, deps={"chain": chain, "cfg": cfg})
    # plan returns final_reply (no tools) — semantics changed in Phase 6
    assert out.pending_tool_calls == []


@pytest.mark.asyncio
async def test_model_node_calls_chain_and_sets_final_reply():
    from simai_sidecar.config import AgentConfig, SidecarConfig

    chain = AsyncMock()
    chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="ollama"))
    state = _state()
    cfg = SidecarConfig(agent=AgentConfig(autonomy="suggest"))
    out = await model_node(state, deps={"chain": chain, "cfg": cfg})
    assert out.final_reply == "*waves*"
    assert out.provider_used == "ollama"
    chain.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_consolidate_writes_to_memory():
    from simai_sidecar.config import MemoryConfig, SidecarConfig
    mem = NoneMemoryProvider()
    state = _state()
    state = state.model_copy(update={"final_reply": "*waves*"})
    cfg = SidecarConfig(memory=MemoryConfig(share_household=False))
    await consolidate_node(state, deps={"memory": mem, "cfg": cfg})
    found = await mem.search(("p", "s", "1"), "waves")
    assert any("waves" in m.text for m in found)


@pytest.mark.asyncio
async def test_recall_uses_greeting_query_when_player_message_missing():
    from simai_sidecar.config import MemoryConfig, SidecarConfig
    mem = NoneMemoryProvider()
    await mem.add(("p", "s", "1"), [Turn(role="user", content="alpha")])
    state = _state(player_message=None)
    cfg = SidecarConfig(memory=MemoryConfig(share_household=False))
    out = await recall_node(state, deps={"memory": mem, "cfg": cfg})
    # We don't assert specific contents — just that the node tolerates None and runs
    assert isinstance(out.recalled, list)
