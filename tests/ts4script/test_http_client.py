"""Tests for the in-game urllib client. Sidecar mocked via http.server."""
from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


@pytest.fixture
def fake_sidecar(monkeypatch, tmp_path):
    """Spin up a tiny HTTP server that records requests, returns canned responses."""
    received = {"requests": []}
    canned = {"response": {"reply": "*waves*", "provider": "ollama", "request_id": "x"}}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_a, **_k):
            pass

        def _read_body(self):
            n = int(self.headers.get("Content-Length", "0") or 0)
            return self.rfile.read(n)

        def do_GET(self):  # /v1/health, /v1/status
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            if self.path == "/v1/health":
                self.wfile.write(json.dumps({"ok": True, "version": "0.1.0", "uptime_s": 1.0}).encode())
            else:
                self.wfile.write(json.dumps({"chain": [], "autonomy": "suggest", "memory_provider": "none"}).encode())

        def do_POST(self):
            body = self._read_body()
            received["requests"].append({
                "path": self.path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": json.loads(body.decode()) if body else {},
            })
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-SimAI-Provider", "ollama")
            self.end_headers()
            self.wfile.write(json.dumps(canned["response"]).encode())

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    home = tmp_path / ".simai"
    home.mkdir()
    (home / "token").write_text("test-token-abc")
    (home / "port").write_text(str(port))
    monkeypatch.setenv("SIMAI_HOME", str(home))

    yield port, received, canned

    server.shutdown()
    t.join(timeout=1)


def test_post_chat_carries_token_and_payload(fake_sidecar, monkeypatch):
    port, received, _ = fake_sidecar
    assert port > 0

    import importlib

    import ai_sim_mod.config as cfg_mod
    import ai_sim_mod.http_client as http_client
    importlib.reload(cfg_mod)
    importlib.reload(http_client)

    body = http_client.post_chat({
        "request_id": "req-1",
        "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
        "player_message": "hi",
        "sim_context": {"sim_name": "Bella"},
    })
    assert body["reply"] == "*waves*"
    assert body["provider"] == "ollama"

    assert len(received["requests"]) == 1
    req = received["requests"][0]
    assert req["path"] == "/v1/chat"
    assert req["headers"]["x-simai-token"] == "test-token-abc"
    assert req["body"]["player_message"] == "hi"


def test_sidecar_unreachable_raises_typed_error(monkeypatch, tmp_path):
    home = tmp_path / ".simai"
    home.mkdir()
    (home / "token").write_text("token-xyz")
    (home / "port").write_text("1")  # nothing listens here
    monkeypatch.setenv("SIMAI_HOME", str(home))

    import importlib

    import ai_sim_mod.config as cfg_mod
    import ai_sim_mod.http_client as http_client
    importlib.reload(cfg_mod)
    importlib.reload(http_client)

    with pytest.raises(http_client.SidecarUnreachable):
        http_client.post_chat({"request_id": "x", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"}})


def test_401_raises_token_mismatch(monkeypatch, tmp_path):
    # Stand up a tiny server that always returns 401
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_a, **_k):
            pass

        def do_POST(self):
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": {"code": "AUTH_TOKEN_MISMATCH", "message": "x", "hint": "y", "retryable": False}, "request_id": None}).encode())

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    home = tmp_path / ".simai"
    home.mkdir()
    (home / "token").write_text("wrong")
    (home / "port").write_text(str(port))
    monkeypatch.setenv("SIMAI_HOME", str(home))

    import importlib

    import ai_sim_mod.config as cfg_mod
    import ai_sim_mod.http_client as http_client
    importlib.reload(cfg_mod)
    importlib.reload(http_client)

    try:
        with pytest.raises(http_client.AuthMismatch):
            http_client.post_chat({"request_id": "x", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"}})
    finally:
        server.shutdown()
        t.join(timeout=1)
