"""Build and run the LangGraph state machine.

Phase 5 builds the linear graph: recall → plan → model → consolidate → END.
Phase 6 introduces a `tools` node and a conditional edge from `plan`.
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from ..llm.base import LLMProvider
from ..memory.base import MemoryProvider
from .nodes import consolidate_node, model_node, plan_node, recall_node
from .state import AgentState


def _wrap(node, deps: dict[str, Any]):
    async def _runner(state: AgentState) -> AgentState:
        return await node(state, deps)
    return _runner


def build_graph():
    g = StateGraph(AgentState)
    # Nodes accept deps via a closure when run; here we register placeholders so the
    # graph topology compiles. run_graph() rebuilds with real deps each invocation.
    async def _noop(state: AgentState) -> AgentState:
        return state
    g.add_node("recall", _noop)
    g.add_node("plan", _noop)
    g.add_node("model", _noop)
    g.add_node("consolidate", _noop)

    g.set_entry_point("recall")
    g.add_edge("recall", "plan")
    g.add_edge("plan", "model")
    g.add_edge("model", "consolidate")
    g.add_edge("consolidate", END)
    return g.compile()


async def run_graph(
    state: AgentState,
    *,
    chain: LLMProvider | Any,
    memory: MemoryProvider,
) -> AgentState:
    """Execute the graph for a single request.

    We rebuild a fresh StateGraph per call so node closures can capture deps.
    LangGraph compile-time is cheap; this keeps node functions pure.
    """
    deps = {"chain": chain, "memory": memory}

    g = StateGraph(AgentState)
    g.add_node("recall", _wrap(recall_node, deps))
    g.add_node("plan", _wrap(plan_node, deps))
    g.add_node("model", _wrap(model_node, deps))
    g.add_node("consolidate", _wrap(consolidate_node, deps))
    g.set_entry_point("recall")
    g.add_edge("recall", "plan")
    g.add_edge("plan", "model")
    g.add_edge("model", "consolidate")
    g.add_edge("consolidate", END)

    compiled = g.compile()
    result = await compiled.ainvoke(state)
    if isinstance(result, AgentState):
        return result
    return AgentState.model_validate(result)
