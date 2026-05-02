"""OpenAI-compatible chat completions provider."""
from __future__ import annotations

import json
import os
import re
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx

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


def _tool_schemas(tools: list[ToolSchema]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            },
        }
        for t in tools
    ]


def _parse_tool_args(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {"value": parsed}


class OpenAICompatibleProvider:
    name = "openai"
    supports_streaming = True

    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str,
        timeout_s: float,
        supports_tools: bool = True,
        is_paid: bool = True,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self.supports_tools = supports_tools
        self.is_paid = is_paid
        self.resolved_api_key = _resolve_env_var(api_key)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.resolved_api_key}",
            "Content-Type": "application/json",
        }

    def _messages(self, system: str, messages: list[Message]) -> list[dict[str, str]]:
        api_messages = [{"role": "system", "content": system}]
        api_messages.extend({"role": m.role, "content": m.content} for m in messages)
        return api_messages

    def _payload(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None,
        max_tokens: int,
        stream: bool = False,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": self._messages(system, messages),
            "max_tokens": max_tokens,
            "stream": stream,
        }
        if tools:
            payload["tools"] = _tool_schemas(tools)
            payload["tool_choice"] = "auto"
        return payload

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
        payload = self._payload(system, messages, tools, max_tokens)
        try:
            async with httpx.AsyncClient(timeout=timeout_s or self.timeout_s) as client:
                r = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
        except (httpx.RequestError, httpx.TimeoutException) as e:
            raise ProviderError(f"openai-compatible request failed: {e}", code="PROVIDER_UNAVAILABLE") from e
        if r.status_code >= 500:
            raise ProviderError(f"openai-compatible {r.status_code}: {r.text[:200]}", code="PROVIDER_UNAVAILABLE")
        if r.status_code >= 400:
            raise ProviderError(f"openai-compatible {r.status_code}: {r.text[:200]}", code="PROVIDER_BAD_REQUEST")

        try:
            data = r.json()
        except ValueError as e:
            raise ProviderError("openai-compatible returned non-JSON response", code="PROVIDER_UNAVAILABLE") from e
        message = ((data.get("choices") or [{}])[0].get("message") or {})
        tool_calls = [
            {
                "id": tc.get("id", ""),
                "name": ((tc.get("function") or {}).get("name") or ""),
                "args": _parse_tool_args((tc.get("function") or {}).get("arguments")),
            }
            for tc in message.get("tool_calls") or []
        ]
        if tool_calls:
            return ToolCallReply(tool_calls=tool_calls, provider=self.name)
        return TextReply(text=message.get("content") or "", provider=self.name)

    async def stream_generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float | None = None,
    ) -> AsyncIterator[StreamEvent]:
        payload = self._payload(system, messages, tools, max_tokens, stream=True)
        yield StreamStart(provider=self.name)

        tool_calls: dict[int, dict[str, Any]] = {}
        try:
            async with httpx.AsyncClient(timeout=timeout_s or self.timeout_s) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                ) as r:
                    if r.status_code >= 500:
                        text = await r.aread()
                        raise ProviderError(
                            f"openai-compatible {r.status_code}: {text.decode('utf-8', errors='replace')[:200]}",
                            code="PROVIDER_UNAVAILABLE",
                        )
                    if r.status_code >= 400:
                        text = await r.aread()
                        raise ProviderError(
                            f"openai-compatible {r.status_code}: {text.decode('utf-8', errors='replace')[:200]}",
                            code="PROVIDER_BAD_REQUEST",
                        )
                    async for line in r.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        raw = line[len("data: "):]
                        if raw == "[DONE]":
                            break
                        data = json.loads(raw)
                        delta = ((data.get("choices") or [{}])[0].get("delta") or {})
                        if content := delta.get("content"):
                            yield StreamDelta(text=content)
                        for tc in delta.get("tool_calls") or []:
                            idx = int(tc.get("index", 0))
                            acc = tool_calls.setdefault(idx, {"id": "", "name": "", "arguments": ""})
                            if tc.get("id"):
                                acc["id"] = tc["id"]
                            function = tc.get("function") or {}
                            if function.get("name"):
                                acc["name"] = function["name"]
                            if function.get("arguments"):
                                acc["arguments"] += function["arguments"]
        except json.JSONDecodeError as e:
            raise ProviderError("openai-compatible returned invalid stream JSON", code="PROVIDER_UNAVAILABLE") from e
        except (httpx.RequestError, httpx.TimeoutException) as e:
            raise ProviderError(f"openai-compatible stream failed: {e}", code="PROVIDER_UNAVAILABLE") from e

        parsed_tool_calls = [
            {"id": tc["id"], "name": tc["name"], "args": _parse_tool_args(tc["arguments"])}
            for _, tc in sorted(tool_calls.items())
        ]
        if parsed_tool_calls:
            yield StreamToolCalls(tool_calls=parsed_tool_calls)
        yield StreamEnd(tool_calls=parsed_tool_calls)

    async def health(self) -> ProviderHealth:
        start = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=min(self.timeout_s, 3.0)) as client:
                r = await client.get(f"{self.base_url}/models", headers=self._headers())
            ok = r.status_code == 200
            return ProviderHealth(
                name=self.name,
                healthy=ok,
                last_error=None if ok else f"HTTP {r.status_code}",
                latency_ms=(time.monotonic() - start) * 1000,
            )
        except Exception as e:  # health check intentionally swallows all errors
            return ProviderHealth(
                name=self.name,
                healthy=False,
                last_error=str(e)[:200],
                latency_ms=(time.monotonic() - start) * 1000,
            )
