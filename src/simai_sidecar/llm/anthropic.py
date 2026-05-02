"""Anthropic provider — uses the official anthropic SDK."""
from __future__ import annotations

import os
import re
import time
from collections.abc import AsyncIterator
from typing import Any

import anthropic
from anthropic import APIError, APIStatusError

from ..errors import ProviderError
from .base import (
    AssistantMessage,
    Message,
    ProviderHealth,
    StreamDelta,
    StreamEnd,
    StreamEvent,
    StreamStart,
    StreamToolCalls,
    TextReply,
    ToolCallReply,
    ToolSchema,
)

_ENV_REF = re.compile(r"\$\{([A-Z0-9_]+)\}")


def _resolve_env_var(value: str) -> str:
    m = _ENV_REF.fullmatch(value.strip())
    if not m:
        return value
    var = m.group(1)
    resolved = os.environ.get(var)
    if not resolved:
        raise ProviderError(
            f"environment variable {var} is not set",
            code="CONFIG_ERROR",
            hint=f"export {var}=... or paste the literal key in sidecar.toml",
        )
    return resolved


class AnthropicProvider:
    name = "anthropic"
    supports_tools = True
    supports_streaming = True
    is_paid = True

    def __init__(self, model: str, api_key: str, timeout_s: float) -> None:
        self.model = model
        self.timeout_s = timeout_s
        self.resolved_api_key = _resolve_env_var(api_key)
        self._client: anthropic.AsyncAnthropic = anthropic.AsyncAnthropic(
            api_key=self.resolved_api_key, timeout=timeout_s
        )

    async def probe_capabilities(self) -> None:
        return None

    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float | None = None,
    ) -> AssistantMessage:
        _ = timeout_s
        api_messages = [{"role": m.role, "content": m.content} for m in messages if m.role in ("user", "assistant")]
        kwargs: dict[str, Any] = {
            "model": self.model,
            "system": system,
            "messages": api_messages,
            "max_tokens": max_tokens,
        }
        if tools:
            kwargs["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in tools
            ]
        try:
            resp = await self._client.messages.create(**kwargs)
        except APIStatusError as e:
            raise ProviderError(
                f"anthropic {e.response.status_code}: {e}",
                code="PROVIDER_UNAVAILABLE" if e.response.status_code >= 500 else "PROVIDER_BAD_REQUEST",
            ) from e
        except APIError as e:
            raise ProviderError(f"anthropic api error: {e}", code="PROVIDER_UNAVAILABLE") from e

        text = ""
        tool_calls: list[dict[str, Any]] = []
        for block in resp.content or []:
            btype = getattr(block, "type", None)
            if btype == "text":
                text += block.text
            elif btype == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "args": dict(block.input or {}),
                })
        if tool_calls:
            return ToolCallReply(tool_calls=tool_calls, provider=self.name)
        return TextReply(text=text, provider=self.name)

    async def stream_generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float | None = None,
    ) -> AsyncIterator[StreamEvent]:
        _ = timeout_s
        api_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in ("user", "assistant")
        ]
        kwargs: dict[str, Any] = {
            "model": self.model,
            "system": system,
            "messages": api_messages,
            "max_tokens": max_tokens,
        }
        if tools:
            kwargs["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in tools
            ]
        yield StreamStart(provider=self.name)

        text_acc = ""
        tool_calls_acc: list[dict[str, Any]] = []
        try:
            async with self._client.messages.stream(**kwargs) as stream:
                async for event in stream:
                    et = getattr(event, "type", "")
                    if et == "content_block_delta":
                        delta = getattr(event, "delta", None)
                        delta_type = getattr(delta, "type", "")
                        if delta_type == "text_delta":
                            text = getattr(delta, "text", "")
                            text_acc += text
                            yield StreamDelta(text=text)
                final = await stream.get_final_message()
                for block in final.content or []:
                    if getattr(block, "type", None) == "tool_use":
                        tool_calls_acc.append({
                            "id": getattr(block, "id", ""),
                            "name": getattr(block, "name", ""),
                            "args": dict(getattr(block, "input", {}) or {}),
                        })
        except APIStatusError as e:
            raise ProviderError(
                f"anthropic {e.response.status_code}: {e}",
                code="PROVIDER_UNAVAILABLE" if e.response.status_code >= 500 else "PROVIDER_BAD_REQUEST",
            ) from e
        except APIError as e:
            raise ProviderError(f"anthropic api error: {e}", code="PROVIDER_UNAVAILABLE") from e

        _ = text_acc
        if tool_calls_acc:
            yield StreamToolCalls(tool_calls=tool_calls_acc)
        yield StreamEnd(tool_calls=tool_calls_acc)

    async def health(self) -> ProviderHealth:
        start = time.monotonic()
        try:
            await self._client.messages.create(
                model=self.model,
                system="ping",
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1,
            )
            return ProviderHealth(
                name=self.name,
                healthy=True,
                latency_ms=(time.monotonic() - start) * 1000,
            )
        except Exception as e:  # health check intentionally swallows all errors
            return ProviderHealth(
                name=self.name,
                healthy=False,
                last_error=str(e)[:200],
                latency_ms=(time.monotonic() - start) * 1000,
            )
