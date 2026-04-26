"""Pending-state registry for tool round-trips.

Keyed by request_id. Park before sending tool_calls to the game;
resume when /v1/tools/result arrives.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from .state import AgentState


class PendingRegistry:
    """In-memory pending registry (used by tests)."""

    def __init__(self) -> None:
        self._by_id: dict[str, AgentState] = {}

    def park(self, state: AgentState) -> None:
        self._by_id[state.request_id] = state

    def is_pending(self, request_id: str) -> bool:
        return request_id in self._by_id

    def peek(self, request_id: str) -> AgentState:
        return self._by_id[request_id]

    def resume(self, request_id: str, results: dict[str, Any]) -> AgentState:
        state = self._by_id.pop(request_id)
        return state.model_copy(update={"tool_results": dict(results)})

    def clear(self) -> None:
        self._by_id.clear()


class SqlitePendingRegistry:
    """Disk-persistent pending registry. Survives sidecar restart."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False, isolation_level=None)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS pending ("
            "request_id TEXT PRIMARY KEY, "
            "state_json TEXT NOT NULL, "
            "parked_at REAL DEFAULT (strftime('%s','now'))"
            ")"
        )

    def park(self, state: AgentState) -> None:
        payload = state.model_dump_json()
        self._conn.execute(
            "INSERT OR REPLACE INTO pending (request_id, state_json) VALUES (?, ?)",
            (state.request_id, payload),
        )

    def is_pending(self, request_id: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM pending WHERE request_id = ?", (request_id,)
        ).fetchone()
        return row is not None

    def peek(self, request_id: str) -> AgentState:
        row = self._conn.execute(
            "SELECT state_json FROM pending WHERE request_id = ?", (request_id,)
        ).fetchone()
        if row is None:
            raise KeyError(request_id)
        return AgentState.model_validate_json(row[0])

    def resume(self, request_id: str, results: dict[str, Any]) -> AgentState:
        row = self._conn.execute(
            "SELECT state_json FROM pending WHERE request_id = ?", (request_id,)
        ).fetchone()
        if row is None:
            raise KeyError(request_id)
        self._conn.execute("DELETE FROM pending WHERE request_id = ?", (request_id,))
        state = AgentState.model_validate_json(row[0])
        return state.model_copy(update={"tool_results": dict(results)})

    def clear(self) -> None:
        self._conn.execute("DELETE FROM pending")

    def close(self) -> None:
        self._conn.close()
