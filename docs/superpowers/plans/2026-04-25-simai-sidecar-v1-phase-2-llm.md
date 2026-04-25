# SimAI Sidecar v1 — Phase 2: LLM Provider Chain

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 1 — Sidecar Shell, Config, Auth, CLI](2026-04-25-simai-sidecar-v1-phase-1-shell.md) · **Next:** [Phase 3 — ts4script Port to Sidecar](2026-04-25-simai-sidecar-v1-phase-3-ts4script.md)

## Phase 2 — LLM Provider Chain

**Goal (TRD §11.2 step 2):** Pluggable `LLMProvider` interface; `ollama` and `anthropic` adapters; ordered fallback chain with circuit breaker; stub `/v1/chat` that calls `chain.generate(...)`. No memory, no tools, no LangGraph yet.

**Checkpoint:** `POST /v1/chat` with a system prompt + player message → text reply via Ollama (real if running, mocked otherwise) with Anthropic fallback when Ollama 5xx's. `X-SimAI-Provider` header reports who answered. `/v1/status` reports per-provider health.

### Task 2.1: LLMProvider Protocol and message types

**Files:**
- Create: `src/simai_sidecar/llm/__init__.py`
- Create: `src/simai_sidecar/llm/base.py`
- Test: `tests/sidecar/test_llm_base.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_llm_base.py`:
```python
from simai_sidecar.llm.base import (
    AssistantMessage,
    Message,
    ProviderHealth,
    TextReply,
    ToolCallReply,
)


def test_text_reply_carries_text_and_provider():
    reply = TextReply(text="hi", provider="ollama")
    assert reply.text == "hi"
    assert reply.provider == "ollama"
    # Discriminator field
    assert reply.kind == "text"


def test_tool_call_reply_carries_tool_calls():
    reply = ToolCallReply(
        tool_calls=[{"name": "get_needs", "args": {}}],
        provider="anthropic",
    )
    assert reply.kind == "tool_calls"
    assert reply.tool_calls[0]["name"] == "get_needs"


def test_assistant_message_is_discriminated_union():
    # Both shapes must be assignable to AssistantMessage
    a: AssistantMessage = TextReply(text="x", provider="p")
    b: AssistantMessage = ToolCallReply(tool_calls=[], provider="p")
    assert a.kind == "text"
    assert b.kind == "tool_calls"


def test_message_round_trip():
    m = Message(role="user", content="hello")
    assert m.role == "user"
    assert m.content == "hello"


def test_provider_health_fields():
    h = ProviderHealth(name="ollama", healthy=True, last_error=None, latency_ms=42.0)
    assert h.healthy is True
    assert h.latency_ms == 42.0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_llm_base.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/llm/__init__.py`: empty file.

`src/simai_sidecar/llm/base.py`:
```python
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

    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float = 20.0,
    ) -> AssistantMessage: ...

    async def health(self) -> ProviderHealth: ...
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_llm_base.py -v
```
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/llm/ tests/sidecar/test_llm_base.py
git commit -m "feat(sidecar/llm): provider protocol and message types"
```

### Task 2.2: Ollama provider

**Files:**
- Create: `src/simai_sidecar/llm/ollama.py`
- Test: `tests/sidecar/test_llm_ollama.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_llm_ollama.py`:
```python
import pytest
from pytest_httpx import HTTPXMock

from simai_sidecar.errors import ProviderError
from simai_sidecar.llm.base import Message, TextReply
from simai_sidecar.llm.ollama import OllamaProvider


@pytest.mark.asyncio
async def test_ollama_generate_returns_text(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url="http://localhost:11434/api/chat",
        json={"message": {"role": "assistant", "content": "Sul sul!"}, "done": True},
    )
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=8.0)
    reply = await p.generate(system="be a sim", messages=[Message(role="user", content="hi")])
    assert isinstance(reply, TextReply)
    assert reply.text == "Sul sul!"
    assert reply.provider == "ollama"


@pytest.mark.asyncio
async def test_ollama_5xx_raises_provider_error(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url="http://localhost:11434/api/chat", status_code=503)
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=8.0)
    with pytest.raises(ProviderError):
        await p.generate(system="x", messages=[Message(role="user", content="x")])


