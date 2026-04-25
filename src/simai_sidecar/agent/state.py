"""AgentState — Pydantic model passed through the LangGraph nodes."""
from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from ..config import AutonomyLevel
from ..memory.base import Memory, Turn


class Scope(BaseModel):
    player_id: str
    save_id: str
    sim_id: str

    def as_key(self) -> tuple[str, str, str]:
        return (self.player_id, self.save_id, self.sim_id)


class AuditEntry(BaseModel):
    tool: str
    args: dict[str, Any]
    result: Any
    level: AutonomyLevel
    ts: float = 0.0


class ToolCall(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    name: str
    args: dict[str, Any] = Field(default_factory=dict)


class AgentState(BaseModel):
    request_id: str
    scope: Scope
    autonomy: AutonomyLevel
    sim_context: dict[str, Any]
    player_message: str | None
    history: list[Turn] = Field(default_factory=list)
    recalled: list[Memory] = Field(default_factory=list)
    pending_tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_results: dict[str, Any] = Field(default_factory=dict)
    final_reply: str | None = None
    provider_used: str | None = None
    audit: list[AuditEntry] = Field(default_factory=list)
