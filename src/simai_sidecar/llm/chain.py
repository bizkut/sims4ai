"""Ordered fallback chain over a list of LLMProviders."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from ..errors import ChainExhaustedError, ProviderError
from .base import AssistantMessage, LLMProvider, Message, ProviderHealth, ToolSchema

log = logging.getLogger(__name__)


@dataclass
class _Breaker:
    failures: int = 0
    opened_at: float | None = None


class ProviderChain:
    def __init__(
        self,
        providers: list[LLMProvider],
        failures_to_open: int = 3,
        cooldown_s: float = 60.0,
    ) -> None:
        if not providers:
            raise ValueError("ProviderChain requires at least one provider")
        self._providers = providers
        self._breakers: dict[str, _Breaker] = {p.name: _Breaker() for p in providers}
        self._failures_to_open = failures_to_open
        self._cooldown_s = cooldown_s

    def _is_open(self, name: str) -> bool:
        b = self._breakers[name]
        if b.opened_at is None:
            return False
        if time.monotonic() - b.opened_at >= self._cooldown_s:
            # Half-open: reset breaker, give the provider another shot
            b.failures = 0
            b.opened_at = None
            return False
        return True

    def _record_failure(self, name: str) -> None:
        b = self._breakers[name]
        b.failures += 1
        if b.failures >= self._failures_to_open:
            b.opened_at = time.monotonic()
            log.warning("circuit breaker opened for provider=%s", name)

    def _record_success(self, name: str) -> None:
        b = self._breakers[name]
        b.failures = 0
        b.opened_at = None

    def state_snapshot(self) -> list[dict[str, str | int]]:
        """Return current per-provider breaker state for header reporting."""
        out: list[dict[str, str | int]] = []
        for p in self._providers:
            b = self._breakers[p.name]
            if b.opened_at is not None:
                state = "cold"
            elif b.failures > 0:
                state = f"degraded({b.failures})"
            else:
                state = "ok"
            out.append({"name": p.name, "state": state, "failures": b.failures})
        return out

    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
    ) -> AssistantMessage:
        last_err: Exception | None = None
        attempted: list[str] = []

        for provider in self._providers:
            if self._is_open(provider.name):
                log.debug("skipping cold provider=%s", provider.name)
                continue
            if tools and not provider.supports_tools:
                log.debug("skipping provider=%s (tool-use required)", provider.name)
                continue
            attempted.append(provider.name)
            try:
                start = time.monotonic()
                reply = await provider.generate(system, messages, tools=tools, max_tokens=max_tokens)
                self._record_success(provider.name)
                log.info(
                    "provider=%s latency_ms=%d ok",
                    provider.name,
                    int((time.monotonic() - start) * 1000),
                )
                return reply
            except ProviderError as e:
                if e.code == "PROVIDER_BAD_REQUEST":
                    raise
                self._record_failure(provider.name)
                last_err = e
                log.warning("provider=%s failed: %s", provider.name, e)
                continue

        if attempted:
            raise ChainExhaustedError(
                f"all providers failed: {[p.name for p in self._providers]}; last={last_err}",
                hint="run `simai-sidecar doctor` to diagnose",
            )
        raise ChainExhaustedError(
            "no providers in chain were eligible (all cold or capability-mismatched)",
            hint="check `simai-sidecar status` and provider config",
        )

    async def health(self) -> list[ProviderHealth]:
        return [await p.health() for p in self._providers]
