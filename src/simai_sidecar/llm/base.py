"""LLMProvider interface, message types, capability declarations."""
from __future__ import annotations

from collections.abc import AsyncIterator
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


class StreamStart(BaseModel):
    type: Literal["start"] = "start"
    provider: str


class StreamDelta(BaseModel):
    type: Literal["delta"] = "delta"
    text: str


class StreamToolCalls(BaseModel):
    type: Literal["tool_calls"] = "tool_calls"
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class StreamEnd(BaseModel):
    type: Literal["end"] = "end"
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


StreamEvent = StreamStart | StreamDelta | StreamToolCalls | StreamEnd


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

    async def probe_capabilities(self) -> None: ...

    def stream_generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float = 20.0,
    ) -> AsyncIterator[StreamEvent]: ...


async def fallback_stream_from_generate(
    provider: LLMProvider,
    system: str,
    messages: list[Message],
    tools: list[ToolSchema] | None = None,
    max_tokens: int = 512,
    timeout_s: float = 20.0,
) -> AsyncIterator[StreamEvent]:
    """For providers that don't support streaming: emit start → delta(full) → end as a single chunk."""
    yield StreamStart(provider=provider.name)
    reply = await provider.generate(
        system, messages, tools=tools, max_tokens=max_tokens, timeout_s=timeout_s
    )
    if reply.kind == "text":
        yield StreamDelta(text=reply.text)
        yield StreamEnd(tool_calls=[])
    else:
        yield StreamToolCalls(tool_calls=reply.tool_calls)
        yield StreamEnd(tool_calls=reply.tool_calls)
