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
