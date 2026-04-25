"""Anthropic provider — uses the official anthropic SDK."""
from __future__ import annotations

import os
import re
import time

import anthropic
from anthropic import APIError, APIStatusError

from ..errors import ProviderError
from .base import AssistantMessage, Message, ProviderHealth, TextReply, ToolSchema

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

    def __init__(self, model: str, api_key: str, timeout_s: float) -> None:
        self.model = model
        self.timeout_s = timeout_s
        self.resolved_api_key = _resolve_env_var(api_key)
        self._client: anthropic.AsyncAnthropic = anthropic.AsyncAnthropic(
            api_key=self.resolved_api_key, timeout=timeout_s
        )

    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float | None = None,
    ) -> AssistantMessage:
        _ = tools, timeout_s  # tool-use & per-call timeout overrides land in Phase 6
        api_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in ("user", "assistant")
        ]
        try:
            resp = await self._client.messages.create(
                model=self.model,
                system=system,
                messages=api_messages,
                max_tokens=max_tokens,
            )
        except APIStatusError as e:
            raise ProviderError(
                f"anthropic {e.response.status_code}: {e}",
                code="PROVIDER_UNAVAILABLE" if e.response.status_code >= 500 else "PROVIDER_BAD_REQUEST",
            ) from e
        except APIError as e:
            raise ProviderError(f"anthropic api error: {e}", code="PROVIDER_UNAVAILABLE") from e

        text = ""
        for block in resp.content or []:
            if getattr(block, "type", None) == "text":
                text += block.text
        return TextReply(text=text, provider=self.name)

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
