"""LLMProvider interface, message types, capability declarations."""
from __future__ import annotations

from typing import Any, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["user", "assistant", "system", "tool"]
    content: str


class TextReply(BaseModel):
    kind: Literal["text"] = "text"
    text: str
    provider: str


class ToolCallReply(BaseModel):
    kind: Literal["tool_calls"] = "tool_calls"
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    provider: str


AssistantMessage = TextReply | ToolCallReply


class ToolSchema(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]   # JSONSchema


class ProviderHealth(BaseModel):
    name: str
    healthy: bool
    last_error: str | None = None
    latency_ms: float | None = None


@runtime_checkable
class LLMProvider(Protocol):
    name: str
    supports_tools: bool
    supports_streaming: bool
    is_paid: bool = False

    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float = 20.0,
    ) -> AssistantMessage: ...

    async def health(self) -> ProviderHealth: ...
