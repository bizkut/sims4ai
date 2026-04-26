"""Ollama provider — talks to a local Ollama HTTP API."""
from __future__ import annotations

import time

import httpx

from ..errors import ProviderError
from .base import AssistantMessage, Message, ProviderHealth, TextReply, ToolSchema


class OllamaProvider:
    name = "ollama"
    supports_tools = False  # Conservatively false; capability negotiation in Phase 6
    supports_streaming = True
    is_paid = False

    def __init__(self, model: str, base_url: str, timeout_s: float) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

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
