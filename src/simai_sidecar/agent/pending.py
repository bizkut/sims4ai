"""In-process registry for tool round-trips.

Keyed by request_id. Park before sending tool_calls to the game;
resume when /v1/tools/result arrives.
"""
from __future__ import annotations

from typing import Any

from .state import AgentState


class PendingRegistry:
    def __init__(self) -> None:
        self._by_id: dict[str, AgentState] = {}

    def park(self, state: AgentState) -> None:
        self._by_id[state.request_id] = state

    def is_pending(self, request_id: str) -> bool:
        return request_id in self._by_id

    def resume(self, request_id: str, results: dict[str, Any]) -> AgentState:
        state = self._by_id.pop(request_id)
        return state.model_copy(update={"tool_results": dict(results)})

    def clear(self) -> None:
        self._by_id.clear()
