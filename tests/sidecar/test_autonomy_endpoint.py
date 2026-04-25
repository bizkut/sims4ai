from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.llm.base import ProviderHealth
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
    return TestClient(app), token


def test_set_autonomy_updates_cfg(client):
    c, token = client
    r = c.post("/v1/config/autonomy", json={"level": "full"}, headers={"X-SimAI-Token": token})
    assert r.status_code == 200, r.text
    assert r.json()["level"] == "full"
    s = c.get("/v1/status", headers={"X-SimAI-Token": token})
    assert s.json()["autonomy"] == "full"


def test_set_autonomy_rejects_invalid(client):
    c, token = client
    r = c.post("/v1/config/autonomy", json={"level": "godmode"}, headers={"X-SimAI-Token": token})
    assert r.status_code == 422


def test_set_autonomy_persists_to_disk_when_configured(client, tmp_simai_home: Path):
    c, token = client
    c.app.state.cfg.agent.persist_runtime_changes = True
    c.post("/v1/config/autonomy", json={"level": "semi"}, headers={"X-SimAI-Token": token})
    contents = (tmp_simai_home / "sidecar.toml").read_text()
    assert 'autonomy = "semi"' in contents
