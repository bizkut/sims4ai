"""LangGraph state machine with tool round-trip.

Topology (Phase 6):
    recall ──► plan ──┬──► tools ──► (HTTP 200 to caller; resume later)
                      └──► consolidate ──► END
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from ..llm.base import LLMProvider
from ..memory.base import MemoryProvider
from .nodes import consolidate_node, plan_node, recall_node, tools_node
from .pending import PendingRegistry
from .state import AgentState


def _wrap(node: Any, deps: dict[str, Any]) -> Any:
    async def _runner(state: AgentState) -> AgentState:
        res = await node(state, deps)
        return res if isinstance(res, AgentState) else AgentState.model_validate(res)
    return _runner


def _route_after_plan(state: AgentState) -> str:
    return "tools" if state.pending_tool_calls else "consolidate"


def _build(deps: dict[str, Any], *, entry: str) -> Any:
    g = StateGraph(AgentState)
    g.add_node("recall", _wrap(recall_node, deps))
    g.add_node("plan", _wrap(plan_node, deps))
    g.add_node("tools", _wrap(tools_node, deps))
    g.add_node("consolidate", _wrap(consolidate_node, deps))
    g.set_entry_point(entry)
    if entry == "recall":
        g.add_edge("recall", "plan")
    g.add_conditional_edges("plan", _route_after_plan, {"tools": "tools", "consolidate": "consolidate"})
    g.add_edge("tools", END)
    g.add_edge("consolidate", END)
    return g.compile()


async def run_until_pause(
    state: AgentState,
    *,
    chain: LLMProvider | Any,
    memory: MemoryProvider,
    pending: PendingRegistry,
    cfg: Any | None = None,
) -> AgentState:
    """Run the graph from `recall` until either consolidate completes or `tools` parks."""
    if cfg is None:
        from ..config import AgentConfig, SidecarConfig
        cfg = SidecarConfig(agent=AgentConfig(autonomy=state.autonomy))
    deps = {"chain": chain, "memory": memory, "pending": pending, "cfg": cfg}
    compiled = _build(deps, entry="recall")
    result = await compiled.ainvoke(state)
    return result if isinstance(result, AgentState) else AgentState.model_validate(result)


async def resume_graph(
    request_id: str,
    results: dict[str, Any],
    *,
    chain: LLMProvider | Any,
    memory: MemoryProvider,
    pending: PendingRegistry,
    cfg: Any | None = None,
) -> AgentState:
    """Resume a parked state with tool results. Loops back through `plan`."""
    state = pending.resume(request_id, results)
    if cfg is None:
        from ..config import AgentConfig, SidecarConfig
        cfg = SidecarConfig(agent=AgentConfig(autonomy=state.autonomy))
    deps = {"chain": chain, "memory": memory, "pending": pending, "cfg": cfg}
    compiled = _build(deps, entry="plan")
    result = await compiled.ainvoke(state)
    return result if isinstance(result, AgentState) else AgentState.model_validate(result)


# Phase-5 compatibility: `run_graph` still works (no tools).
async def run_graph(state: AgentState, *, chain: Any, memory: MemoryProvider) -> AgentState:
    pending = PendingRegistry()
    return await run_until_pause(state, chain=chain, memory=memory, pending=pending)


def build_graph() -> Any:
    # Returned for the smoke test in Phase 5; real callers use run_until_pause.
    return _build({"chain": None, "memory": None, "pending": PendingRegistry(), "cfg": None}, entry="recall")
