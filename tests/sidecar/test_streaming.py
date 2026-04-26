"""Tests for the SSE streaming variant of /v1/chat."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.agent.pending import PendingRegistry
from simai_sidecar.auth import generate_token
from simai_sidecar.llm.base import (
    ProviderHealth,
    StreamDelta,
    StreamEnd,
    StreamEvent,
    StreamStart,
    StreamToolCalls,
)
from simai_sidecar.memory.none import NoneMemoryProvider
from simai_sidecar.server import build_app


@pytest.fixture
def client(tmp_simai_home: Path, monkeypatch):
    assert tmp_simai_home.exists()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    token = generate_token()
    app = build_app()

    fake_chain = AsyncMock()
    fake_chain.health = AsyncMock(return_value=[ProviderHealth(name="ollama", healthy=True)])
    fake_chain.state_snapshot = lambda: [{"name": "ollama", "state": "ok", "failures": 0}]
    app.state.llm_chain = fake_chain
    app.state.memory = NoneMemoryProvider()
    app.state.pending = PendingRegistry()

    return TestClient(app), token, fake_chain


def _make_stream_text(text_chunks: list[str], provider: str = "anthropic"):
    async def _gen(*_args, **_kwargs) -> AsyncIterator[StreamEvent]:
        yield StreamStart(provider=provider)
        for chunk in text_chunks:
            yield StreamDelta(text=chunk)
        yield StreamEnd(tool_calls=[])
    return _gen


def _make_stream_tool_call(tool_name: str = "get_needs", provider: str = "anthropic"):
    async def _gen(*_args, **_kwargs) -> AsyncIterator[StreamEvent]:
        yield StreamStart(provider=provider)
        yield StreamToolCalls(tool_calls=[{"id": "t1", "name": tool_name, "args": {}}])
        yield StreamEnd(tool_calls=[{"id": "t1", "name": tool_name, "args": {}}])
    return _gen


def test_streaming_chat_emits_sse_deltas(client):
    c, token, fake_chain = client
    fake_chain.stream_generate = _make_stream_text(["Sul ", "sul!"])

    with c.stream(
        "POST",
        "/v1/chat",
        json={
            "request_id": "req-stream",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "hi",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token, "Accept": "text/event-stream"},
    ) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        body = b"".join(r.iter_bytes()).decode("utf-8")

    events = []
    for raw in body.split("\n\n"):
        line = raw.strip()
        if not line.startswith("data: "):
            continue
        events.append(json.loads(line[len("data: "):]))

    types = [e["type"] for e in events]
    assert types[0] == "start"
    assert types[-1] == "end"
    deltas = [e["text"] for e in events if e["type"] == "delta"]
    assert "".join(deltas) == "Sul sul!"


def test_streaming_chat_falls_back_to_json_without_accept_header(client):
    c, token, fake_chain = client
    from simai_sidecar.llm.base import TextReply
    fake_chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="anthropic"))

    r = c.post(
        "/v1/chat",
        json={
            "request_id": "req-blocking",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "hi",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/json")
    assert r.json()["reply"] == "*waves*"


def test_streaming_tool_call_parks_state_in_pending(client):
    c, token, fake_chain = client
    fake_chain.stream_generate = _make_stream_tool_call()

    with c.stream(
        "POST",
        "/v1/chat",
        json={
            "request_id": "req-tool-stream",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "what do you need?",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token, "Accept": "text/event-stream"},
    ) as r:
        assert r.status_code == 200
        body = b"".join(r.iter_bytes()).decode("utf-8")

    assert "tool_calls" in body
    assert "get_needs" in body
    assert c.app.state.pending.is_pending("req-tool-stream") is True