@pytest.mark.asyncio
async def test_ollama_health_ok(httpx_mock: HTTPXMock):
    httpx_mock.add_response(url="http://localhost:11434/api/tags", json={"models": [{"name": "llama3.1:8b"}]})
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=8.0)
    h = await p.health()
    assert h.healthy is True
    assert h.name == "ollama"


@pytest.mark.asyncio
async def test_ollama_health_failing(httpx_mock: HTTPXMock):
    httpx_mock.add_exception(Exception("connection refused"))
    p = OllamaProvider(model="llama3.1:8b", base_url="http://localhost:11434", timeout_s=1.0)
    h = await p.health()
    assert h.healthy is False
    assert h.last_error is not None
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_llm_ollama.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/llm/ollama.py`:
```python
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
        except Exception as e:  # noqa: BLE001 — health check intentionally swallows
            return ProviderHealth(
                name=self.name,
                healthy=False,
                last_error=str(e)[:200],
                latency_ms=(time.monotonic() - start) * 1000,
            )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_llm_ollama.py -v
```
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/llm/ollama.py tests/sidecar/test_llm_ollama.py
git commit -m "feat(sidecar/llm): ollama provider"
```

### Task 2.3: Anthropic provider

**Files:**
- Create: `src/simai_sidecar/llm/anthropic.py`
- Test: `tests/sidecar/test_llm_anthropic.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_llm_anthropic.py`:
```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from simai_sidecar.errors import ProviderError
from simai_sidecar.llm.anthropic import AnthropicProvider
from simai_sidecar.llm.base import Message, TextReply


@pytest.mark.asyncio
async def test_anthropic_generate_returns_text(monkeypatch):
    fake = MagicMock()
    fake.messages.create = AsyncMock(
        return_value=MagicMock(
            content=[MagicMock(type="text", text="Dag dag!")],
            stop_reason="end_turn",
        )
    )
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="sk-test", timeout_s=20.0)
    p._client = fake  # inject the fake client

    reply = await p.generate(system="be a sim", messages=[Message(role="user", content="hi")])

    assert isinstance(reply, TextReply)
    assert reply.text == "Dag dag!"
    assert reply.provider == "anthropic"
    fake.messages.create.assert_awaited_once()


@pytest.mark.asyncio
async def test_anthropic_propagates_provider_error(monkeypatch):
    from anthropic import APIStatusError

    fake = MagicMock()
    fake.messages.create = AsyncMock(
        side_effect=APIStatusError(
            message="overloaded",
            response=MagicMock(status_code=529),
            body=None,
        )
    )
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="sk-test", timeout_s=20.0)
    p._client = fake

    with pytest.raises(ProviderError):
        await p.generate(system="x", messages=[Message(role="user", content="x")])


@pytest.mark.asyncio
async def test_anthropic_resolves_env_var_in_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-from-env")
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="${ANTHROPIC_API_KEY}", timeout_s=20.0)
    assert p.resolved_api_key == "sk-from-env"


def test_anthropic_missing_env_var_raises(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ProviderError):
        AnthropicProvider(model="claude-sonnet-4-6", api_key="${ANTHROPIC_API_KEY}", timeout_s=20.0)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_llm_anthropic.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/llm/anthropic.py`:
```python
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
        api_messages = [{"role": m.role, "content": m.content} for m in messages if m.role in ("user", "assistant")]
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
        except Exception as e:  # noqa: BLE001
            return ProviderHealth(
                name=self.name,
                healthy=False,
                last_error=str(e)[:200],
                latency_ms=(time.monotonic() - start) * 1000,
            )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_llm_anthropic.py -v
```
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/llm/anthropic.py tests/sidecar/test_llm_anthropic.py
git commit -m "feat(sidecar/llm): anthropic provider with env-var key resolution"
```

### Task 2.4: Provider chain with circuit breaker

**Files:**
- Create: `src/simai_sidecar/llm/chain.py`
- Test: `tests/sidecar/test_llm_chain.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_llm_chain.py`:
```python
import asyncio

import pytest

from simai_sidecar.errors import ChainExhaustedError, ProviderError
from simai_sidecar.llm.base import AssistantMessage, Message, ProviderHealth, TextReply, ToolSchema
from simai_sidecar.llm.chain import ProviderChain


