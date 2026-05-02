import json
import logging

import pytest

from simai_sidecar.errors import ChainExhaustedError, ProviderError
from simai_sidecar.llm.base import (
    Message,
    ProviderHealth,
    StreamDelta,
    StreamEnd,
    StreamStart,
    TextReply,
    ToolSchema,
)
from simai_sidecar.llm.chain import ProviderChain


class _FakeProvider:
    supports_streaming = True

    def __init__(self, name: str, supports_tools: bool = False, behavior=None):
        self.name = name
        self.supports_tools = supports_tools
        self._behavior = behavior or (lambda: TextReply(text=f"hi from {name}", provider=name))
        self.calls = 0
        self.probe_count = 0
        self.probe_sets_tools_to: bool | None = None

    async def generate(self, system, messages, tools=None, max_tokens=512, timeout_s=20.0):
        self.calls += 1
        result = self._behavior()
        if isinstance(result, Exception):
            raise result
        return result

    async def health(self):
        return ProviderHealth(name=self.name, healthy=True)

    async def probe_capabilities(self):
        self.probe_count += 1
        if self.probe_sets_tools_to is not None:
            self.supports_tools = self.probe_sets_tools_to

    async def stream_generate(self, system, messages, tools=None, max_tokens=512, timeout_s=20.0):
        _ = system, messages, tools, max_tokens, timeout_s
        yield StreamStart(provider=self.name)
        yield StreamDelta(text="hi ")
        yield StreamDelta(text=f"from {self.name}")
        yield StreamEnd(tool_calls=[])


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


@pytest.mark.asyncio
async def test_state_snapshot_after_failures():
    a = _FakeProvider("a", behavior=lambda: ProviderError("down"))
    b = _FakeProvider("b")
    chain = ProviderChain([a, b], failures_to_open=3, cooldown_s=60)
    await chain.generate("sys", [Message(role="user", content="x")])
    snap = chain.state_snapshot()
    by_name = {e["name"]: e for e in snap}
    assert by_name["a"]["state"].startswith("degraded")
    assert by_name["a"]["failures"] == 1
    assert by_name["b"]["state"] == "ok"


@pytest.mark.asyncio
async def test_state_snapshot_marks_cold_after_breaker_opens():
    a = _FakeProvider("a", behavior=lambda: ProviderError("down"))
    b = _FakeProvider("b")
    chain = ProviderChain([a, b], failures_to_open=2, cooldown_s=60)
    await chain.generate("sys", [Message(role="user", content="x")])
    await chain.generate("sys", [Message(role="user", content="x")])
    snap = chain.state_snapshot()
    by_name = {e["name"]: e for e in snap}
    assert by_name["a"]["state"] == "cold"


@pytest.mark.asyncio
async def test_confirm_paid_fallback_refuses_after_local_failure():
    local = _FakeProvider("ollama", behavior=lambda: ProviderError("down"))
    paid = _FakeProvider("anthropic")
    paid.is_paid = True
    chain = ProviderChain([local, paid], confirm_paid_fallback=True)
    with pytest.raises(ChainExhaustedError) as ei:
        await chain.generate("sys", [Message(role="user", content="x")])
    assert ei.value.code == "CONFIRM_PAID_FALLBACK"
    assert paid.calls == 0   # never tried


@pytest.mark.asyncio
async def test_confirm_paid_fallback_off_falls_through():
    local = _FakeProvider("ollama", behavior=lambda: ProviderError("down"))
    paid = _FakeProvider("anthropic")
    paid.is_paid = True
    chain = ProviderChain([local, paid], confirm_paid_fallback=False)
    reply = await chain.generate("sys", [Message(role="user", content="x")])
    assert reply.provider == "anthropic"


@pytest.mark.asyncio
async def test_chain_probes_each_visited_provider_at_most_once():
    # `a` errors so the chain falls through to `b` (both get visited).
    a = _FakeProvider("a", behavior=lambda: ProviderError("down", code="PROVIDER_UNAVAILABLE"))
    b = _FakeProvider("b")
    chain = ProviderChain([a, b])
    await chain.generate("sys", [Message(role="user", content="x")])
    await chain.generate("sys", [Message(role="user", content="x")])
    assert a.probe_count == 1
    assert b.probe_count == 1


@pytest.mark.asyncio
async def test_chain_picks_provider_after_probe_unlocks_tools():
    # Ollama-fake starts with supports_tools=False but probe flips it to True.
    ollama_like = _FakeProvider("ollama", supports_tools=False)
    ollama_like.probe_sets_tools_to = True
    anthropic_like = _FakeProvider("anthropic", supports_tools=True)
    chain = ProviderChain([ollama_like, anthropic_like])
    reply = await chain.generate(
        "sys",
        [Message(role="user", content="x")],
        tools=[ToolSchema(name="t", description="", parameters={})],
    )
    assert reply.provider == "ollama"
    assert anthropic_like.calls == 0


@pytest.mark.asyncio
async def test_chain_probe_failure_does_not_break_chain():
    """If probe_capabilities raises, the chain should still proceed (degrade to current attribute)."""
    class _BrokenProbe(_FakeProvider):
        async def probe_capabilities(self):
            raise RuntimeError("boom")

    a = _BrokenProbe("a", supports_tools=True)
    chain = ProviderChain([a])
    reply = await chain.generate("sys", [Message(role="user", content="x")])
    assert reply.provider == "a"


@pytest.mark.asyncio
async def test_llm_io_logging_records_request_and_response(caplog):
    logger = logging.getLogger("simai_sidecar.llm.io")
    old_disabled = logger.disabled
    logger.disabled = False
    caplog.set_level(logging.INFO, logger="simai_sidecar.llm.io")
    try:
        chain = ProviderChain([_FakeProvider("a")])
        await chain.generate("sys", [Message(role="user", content="hi")])
    finally:
        logger.disabled = old_disabled

    records = [
        json.loads(r.message)
        for r in caplog.records
        if r.name == "simai_sidecar.llm.io"
    ]
    assert records[0]["event"] == "request"
    assert records[0]["provider"] == "a"
    assert records[0]["system"] == "sys"
    assert records[0]["messages"] == [{"role": "user", "content": "hi"}]
    assert records[1] == {
        "event": "response",
        "provider": "a",
        "kind": "text",
        "text": "hi from a",
    }


@pytest.mark.asyncio
async def test_llm_io_logging_records_stream_response(caplog):
    logger = logging.getLogger("simai_sidecar.llm.io")
    old_disabled = logger.disabled
    logger.disabled = False
    caplog.set_level(logging.INFO, logger="simai_sidecar.llm.io")
    try:
        chain = ProviderChain([_FakeProvider("a")])
        events = [
            event
            async for event in chain.stream_generate(
                "sys", [Message(role="user", content="hi")]
            )
        ]
    finally:
        logger.disabled = old_disabled

    assert isinstance(events[0], StreamStart)
    records = [
        json.loads(r.message)
        for r in caplog.records
        if r.name == "simai_sidecar.llm.io"
    ]
    assert records[0]["event"] == "request"
    assert records[0]["stream"] is True
    assert records[1] == {
        "event": "response",
        "provider": "a",
        "kind": "stream",
        "text": "hi from a",
        "tool_calls": [],
    }
