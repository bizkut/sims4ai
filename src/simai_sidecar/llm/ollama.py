"""Ollama provider — talks to a local Ollama HTTP API."""
from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator

import httpx

from ..errors import ProviderError
from .base import (
    AssistantMessage,
    Message,
    ProviderHealth,
    StreamEvent,
    TextReply,
    ToolSchema,
)

log = logging.getLogger(__name__)

_TOOL_CAPABILITY_NAMES = {"tools", "tool_use", "completion-tools"}


class OllamaProvider:
    name = "ollama"
    supports_streaming = True
    is_paid = False

    def __init__(self, model: str, base_url: str, timeout_s: float) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self.supports_tools: bool = False
        self._probed: bool = False

    async def probe_capabilities(self) -> None:
        if self._probed:
            return
        self._probed = True
        try:
            async with httpx.AsyncClient(timeout=min(self.timeout_s, 3.0)) as client:
                r = await client.post(f"{self.base_url}/api/show", json={"model": self.model})
        except (httpx.RequestError, httpx.TimeoutException) as e:
            log.warning("ollama capability probe failed (network): %s", e)
            return
        if r.status_code != 200:
            log.info("ollama capability probe got HTTP %d", r.status_code)
            return
        try:
            payload = r.json()
        except ValueError:
            log.info("ollama capability probe: non-JSON response")
            return
        caps = payload.get("capabilities") or []
        cap_set = {str(c).lower() for c in caps}
        if cap_set & _TOOL_CAPABILITY_NAMES:
            self.supports_tools = True
            log.info("ollama model %s advertises tool support", self.model)

    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float | None = None,
    ) -> AssistantMessage:
        _ = tools  # Ollama tool-use not yet wired; capability negotiation in Phase 6
        ollama_messages = [{"role": "system", "content": system}]
        ollama_messages.extend({"role": m.role, "content": m.content} for m in messages)
        payload = {
            "model": self.model,
            "messages": ollama_messages,
            "stream": False,
            "options": {"num_predict": max_tokens},
        }
        try:
            async with httpx.AsyncClient(timeout=timeout_s or self.timeout_s) as client:
                r = await client.post(f"{self.base_url}/api/chat", json=payload)
        except (httpx.RequestError, httpx.TimeoutException) as e:
            raise ProviderError(f"ollama request failed: {e}", code="PROVIDER_UNAVAILABLE") from e
        if r.status_code >= 500:
            raise ProviderError(f"ollama {r.status_code}: {r.text[:200]}", code="PROVIDER_UNAVAILABLE")
        if r.status_code >= 400:
            raise ProviderError(f"ollama {r.status_code}: {r.text[:200]}", code="PROVIDER_BAD_REQUEST")
        data = r.json()
        text = (data.get("message") or {}).get("content", "")
        return TextReply(text=text, provider=self.name)

    def stream_generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float | None = None,
    ) -> AsyncIterator[StreamEvent]:
        from .base import fallback_stream_from_generate
        return fallback_stream_from_generate(
            self,
            system,
            messages,
            tools=tools,
            max_tokens=max_tokens,
            timeout_s=timeout_s if timeout_s is not None else self.timeout_s,
        )

    async def health(self) -> ProviderHealth:
        start = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=min(self.timeout_s, 3.0)) as client:
                r = await client.get(f"{self.base_url}/api/tags")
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