class _FakeProvider:
    supports_streaming = True

    def __init__(self, name: str, supports_tools: bool = False, behavior=None):
        self.name = name
        self.supports_tools = supports_tools
        self._behavior = behavior or (lambda: TextReply(text=f"hi from {name}", provider=name))
        self.calls = 0

    async def generate(self, system, messages, tools=None, max_tokens=512, timeout_s=20.0):
        self.calls += 1
        result = self._behavior()
        if isinstance(result, Exception):
            raise result
        return result

    async def health(self):
        return ProviderHealth(name=self.name, healthy=True)


@pytest.mark.asyncio
async def test_first_provider_wins():
    a = _FakeProvider("a")
    b = _FakeProvider("b")
    chain = ProviderChain([a, b])
    reply = await chain.generate("sys", [Message(role="user", content="hi")])
    assert isinstance(reply, TextReply)
    assert reply.provider == "a"
    assert a.calls == 1
    assert b.calls == 0


@pytest.mark.asyncio
async def test_falls_through_on_provider_error():
    a = _FakeProvider("a", behavior=lambda: ProviderError("down", code="PROVIDER_UNAVAILABLE"))
    b = _FakeProvider("b")
    chain = ProviderChain([a, b])
    reply = await chain.generate("sys", [Message(role="user", content="hi")])
    assert reply.provider == "b"
    assert a.calls == 1
    assert b.calls == 1


@pytest.mark.asyncio
async def test_does_not_fall_through_on_bad_request():
    a = _FakeProvider("a", behavior=lambda: ProviderError("bad input", code="PROVIDER_BAD_REQUEST"))
    b = _FakeProvider("b")
    chain = ProviderChain([a, b])
    with pytest.raises(ProviderError):
        await chain.generate("sys", [Message(role="user", content="hi")])
    assert b.calls == 0


@pytest.mark.asyncio
async def test_skips_provider_when_tools_required_but_not_supported():
    a = _FakeProvider("a", supports_tools=False)
    b = _FakeProvider("b", supports_tools=True)
    chain = ProviderChain([a, b])
    reply = await chain.generate("sys", [Message(role="user", content="hi")], tools=[ToolSchema(name="t", description="", parameters={})])
    assert reply.provider == "b"
    assert a.calls == 0


@pytest.mark.asyncio
async def test_chain_exhausted_raises():
    a = _FakeProvider("a", behavior=lambda: ProviderError("down"))
    b = _FakeProvider("b", behavior=lambda: ProviderError("down"))
    chain = ProviderChain([a, b])
    with pytest.raises(ChainExhaustedError):
        await chain.generate("sys", [Message(role="user", content="hi")])


@pytest.mark.asyncio
async def test_circuit_breaker_skips_cold_provider():
    a = _FakeProvider("a", behavior=lambda: ProviderError("down"))
    b = _FakeProvider("b")
    chain = ProviderChain([a, b], failures_to_open=2, cooldown_s=60)
    # First two calls trip the breaker on `a`
    await chain.generate("sys", [Message(role="user", content="x")])
    await chain.generate("sys", [Message(role="user", content="x")])
    a.calls = 0
    # Third call should skip `a` because the breaker is cold
    await chain.generate("sys", [Message(role="user", content="x")])
    assert a.calls == 0


@pytest.mark.asyncio
async def test_health_aggregates_per_provider():
    a = _FakeProvider("a")
    b = _FakeProvider("b")
    chain = ProviderChain([a, b])
    healths = await chain.health()
    assert {h.name for h in healths} == {"a", "b"}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_llm_chain.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/llm/chain.py`:
```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_llm_chain.py -v
```
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/llm/chain.py tests/sidecar/test_llm_chain.py
git commit -m "feat(sidecar/llm): ordered fallback chain with circuit breaker"
```

### Task 2.5: Build chain from config + wire `/v1/chat`, `/v1/status`

**Files:**
- Modify: `src/simai_sidecar/server.py` — add `/v1/chat`, `/v1/status`; build chain from config; expose chain via app state
- Create: `src/simai_sidecar/llm/builder.py` — factory that maps config → ProviderChain
- Test: `tests/sidecar/test_llm_builder.py`
- Test: `tests/sidecar/test_chat_endpoint.py`

- [ ] **Step 1: Write failing test for builder**

