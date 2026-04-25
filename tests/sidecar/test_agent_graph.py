from unittest.mock import AsyncMock

import pytest

from simai_sidecar.agent.graph import build_graph, run_graph
from simai_sidecar.agent.state import AgentState, Scope
from simai_sidecar.llm.base import TextReply
from simai_sidecar.memory.base import Turn
from simai_sidecar.memory.none import NoneMemoryProvider


@pytest.mark.asyncio
async def test_build_graph_returns_compiled_graph():
    g = build_graph()
    # Smoke test — compile is enough; we just need to know it doesn't throw.
    assert g is not None


@pytest.mark.asyncio
async def test_run_graph_end_to_end_no_tools():
    chain = AsyncMock()
    chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="ollama"))
    mem = NoneMemoryProvider()
    state = AgentState(
        request_id="r",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={"sim_name": "Bella"},
        player_message="hi",
    )
    out = await run_graph(state, chain=chain, memory=mem)
    assert out.final_reply == "*waves*"
    assert out.provider_used == "ollama"
    # Memory got written
    found = await mem.search(("p", "s", "1"), "waves")
    assert any("waves" in m.text for m in found)


@pytest.mark.asyncio
async def test_run_graph_recalls_before_model():
    chain = AsyncMock()
    captured_systems = []

    async def _gen(system, messages, tools=None, max_tokens=512):
        _ = messages, tools, max_tokens
        captured_systems.append(system)
        return TextReply(text="*ok*", provider="ollama")

    chain.generate = _gen
    mem = NoneMemoryProvider()
    await mem.add(("p", "s", "1"), [Turn(role="user", content="ladder removed")])

    state = AgentState(
        request_id="r",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={},
        player_message="ladder?",
    )
    await run_graph(state, chain=chain, memory=mem)
    assert any("ladder removed" in s for s in captured_systems)
