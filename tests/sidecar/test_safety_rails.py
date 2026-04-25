from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.config import AgentConfig, SidecarConfig
from simai_sidecar.llm.base import ProviderHealth, TextReply, ToolCallReply
from simai_sidecar.server import build_app


@pytest.fixture
def client(tmp_simai_home: Path, monkeypatch):
    assert tmp_simai_home.exists()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    token = generate_token()
    app = build_app()

    fake_chain = AsyncMock()
    fake_chain.health = AsyncMock(return_value=[ProviderHealth(name="ollama", healthy=True)])
    app.state.llm_chain = fake_chain

    from simai_sidecar.memory.none import NoneMemoryProvider
    app.state.memory = NoneMemoryProvider()
    from simai_sidecar.agent.pending import PendingRegistry
    app.state.pending = PendingRegistry()

    # Override autonomy to semi so we can trigger queue_interaction
    app.state.cfg = SidecarConfig(agent=AgentConfig(autonomy="semi"))

    return TestClient(app), token, fake_chain


def _ask_for_tool_then_text(fake_chain, tool_name="queue_interaction", args=None):
    args = args or {"kind": "eat"}
    calls = {"n": 0}

    async def _gen(system, messages, tools=None, max_tokens=512):
        _ = system, messages, tools, max_tokens
        calls["n"] += 1
        if calls["n"] == 1:
            return ToolCallReply(
                tool_calls=[{"id": "t1", "name": tool_name, "args": args}],
                provider="anthropic",
            )
        return TextReply(text="*ok*", provider="anthropic")

    fake_chain.generate.side_effect = _gen


def test_rate_limit_rejects_after_threshold(client):
    c, token, chain = client
    _ask_for_tool_then_text(chain)

    for i in range(7):
        rid = f"req-{i}"
        # Reset side_effect each iteration so the chain alternates tool->text correctly per turn
        _ask_for_tool_then_text(chain)
        r1 = c.post(
            "/v1/chat",
            json={"request_id": rid, "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
                  "player_message": "go eat", "sim_context": {}},
            headers={"X-SimAI-Token": token},
        )
        body = r1.json()
        if not body["tool_calls"]:
            continue
        r2 = c.post(
            "/v1/tools/result",
            json={"request_id": rid, "results": {"t1": {"status": "queued"}}},
            headers={"X-SimAI-Token": token},
        )
        # 7th run-through exceeds 6/min for `semi`
        if i == 6:
            assert r2.status_code == 429, r2.text
            return
    pytest.fail("expected a 429 once the rate cap was hit")


def test_player_lock_blocks_cancel_current(client):
    c, token, chain = client
    # Bump autonomy to full so cancel_current is even bound
    c.app.state.cfg = SidecarConfig(agent=AgentConfig(autonomy="full"))

    _ask_for_tool_then_text(chain, tool_name="cancel_current", args={})

    # Player just clicked something - record the lock
    c.post(
        "/v1/events/player_action",
        json={"scope": {"player_id": "p", "save_id": "s", "sim_id": "1"}},
        headers={"X-SimAI-Token": token},
    )

    r1 = c.post(
        "/v1/chat",
        json={"request_id": "req-x", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
              "player_message": "stop that", "sim_context": {}},
        headers={"X-SimAI-Token": token},
    )
    body = r1.json()
    assert body["tool_calls"][0]["name"] == "cancel_current"

    r2 = c.post(
        "/v1/tools/result",
        json={"request_id": "req-x", "results": {"t1": {"status": "cancelled"}}},
        headers={"X-SimAI-Token": token},
    )
    # Sidecar should refuse the cancel_current result while the lock is engaged
    assert r2.status_code == 423, r2.text   # Locked


def test_blocked_tools_rejected_at_resume(client):
    c, token, chain = client
    c.app.state.cfg = SidecarConfig(agent=AgentConfig(autonomy="full", blocked_tools=["cancel_current"]))
    _ask_for_tool_then_text(chain, tool_name="cancel_current", args={})

    c.post(
        "/v1/chat",
        json={"request_id": "req-y", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
              "player_message": "stop", "sim_context": {}},
        headers={"X-SimAI-Token": token},
    )
    # Even if the model asks for it, the resume must reject
    r2 = c.post(
        "/v1/tools/result",
        json={"request_id": "req-y", "results": {"t1": {"status": "cancelled"}}},
        headers={"X-SimAI-Token": token},
    )
    assert r2.status_code == 403, r2.text