`tests/sidecar/test_llm_builder.py`:
```python
import pytest

from simai_sidecar.config import LLMConfig, OllamaProviderConfig, AnthropicProviderConfig, LLMProvidersConfig
from simai_sidecar.llm.builder import build_chain
from simai_sidecar.llm.ollama import OllamaProvider
from simai_sidecar.llm.anthropic import AnthropicProvider


def test_build_chain_in_order(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    cfg = LLMConfig(chain=["ollama", "anthropic"])
    chain = build_chain(cfg)
    assert [p.name for p in chain._providers] == ["ollama", "anthropic"]
    assert isinstance(chain._providers[0], OllamaProvider)
    assert isinstance(chain._providers[1], AnthropicProvider)


def test_build_chain_skips_unknown_provider_names():
    cfg = LLMConfig(chain=["ollama", "noplenty"])
    chain = build_chain(cfg)
    assert [p.name for p in chain._providers] == ["ollama"]


def test_build_chain_empty_after_filter_raises():
    cfg = LLMConfig(chain=["unknown1", "unknown2"])
    with pytest.raises(ValueError):
        build_chain(cfg)
```

- [ ] **Step 2: Implement builder**

`src/simai_sidecar/llm/builder.py`:
```python
"""Factory: map LLMConfig → ProviderChain."""
from __future__ import annotations

import logging

from ..config import LLMConfig
from .anthropic import AnthropicProvider
from .base import LLMProvider
from .chain import ProviderChain
from .ollama import OllamaProvider

log = logging.getLogger(__name__)


def build_chain(cfg: LLMConfig) -> ProviderChain:
    providers: list[LLMProvider] = []
    for name in cfg.chain:
        if name == "ollama":
            o = cfg.providers.ollama
            providers.append(OllamaProvider(model=o.model, base_url=o.base_url, timeout_s=o.timeout_s))
        elif name == "anthropic":
            a = cfg.providers.anthropic
            providers.append(AnthropicProvider(model=a.model, api_key=a.api_key, timeout_s=a.timeout_s))
        else:
            log.warning("ignoring unknown provider in chain: %s", name)
    return ProviderChain(providers)
```

- [ ] **Step 3: Run builder tests**

```bash
uv run pytest tests/sidecar/test_llm_builder.py -v
```
Expected: 3 passed.

- [ ] **Step 4: Write failing test for /v1/chat and /v1/status**

`tests/sidecar/test_chat_endpoint.py`:
```python
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.llm.base import ProviderHealth, TextReply
from simai_sidecar.server import build_app


@pytest.fixture
def client(tmp_simai_home: Path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    token = generate_token()
    app = build_app()
    # Replace the live chain with a fake on the app object
    fake_chain = AsyncMock()
    fake_chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="ollama"))
    fake_chain.health = AsyncMock(
        return_value=[ProviderHealth(name="ollama", healthy=True), ProviderHealth(name="anthropic", healthy=False, last_error="no key")]
    )
    app.state.llm_chain = fake_chain
    return TestClient(app), token, fake_chain


def test_chat_returns_reply_and_provider_header(client):
    c, token, _ = client
    r = c.post(
        "/v1/chat",
        json={
            "request_id": "req-1",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "hi",
            "sim_context": {"sim_name": "Bella"},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["reply"] == "*waves*"
    assert body["provider"] == "ollama"
    assert body["request_id"] == "req-1"
    assert r.headers["X-SimAI-Provider"] == "ollama"


def test_chat_requires_token(client):
    c, _, _ = client
    r = c.post(
        "/v1/chat",
        json={
            "request_id": "req-1",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "hi",
            "sim_context": {},
        },
    )
    assert r.status_code == 401


def test_status_reports_chain_health(client):
    c, token, _ = client
    r = c.get("/v1/status", headers={"X-SimAI-Token": token})
    assert r.status_code == 200
    body = r.json()
    names = {entry["name"] for entry in body["chain"]}
    assert names == {"ollama", "anthropic"}
    by_name = {entry["name"]: entry for entry in body["chain"]}
    assert by_name["ollama"]["healthy"] is True
    assert by_name["anthropic"]["healthy"] is False
```

- [ ] **Step 5: Implement endpoints — modify `src/simai_sidecar/server.py`**

Replace the existing `build_app` body with the version below (full file):

