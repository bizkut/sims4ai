"""Ordered fallback chain over a list of LLMProviders."""
from __future__ import annotations

import json
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass

from ..errors import ChainExhaustedError, ProviderError
from .base import (
    AssistantMessage,
    LLMProvider,
    Message,
    ProviderHealth,
    StreamEvent,
    ToolSchema,
)

log = logging.getLogger(__name__)
llm_io_log = logging.getLogger("simai_sidecar.llm.io")


def _log_llm_io(event: str, provider: str, payload: dict[str, object]) -> None:
    if llm_io_log.disabled or not llm_io_log.isEnabledFor(logging.INFO):
        return
    entry: dict[str, object] = {
        "event": event,
        "provider": provider,
        **payload,
    }
    llm_io_log.info(json.dumps(entry, default=str, ensure_ascii=False))


def _request_payload(
    *,
    system: str,
    messages: list[Message],
    tools: list[ToolSchema] | None,
    max_tokens: int,
    stream: bool,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "system": system,
        "messages": [m.model_dump() for m in messages],
        "max_tokens": max_tokens,
        "stream": stream,
    }
    if tools:
        payload["tools"] = [t.model_dump() for t in tools]
    return payload


def _reply_payload(reply: AssistantMessage) -> dict[str, object]:
    if reply.kind == "text":
        return {"kind": reply.kind, "text": reply.text}
    return {"kind": reply.kind, "tool_calls": reply.tool_calls}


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
        confirm_paid_fallback: bool = False,
    ) -> None:
        if not providers:
            raise ValueError("ProviderChain requires at least one provider")
        self._providers = providers
        self._breakers: dict[str, _Breaker] = {p.name: _Breaker() for p in providers}
        self._failures_to_open = failures_to_open
        self._cooldown_s = cooldown_s
        self._confirm_paid_fallback = confirm_paid_fallback
        self._primed: set[str] = set()

    async def _prime(self, provider: LLMProvider) -> None:
        if provider.name in self._primed:
            return
        self._primed.add(provider.name)
        try:
            await provider.probe_capabilities()
        except Exception as e:  # probe failure is non-fatal
            log.warning("probe_capabilities failed for %s: %s", provider.name, e)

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
        had_local_failure = False

        for provider in self._providers:
            if self._is_open(provider.name):
                log.debug("skipping cold provider=%s", provider.name)
                continue
            await self._prime(provider)
            if tools and not provider.supports_tools:
                log.debug("skipping provider=%s (tool-use required)", provider.name)
                continue
            if (
                self._confirm_paid_fallback
                and had_local_failure
                and getattr(provider, "is_paid", False)
            ):
                raise ChainExhaustedError(
                    "local provider failed; refusing paid fallback (confirm_paid_fallback=true)",
                    code="CONFIRM_PAID_FALLBACK",
                    hint="set [llm] confirm_paid_fallback = false in sidecar.toml to enable fallback",
                )
            attempted.append(provider.name)
            try:
                start = time.monotonic()
                _log_llm_io(
                    "request",
                    provider.name,
                    _request_payload(
                        system=system,
                        messages=messages,
                        tools=tools,
                        max_tokens=max_tokens,
                        stream=False,
                    ),
                )
                reply = await provider.generate(system, messages, tools=tools, max_tokens=max_tokens)
                _log_llm_io("response", provider.name, _reply_payload(reply))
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
                if not getattr(provider, "is_paid", False):
                    had_local_failure = True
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

    async def stream_generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
    ) -> AsyncIterator[StreamEvent]:
        """Walk the chain (same selection logic as `generate`), then stream the winner.

        Capability/breaker/paid-fallback gating is identical to generate(). Failover
        across providers is *not* incremental — if the first picked provider errors
        mid-stream, the stream ends with an error event rather than retrying. This
        keeps streaming semantics simple at the cost of slightly worse failover UX.
        """
        had_local_failure = False
        attempted: list[str] = []

        for provider in self._providers:
            if self._is_open(provider.name):
                continue
            await self._prime(provider)
            if tools and not provider.supports_tools:
                continue
            if (
                self._confirm_paid_fallback
                and had_local_failure
                and getattr(provider, "is_paid", False)
            ):
                raise ChainExhaustedError(
                    "local provider failed; refusing paid fallback (confirm_paid_fallback=true)",
                    code="CONFIRM_PAID_FALLBACK",
                    hint="set [llm] confirm_paid_fallback = false in sidecar.toml to enable fallback",
                )

            attempted.append(provider.name)
            try:
                _log_llm_io(
                    "request",
                    provider.name,
                    _request_payload(
                        system=system,
                        messages=messages,
                        tools=tools,
                        max_tokens=max_tokens,
                        stream=True,
                    ),
                )
                stream = provider.stream_generate(
                    system, messages, tools=tools, max_tokens=max_tokens,
                )
                first = None
                try:
                    first = await stream.__anext__()
                except StopAsyncIteration:
                    self._record_success(provider.name)
                    return
                except ProviderError as e:
                    if e.code == "PROVIDER_BAD_REQUEST":
                        raise
                    self._record_failure(provider.name)
                    if not getattr(provider, "is_paid", False):
                        had_local_failure = True
                    log.warning("provider=%s stream failed at start: %s", provider.name, e)
                    continue
                yield first
                text_acc = ""
                tool_calls_acc: list[dict[str, object]] = []
                async for event in stream:
                    if getattr(event, "type", None) == "delta":
                        text_acc += getattr(event, "text", "")
                    elif getattr(event, "type", None) == "tool_calls":
                        tool_calls_acc = list(getattr(event, "tool_calls", []))
                    elif getattr(event, "type", None) == "end":
                        end_tool_calls = getattr(event, "tool_calls", [])
                        if end_tool_calls:
                            tool_calls_acc = list(end_tool_calls)
                    yield event
                _log_llm_io(
                    "response",
                    provider.name,
                    {
                        "kind": "stream",
                        "text": text_acc,
                        "tool_calls": tool_calls_acc,
                    },
                )
                self._record_success(provider.name)
                return
            except ProviderError as e:
                if e.code == "PROVIDER_BAD_REQUEST":
                    raise
                self._record_failure(provider.name)
                if not getattr(provider, "is_paid", False):
                    had_local_failure = True
                log.warning("provider=%s stream failed: %s", provider.name, e)
                continue

        if attempted:
            raise ChainExhaustedError(
                f"all providers failed during streaming: {[p.name for p in self._providers]}",
                hint="run `simai-sidecar doctor` to diagnose",
            )
        raise ChainExhaustedError(
            "no providers in chain were eligible (all cold or capability-mismatched)",
            hint="check `simai-sidecar status` and provider config",
        )
