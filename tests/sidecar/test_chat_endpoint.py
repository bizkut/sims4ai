from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.llm.base import ProviderHealth, TextReply
from simai_sidecar.server import build_app


@pytest.fixture
def client(tmp_simai_home: Path, monkeypatch):
    assert tmp_simai_home.exists()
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
    from simai_sidecar.memory.none import NoneMemoryProvider
    app.state.memory = NoneMemoryProvider()
    from simai_sidecar.agent.pending import PendingRegistry
    app.state.pending = PendingRegistry()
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


def test_hey_alias_returns_greeting(client):
    c, token, fake_chain = client
    r = c.post(
        "/v1/hey",
        json={
            "request_id": "req-hey",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "ignored",
            "sim_context": {"sim_name": "Bella"},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r.status_code == 200, r.text
    assert r.json()["reply"] == "*waves*"
    call = fake_chain.generate.await_args
    assert call is not None
    messages = call.kwargs["messages"]
    assert messages[0].content == "(player just opened the chat — greet them)"


def test_hey_requires_token(client):
    c, _, _ = client
    r = c.post(
        "/v1/hey",
        json={
            "request_id": "req-hey",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": None,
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


def test_chat_persists_to_memory_and_recalls(client):
    c, token, fake_chain = client
    # First call: stash the player message into memory
    r1 = c.post(
        "/v1/chat",
        json={
            "request_id": "req-1",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "I removed your pool ladder",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r1.status_code == 200

    # Spy on the chain's `generate` calls
    captured_systems: list[str] = []

    async def spy_generate(system, messages, tools=None, max_tokens=512):
        _ = messages, tools, max_tokens
        captured_systems.append(system)
        from simai_sidecar.llm.base import TextReply
        return TextReply(text="*hides*", provider="ollama")

    fake_chain.generate.side_effect = spy_generate

    r2 = c.post(
        "/v1/chat",
        json={
            "request_id": "req-2",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "What did you say earlier?",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r2.status_code == 200
    # The recalled memory should appear in the system prompt of the second call
    assert any("ladder" in s for s in captured_systems)


def test_chat_returns_tool_calls_and_then_resumes(client):
    c, token, fake_chain = client
    from simai_sidecar.llm.base import TextReply, ToolCallReply

    calls = {"n": 0}

    async def _gen(system, messages, tools=None, max_tokens=512):
        _ = system, messages, tools, max_tokens
        calls["n"] += 1
        if calls["n"] == 1:
            return ToolCallReply(
                tool_calls=[{"id": "t1", "name": "get_needs", "args": {}}],
                provider="anthropic",
            )
        return TextReply(text="*hides because hungry*", provider="anthropic")

    fake_chain.generate.side_effect = _gen

    r1 = c.post(
        "/v1/chat",
        json={
            "request_id": "req-tool-1",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "what do you need?",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r1.status_code == 200, r1.text
    body = r1.json()
    assert body["reply"] == ""
    assert body["tool_calls"] and body["tool_calls"][0]["name"] == "get_needs"

    r2 = c.post(
        "/v1/tools/result",
        json={
            "request_id": "req-tool-1",
            "results": {"t1": {"Hunger": 10}},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r2.status_code == 200, r2.text
    body2 = r2.json()
    assert body2["reply"] == "*hides because hungry*"
    assert body2["request_id"] == "req-tool-1"


def test_chat_emits_x_simai_chain_header(client):
    c, token, fake_chain = client
    # Give the fake chain a state_snapshot() so the header path renders real values
    fake_chain.state_snapshot = lambda: [
        {"name": "ollama", "state": "ok", "failures": 0},
        {"name": "anthropic", "state": "degraded(1)", "failures": 1},
    ]
    r = c.post(
        "/v1/chat",
        json={
            "request_id": "req-h",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "hi",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r.status_code == 200
    assert r.headers["X-SimAI-Chain"] == "ollama:ok,anthropic:degraded(1)"


def test_reset_clears_memory_for_scope(client):
    c, token, _ = client
    c.post(
        "/v1/chat",
        json={"request_id": "x", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
              "player_message": "alpha", "sim_context": {}},
        headers={"X-SimAI-Token": token},
    )
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={"X-SimAI-Token": token},
    )
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