```python
"""FastAPI application factory for the SimAI sidecar."""
from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import __version__
from .auth import read_token, verify_token
from .config import load_config
from .errors import AuthError, SimAIError
from .llm.base import Message
from .llm.builder import build_chain

log = logging.getLogger(__name__)


def _error_response(err: SimAIError, status: int = 500, request_id: str | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": err.code,
                "message": str(err),
                "hint": err.hint,
                "retryable": status in (429, 503),
            },
            "request_id": request_id,
        },
    )


def _require_token(x_simai_token: str | None) -> None:
    expected = read_token()
    if not x_simai_token or not verify_token(x_simai_token, expected):
        raise AuthError("missing or invalid X-SimAI-Token", hint="run `simai-sidecar init` to regenerate")


class Scope(BaseModel):
    player_id: str
    save_id: str
    sim_id: str


class ChatRequest(BaseModel):
    request_id: str
    scope: Scope
    player_message: str | None = None
    sim_context: dict[str, Any] = {}


class ChatResponse(BaseModel):
    request_id: str
    reply: str
    provider: str
    tool_calls: list[dict[str, Any]] = []


class ResetRequest(BaseModel):
    sim_id: str
    save_id: str
    scope: str = "session"


def _format_sim_context(ctx: dict[str, Any]) -> str:
    if not ctx:
        return ""
    lines = ["", "=== YOUR LIVE STATE ==="]
    for key, value in ctx.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


def build_app() -> FastAPI:
    app = FastAPI(title="SimAI sidecar", version=__version__)
    started_at = time.monotonic()
    cfg = load_config()
    app.state.cfg = cfg
    app.state.llm_chain = build_chain(cfg.llm)

    @app.exception_handler(SimAIError)
    async def _simai_error_handler(_request: Request, exc: SimAIError) -> JSONResponse:
        status = 401 if isinstance(exc, AuthError) else 500
        return _error_response(exc, status=status)

    @app.get("/v1/health")
    async def health() -> dict:
        return {
            "ok": True,
            "version": __version__,
            "uptime_s": round(time.monotonic() - started_at, 3),
        }

    @app.post("/v1/chat")
    async def chat(
        body: ChatRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> JSONResponse:
        _require_token(x_simai_token)
        chain = app.state.llm_chain
        # Phase 2: minimal prompt assembly. Real prompts arrive in Phase 5.
        system = "You are a Sim. Reply briefly in-character." + _format_sim_context(body.sim_context)
        messages = []
        if body.player_message:
            messages.append(Message(role="user", content=body.player_message))
        else:
            messages.append(Message(role="user", content="(player just opened the chat — greet them)"))
        reply = await chain.generate(system=system, messages=messages)
        # In Phase 2 we only handle TextReply; tool_calls path lights up in Phase 6.
        text = getattr(reply, "text", "")
        provider = getattr(reply, "provider", "unknown")
        return JSONResponse(
            content=ChatResponse(
                request_id=body.request_id, reply=text, provider=provider
            ).model_dump(),
            headers={"X-SimAI-Provider": provider},
        )

    @app.get("/v1/status")
    async def status(x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token")) -> dict:
        _require_token(x_simai_token)
        chain = app.state.llm_chain
        healths = await chain.health()
        return {
            "chain": [h.model_dump() for h in healths],
            "autonomy": app.state.cfg.agent.autonomy,
            "memory_provider": app.state.cfg.memory.provider,
        }

    @app.post("/v1/reset", status_code=501)
    async def reset(_req: ResetRequest, x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token")) -> dict:
        _require_token(x_simai_token)
        return {"ok": False, "phase": "stub"}

    return app
```

- [ ] **Step 6: Run all sidecar tests**

```bash
uv run pytest tests/sidecar -v
```
Expected: all phase-1 + phase-2 tests pass.

- [ ] **Step 7: Commit**

```bash
git add src/simai_sidecar/llm/builder.py src/simai_sidecar/server.py tests/sidecar/test_llm_builder.py tests/sidecar/test_chat_endpoint.py
git commit -m "feat(sidecar): /v1/chat goes through provider chain; /v1/status reports health"
```

### Phase 2 Checkpoint

```bash
uv run pytest tests/sidecar -v
```

Expected: all sidecar tests green.

**Reviewable artifact:** end-to-end mocked chat path works. Stop here for review before Phase 3 touches the in-game `.ts4script`.

---


---

> **Next:** [Phase 3 — ts4script Port to Sidecar](2026-04-25-simai-sidecar-v1-phase-3-ts4script.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
