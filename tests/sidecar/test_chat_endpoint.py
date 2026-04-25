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
