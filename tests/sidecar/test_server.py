from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.server import build_app


@pytest.fixture
def client(tmp_simai_home: Path, monkeypatch):
    assert tmp_simai_home.exists()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    token = generate_token()
    app = build_app()
    return TestClient(app), token


def test_health_no_auth_required(client):
    c, _ = client
    r = c.get("/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert "version" in body
    assert "uptime_s" in body


def test_protected_endpoint_requires_token(client):
    c, _ = client
    r = c.post("/v1/reset", json={"sim_id": "1", "save_id": "s", "scope": "session"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "AUTH_TOKEN_MISMATCH"


def test_protected_endpoint_accepts_valid_token(client):
    c, token = client
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={"X-SimAI-Token": token},
    )
    # /v1/reset is stubbed at this phase — accept 200 or 501
    assert r.status_code in (200, 501)


def test_protected_endpoint_rejects_wrong_token(client):
    c, _ = client
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={"X-SimAI-Token": "not-the-real-token"},
    )
    assert r.status_code == 401


def test_old_client_gets_426(client):
    c, token = client
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={
            "X-SimAI-Token": token,
            "X-SimAI-Client": "ts4script/0.9",   # below minimum 1.0
        },
    )
    assert r.status_code == 426
    assert r.json()["error"]["code"] == "CLIENT_TOO_OLD"


def test_current_client_accepted(client):
    c, token = client
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={
            "X-SimAI-Token": token,
            "X-SimAI-Client": "ts4script/1.0",
        },
    )
    # /v1/reset stub at this layer is wired by Phase 4 - should be 200
    assert r.status_code in (200, 501)


def test_unknown_client_passes_through(client):
    c, token = client
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={
            "X-SimAI-Token": token,
            "X-SimAI-Client": "discordbot/0.1",   # unknown name; allow
        },
    )
    assert r.status_code in (200, 501)
