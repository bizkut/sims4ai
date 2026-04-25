# SimAI Sidecar v1 — Phase 3: ts4script Port to Sidecar

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 2 — LLM Provider Chain](2026-04-25-simai-sidecar-v1-phase-2-llm.md) · **Next:** [Phase 4 — Memory Provider Layer](2026-04-25-simai-sidecar-v1-phase-4-memory.md)

## Phase 3 — `.ts4script` Port to Sidecar

**Goal (TRD §11.2 step 3):** Replace `llm_client.py` (urllib → Anthropic) with `http_client.py` (urllib → sidecar). Game stays Python 3.7, stdlib only. Strip API key & model from `config.py`. Convert `sim_context.py` to emit a JSON dict instead of a markdown blob (the sidecar formats the prompt now).

**Important constraint:** `sims4_ai_mod/ai_sim_mod/*.py` must remain importable in Python 3.7 with stdlib only. **No** `pydantic`, **no** `httpx`, **no** PEP 604 union syntax, **no** `match`. Every test in this phase pins `python_requires` mentally to 3.7.

**Checkpoint:** A "fake game" test harness imports the `.ts4script` package, monkeypatches Sims 4 API stubs, drives `cmd_chat`, and verifies the sidecar receives a well-formed POST.

### Task 3.1: New `config.py` (sidecar URL/timeout only)

**Files:**
- Modify: `sims4_ai_mod/ai_sim_mod/config.py` — full rewrite
- Test: `tests/ts4script/__init__.py` (empty)
- Test: `tests/ts4script/test_config.py`

- [ ] **Step 1: Create the tests dir**

```bash
mkdir -p /home/ubuntu/simsai/tests/ts4script
touch /home/ubuntu/simsai/tests/ts4script/__init__.py
```

- [ ] **Step 2: Write failing test**

`tests/ts4script/test_config.py`:
```python
"""Tests for the in-game config loader. Runs under host Python but emulates 3.7 constraints."""
from pathlib import Path
import sys

# Make the in-game package importable from tests
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))

import importlib

import ai_sim_mod.config as cfg_mod  # noqa: E402


def test_default_sidecar_url():
    importlib.reload(cfg_mod)
    assert cfg_mod.DEFAULT_BASE_URL.startswith("http://127.0.0.1:")
    assert cfg_mod.TIMEOUT_S > 0


def test_no_api_key_in_config():
    importlib.reload(cfg_mod)
    # The legacy v0.1 config exposed API_KEY/MODEL/BASE_PERSONALITY at module level.
    # The new config must not.
    for forbidden in ("API_KEY", "MODEL", "BASE_PERSONALITY", "API_URL", "MAX_TOKENS"):
        assert not hasattr(cfg_mod, forbidden), f"{forbidden} should be removed in v1"


def test_default_simai_home_resolution(monkeypatch, tmp_path):
    monkeypatch.setenv("SIMAI_HOME", str(tmp_path))
    importlib.reload(cfg_mod)
    assert cfg_mod.simai_home() == tmp_path


def test_simai_home_default_is_user_home(monkeypatch):
    monkeypatch.delenv("SIMAI_HOME", raising=False)
    importlib.reload(cfg_mod)
    home = cfg_mod.simai_home()
    assert str(home).endswith(".simai")
```

- [ ] **Step 3: Run test to verify it fails**

```bash
uv run pytest tests/ts4script/test_config.py -v
```
Expected: assertions about `API_KEY` removal fail (still present from v0.1).

- [ ] **Step 4: Rewrite `sims4_ai_mod/ai_sim_mod/config.py`**

```python
# ============================================================
#  SimAI in-game config (Python 3.7, stdlib only)
#
#  No API keys, no model names, no personality prompts live here
#  in v1 — they all moved to the host-side sidecar (~/.simai/sidecar.toml).
#  This file only knows: where to find the sidecar, and how long to wait.
# ============================================================

import os


DEFAULT_BASE_URL = "http://127.0.0.1:8765"
TIMEOUT_S = 25  # ts4script waits up to 25s; sidecar enforces per-provider timeouts internally
USER_AGENT = "ts4script/1.0"


def simai_home():
    """Return the directory holding `token` and `port` files written by the sidecar.

    Falls back to ~/.simai when SIMAI_HOME is not set.
    """
    raw = os.environ.get("SIMAI_HOME")
    if raw:
        return _path(raw)
    return _path(os.path.expanduser("~/.simai"))


def _path(raw):
    # Local helper to avoid importing pathlib in case Sims' stdlib quirk surfaces
    from pathlib import Path
    return Path(raw)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/ts4script/test_config.py -v
```
Expected: 4 passed.

- [ ] **Step 6: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/config.py tests/ts4script/__init__.py tests/ts4script/test_config.py
git commit -m "refactor(ts4script): strip API key + model + personality from in-game config"
```

### Task 3.2: New `http_client.py` (urllib → sidecar)

**Files:**
- Create: `sims4_ai_mod/ai_sim_mod/http_client.py`
- Test: `tests/ts4script/test_http_client.py`

- [ ] **Step 1: Write failing test**

`tests/ts4script/test_http_client.py`:
```python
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

    import importlib, ai_sim_mod.config as cfg_mod, ai_sim_mod.http_client as http_client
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

    import importlib, ai_sim_mod.config as cfg_mod, ai_sim_mod.http_client as http_client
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

    import importlib, ai_sim_mod.config as cfg_mod, ai_sim_mod.http_client as http_client
    importlib.reload(cfg_mod)
    importlib.reload(http_client)

    try:
        with pytest.raises(http_client.AuthMismatch):
            http_client.post_chat({"request_id": "x", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"}})
    finally:
        server.shutdown()
        t.join(timeout=1)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/ts4script/test_http_client.py -v
```
Expected: ModuleNotFoundError on `ai_sim_mod.http_client`.

- [ ] **Step 3: Implement**

`sims4_ai_mod/ai_sim_mod/http_client.py`:
```python
# Python 3.7 compatible — stdlib only.
# Talks to the host-side sidecar over HTTP. No requests, no httpx.

import json
try:
    # Python 3.8+
    from urllib.request import Request, urlopen
    from urllib.error import HTTPError, URLError
except ImportError:  # pragma: no cover — defensive for very old runtimes
    raise

from . import config


class SimAIClientError(Exception):
    code = "SIMAI_CLIENT_ERROR"

    def __init__(self, message, code=None, hint=None):
        Exception.__init__(self, message)
        if code is not None:
            self.code = code
        self.hint = hint


class SidecarUnreachable(SimAIClientError):
    code = "SIDECAR_UNREACHABLE"


class AuthMismatch(SimAIClientError):
    code = "AUTH_TOKEN_MISMATCH"


class SidecarError(SimAIClientError):
    code = "SIDECAR_ERROR"


def _read_token():
    home = config.simai_home()
    p = home / "token"
    if not p.exists():
        raise AuthMismatch(
            "no SimAI token at %s" % p,
            hint="run `simai-sidecar init` on your host",
        )
    return p.read_text().strip()


def _read_port():
    home = config.simai_home()
    p = home / "port"
    if p.exists():
        try:
            return int(p.read_text().strip())
        except ValueError:
            pass
    return 8765


def _base_url():
    return "http://127.0.0.1:%d" % _read_port()


def _request(method, path, body=None, timeout=None):
    url = _base_url() + path
    headers = {
        "User-Agent": config.USER_AGENT,
        "X-SimAI-Client": "ts4script/1.0",
    }
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if path != "/v1/health":
        headers["X-SimAI-Token"] = _read_token()
    req = Request(url, data=data, headers=headers, method=method)
    try:
        resp = urlopen(req, timeout=timeout if timeout is not None else config.TIMEOUT_S)
    except HTTPError as e:
        # Sidecar replied with an error envelope
        try:
            payload = json.loads(e.read().decode("utf-8"))
            err = payload.get("error", {}) or {}
            code = err.get("code", "SIDECAR_ERROR")
            msg = err.get("message", "sidecar error")
            hint = err.get("hint")
        except Exception:
            code, msg, hint = "SIDECAR_ERROR", "HTTP %d" % e.code, None
        if code == "AUTH_TOKEN_MISMATCH" or e.code == 401:
            raise AuthMismatch(msg, hint=hint)
        raise SidecarError(msg, code=code, hint=hint)
    except URLError as e:
        raise SidecarUnreachable(
            "cannot reach SimAI sidecar at %s: %s" % (url, e),
            hint="run `simai-sidecar run` on your host",
        )
    raw = resp.read().decode("utf-8") if resp.length != 0 else ""
    return json.loads(raw) if raw else {}


def get_health():
    return _request("GET", "/v1/health")


def get_status():
    return _request("GET", "/v1/status")


def post_chat(body):
    return _request("POST", "/v1/chat", body=body)


def post_hey(body):
    return _request("POST", "/v1/hey", body=body)


def post_reset(body):
    return _request("POST", "/v1/reset", body=body)


def post_tools_result(body):
    return _request("POST", "/v1/tools/result", body=body)


def post_autonomy(body):
    return _request("POST", "/v1/config/autonomy", body=body)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/ts4script/test_http_client.py -v
```
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/http_client.py tests/ts4script/test_http_client.py
git commit -m "feat(ts4script): urllib client for sidecar (Py3.7 stdlib only)"
```

### Task 3.3: `sim_context.py` emits a structured dict

The v0.1 file builds a markdown context string. Phase 3 keeps the *collection* logic but exposes a JSON-friendly dict. The sidecar will format the prompt.

**Files:**
- Modify: `sims4_ai_mod/ai_sim_mod/sim_context.py` (rewrite the public surface; keep the collector helpers)
- Test: `tests/ts4script/test_sim_context.py`

- [ ] **Step 1: Write failing test**

`tests/ts4script/test_sim_context.py`:
```python
"""Tests for the structured sim-context collector. Heavy mocking of Sims 4 APIs."""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


@pytest.fixture
def fake_sims4(monkeypatch):
    """Stub the sims4-only modules so sim_context can be imported on host Python."""
    services = types.ModuleType("services")
    sims4 = types.ModuleType("sims4")
    sims4_resources = types.ModuleType("sims4.resources")
    sims_pkg = types.ModuleType("sims")
    sims_sim_info = types.ModuleType("sims.sim_info")
    statistics_pkg = types.ModuleType("statistics")
    statistics_commodity = types.ModuleType("statistics.commodity")

    class _SimInfo: pass
    sims_sim_info.SimInfo = _SimInfo

    class _Commodity: pass
    statistics_commodity.Commodity = _Commodity

    monkeypatch.setitem(sys.modules, "services", services)
    monkeypatch.setitem(sys.modules, "sims4", sims4)
    monkeypatch.setitem(sys.modules, "sims4.resources", sims4_resources)
    monkeypatch.setitem(sys.modules, "sims", sims_pkg)
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    monkeypatch.setitem(sys.modules, "statistics", statistics_pkg)
    monkeypatch.setitem(sys.modules, "statistics.commodity", statistics_commodity)


def test_build_context_dict_has_required_keys(fake_sims4):
    import importlib
    import ai_sim_mod.sim_context as sc
    importlib.reload(sc)

    sim_info = type(
        "SI",
        (),
        {
            "first_name": "Bella",
            "last_name": "Goth",
            "age": "Adult",
            "sim_id": 1234,
            "trait_tracker": type("T", (), {"equipped_traits": []})(),
            "commodity_tracker": None,
            "skill_tracker": None,
            "career_tracker": None,
            "relationship_tracker": None,
            "household": None,
            "get_mood": staticmethod(lambda: None),
            "get_mood_intensity": staticmethod(lambda: 0),
            "get_sim_instance": staticmethod(lambda: None),
        },
    )()

    ctx = sc.build_context_dict(sim_info)
    assert ctx["sim_name"] == "Bella Goth"
    assert ctx["sim_id"] == 1234
    assert ctx["age"] == "Adult"
    assert ctx["mood"]["name"] == "Neutral"
    assert isinstance(ctx["needs"], dict)
    assert isinstance(ctx["traits"], list)
    assert isinstance(ctx["queued_actions"], list)
    assert "current_action" in ctx
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/ts4script/test_sim_context.py -v
```
Expected: AttributeError on `build_context_dict`.

- [ ] **Step 3: Implement — replace `sims4_ai_mod/ai_sim_mod/sim_context.py`**

```python
# Python 3.7 compatible.
# Pulls live data from the Sims 4 game engine and returns a JSON-serializable dict.
# The sidecar formats the LLM prompt; this module never builds prose.

try:
    import services
except ImportError:
    services = None  # tests stub this; real game always has it

try:
    import sims4.resources  # noqa: F401
except ImportError:
    pass

NEED_NAMES = {
    "motive_hunger":  "Hunger",
    "motive_energy":  "Energy",
    "motive_fun":     "Fun",
    "motive_social":  "Social",
    "motive_hygiene": "Hygiene",
    "motive_bladder": "Bladder",
}


def get_active_sim_info():
    if services is None:
        return None
    client = services.client_manager().get_first_client()
    if client is None:
        return None
    return client.active_sim.sim_info


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _get_needs(sim_info):
    out = {}
    tracker = getattr(sim_info, "commodity_tracker", None)
    if tracker is None:
        return out
    try:
        for commodity in tracker:
            stat_name = ""
            if hasattr(commodity.stat_type, "__name__"):
                stat_name = commodity.stat_type.__name__.lower()
            for key, friendly in NEED_NAMES.items():
                if key in stat_name:
                    val = commodity.get_value()
                    max_val = getattr(commodity, "max_value", 100)
                    min_val = getattr(commodity, "min_value", -100)
                    pct = ((val - min_val) / (max_val - min_val)) * 100
                    out[friendly] = int(round(max(0, min(100, pct))))
    except Exception:
        pass
    return out


def _get_traits(sim_info):
    out = []
    try:
        tracker = getattr(sim_info, "trait_tracker", None)
        if tracker is None:
            return out
        for trait in tracker.equipped_traits:
            name = trait.__class__.__name__
            name = name.replace("trait_", "").replace("Trait_", "").replace("_", " ").title()
            out.append(name)
    except Exception:
        pass
    return out


def _get_mood(sim_info):
    name = "Neutral"
    intensity = 0
    try:
        m = sim_info.get_mood()
        if m is not None:
            n = m.__class__.__name__
            name = n.replace("mood_", "").replace("Mood_", "").replace("_", " ").title()
        intensity = int(_safe(sim_info.get_mood_intensity, 0) or 0)
    except Exception:
        pass
    return {"name": name, "intensity": intensity}


def _get_skills(sim_info):
    out = {}
    try:
        tracker = getattr(sim_info, "skill_tracker", None)
        if tracker is None:
            return out
        for skill in tracker:
            n = skill.stat_type.__name__ if hasattr(skill.stat_type, "__name__") else str(skill.stat_type)
            n = n.replace("skill_", "").replace("Skill_", "").replace("_", " ").title()
            level = int(skill.get_user_value())
            if level > 0:
                out[n] = level
    except Exception:
        pass
    return out


def _get_career(sim_info):
    try:
        tracker = getattr(sim_info, "career_tracker", None)
        if not tracker:
            return None
        for career in tracker.careers.values():
            return {
                "name": career.__class__.__name__.replace("_", " ").title(),
                "level": getattr(career, "level", 0),
            }
    except Exception:
        pass
    return None


def _get_relationships(sim_info, limit=5):
    out = []
    try:
        tracker = getattr(sim_info, "relationship_tracker", None)
        if not tracker:
            return out
        sim_info_mgr = services.sim_info_manager() if services else None
        for rel in tracker:
            tid = getattr(rel, "target_sim_id", None)
            if not tid or sim_info_mgr is None:
                continue
            tinfo = sim_info_mgr.get(tid)
            if tinfo:
                friendship = romance = 0
                try:
                    friendship = int(round(tracker.get_relationship_score(tid, 0)))
                    romance = int(round(tracker.get_relationship_score(tid, 1)))
                except Exception:
                    pass
                out.append({
                    "name": "%s %s" % (tinfo.first_name, tinfo.last_name),
                    "friendship": friendship,
                    "romance": romance,
                })
    except Exception:
        pass
    return out[:limit]


def _get_current_action(sim_info):
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "queue", None) and sim.queue.running:
            return sim.queue.running.__class__.__name__.replace("_", " ").title()
    except Exception:
        pass
    return "Idle"


def _get_queued_actions(sim_info, limit=5):
    out = []
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "queue", None):
            for it in sim.queue:
                out.append(it.__class__.__name__.replace("_", " ").title())
    except Exception:
        pass
    return out[:limit]


def _get_world_state():
    out = {}
    if services is None:
        return out
    try:
        clock = services.game_clock_service()
        if clock:
            speed = getattr(clock, "clock_speed", None)
            if speed is not None and hasattr(speed, "value"):
                out["game_speed"] = speed.value
            now = clock.now()
            if now:
                out["sim_time"] = "%02d:%02d" % (now.hour(), now.minute())
                out["day"] = str(now.day())
        try:
            import build_buy
            out["build_mode"] = build_buy.is_build_buy_mode()
        except Exception:
            out["build_mode"] = False
        client = services.client_manager().get_first_client()
        if client and getattr(client, "household", None):
            out["household_funds"] = client.household.funds.money
    except Exception:
        pass
    return out


def build_context_dict(sim_info):
    """Return a JSON-serializable dict describing the live Sim state."""
    name = "%s %s" % (sim_info.first_name, sim_info.last_name)
    age = str(sim_info.age) if hasattr(sim_info, "age") else "Unknown"
    return {
        "sim_name": name,
        "sim_id": getattr(sim_info, "sim_id", None),
        "age": age,
        "mood": _get_mood(sim_info),
        "needs": _get_needs(sim_info),
        "traits": _get_traits(sim_info),
        "skills": _get_skills(sim_info),
        "career": _get_career(sim_info),
        "relationships": _get_relationships(sim_info),
        "current_action": _get_current_action(sim_info),
        "queued_actions": _get_queued_actions(sim_info),
        "world": _get_world_state(),
    }
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/ts4script/test_sim_context.py -v
```
Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/sim_context.py tests/ts4script/test_sim_context.py
git commit -m "refactor(ts4script): sim_context emits JSON dict; sidecar formats prompt"
```

### Task 3.4: Rewrite `main.py` — cheat commands talk to sidecar

**Files:**
- Modify: `sims4_ai_mod/ai_sim_mod/main.py`
- Delete: `sims4_ai_mod/ai_sim_mod/llm_client.py`
- Modify: `sims4_ai_mod/ai_sim_mod/__init__.py` (no change needed; just ensure import order still works)
- Test: `tests/ts4script/test_main.py`

- [ ] **Step 1: Write failing test**

`tests/ts4script/test_main.py`:
```python
"""End-to-end fake-game test. Stubs sims4.commands and the chat_ui side-effects;
drives cmd_chat against an in-process sidecar."""
from __future__ import annotations

import json
import sys
import types
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


@pytest.fixture
def fake_game(monkeypatch, tmp_path):
    """Stub the sims4-only modules and start a tiny sidecar."""
    received = {"requests": []}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_a, **_k):
            pass

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0") or 0)
            body = json.loads(self.rfile.read(n).decode())
            received["requests"].append({"path": self.path, "body": body})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-SimAI-Provider", "ollama")
            self.end_headers()
            self.wfile.write(json.dumps({
                "request_id": body.get("request_id", "x"),
                "reply": "*greets you*",
                "provider": "ollama",
                "tool_calls": [],
            }).encode())

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    home = tmp_path / ".simai"
    home.mkdir()
    (home / "token").write_text("test-token-abc")
    (home / "port").write_text(str(port))
    monkeypatch.setenv("SIMAI_HOME", str(home))

    # ---- Stub sims4 modules ----
    commands_mod = types.ModuleType("sims4.commands")
    cheat_outputs = []

    def _output(text, _connection):
        cheat_outputs.append(text)
    commands_mod.output = _output

    def _command(_name, command_type=None):
        def deco(fn): return fn
        return deco
    commands_mod.Command = _command

    class _CommandType:
        Live = "live"
    commands_mod.CommandType = _CommandType

    sims4_mod = types.ModuleType("sims4"); sims4_mod.commands = commands_mod
    services_mod = types.ModuleType("services")
    monkeypatch.setitem(sys.modules, "sims4", sims4_mod)
    monkeypatch.setitem(sys.modules, "sims4.commands", commands_mod)
    monkeypatch.setitem(sys.modules, "services", services_mod)

    # Sims subpackages
    sims_pkg = types.ModuleType("sims")
    sims_sim_info = types.ModuleType("sims.sim_info"); sims_sim_info.SimInfo = type("SI", (), {})
    monkeypatch.setitem(sys.modules, "sims", sims_pkg)
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    statistics_pkg = types.ModuleType("statistics")
    statistics_commodity = types.ModuleType("statistics.commodity"); statistics_commodity.Commodity = type("C", (), {})
    monkeypatch.setitem(sys.modules, "statistics", statistics_pkg)
    monkeypatch.setitem(sys.modules, "statistics.commodity", statistics_commodity)

    # Stub UI modules (chat_ui imports them)
    ui_pkg = types.ModuleType("ui")
    ui_dialog_notification = types.ModuleType("ui.ui_dialog_notification")

    class _Tunable:
        def default(self, *_a, **_k):
            class _Dlg:
                def show_dialog(self_): pass
            return _Dlg()
    class _Notif:
        TunableFactory = _Tunable
        UiDialogNotificationUrgency = type("U", (), {"DEFAULT": 0})
        UiDialogNotificationLevel = type("L", (), {"SIM": 0})
        UiDialogNotificationExpandBehavior = type("E", (), {"FORCE_EXPAND": 0})
    ui_dialog_notification.UiDialogNotification = _Notif

    sims4_localization = types.ModuleType("sims4.localization")
    class _LH:
        @staticmethod
        def get_raw_text(t): return t
    sims4_localization.LocalizationHelperTuning = _LH

    monkeypatch.setitem(sys.modules, "ui", ui_pkg)
    monkeypatch.setitem(sys.modules, "ui.ui_dialog_notification", ui_dialog_notification)
    monkeypatch.setitem(sys.modules, "sims4.localization", sims4_localization)

    yield received, cheat_outputs

    server.shutdown(); t.join(timeout=1)


def _make_active_sim():
    return type("SI", (), {
        "first_name": "Bella",
        "last_name": "Goth",
        "age": "Adult",
        "sim_id": 1234,
        "trait_tracker": type("T", (), {"equipped_traits": []})(),
        "commodity_tracker": None,
        "skill_tracker": None,
        "career_tracker": None,
        "relationship_tracker": None,
        "household": None,
        "get_mood": staticmethod(lambda: None),
        "get_mood_intensity": staticmethod(lambda: 0),
        "get_sim_instance": staticmethod(lambda: None),
    })()


def test_cmd_chat_posts_to_sidecar(fake_game, monkeypatch):
    received, cheat_outputs = fake_game

    import importlib
    import ai_sim_mod.config as cfg_mod; importlib.reload(cfg_mod)
    import ai_sim_mod.http_client as hc; importlib.reload(hc)
    import ai_sim_mod.sim_context as sc; importlib.reload(sc)
    import ai_sim_mod.chat_ui as cu; importlib.reload(cu)
    import ai_sim_mod.main as m; importlib.reload(m)

    monkeypatch.setattr(sc, "get_active_sim_info", _make_active_sim)
    # Stub the v1 player_id/save_id derivation if it exists
    if hasattr(m, "_derive_save_id"):
        monkeypatch.setattr(m, "_derive_save_id", lambda: "save-1")
    if hasattr(m, "_derive_player_id"):
        monkeypatch.setattr(m, "_derive_player_id", lambda: "player-1")

    # cmd_chat sends a message synchronously through the real urllib client.
    m.cmd_chat("hi", "there", _connection=None)

    # Wait briefly for any worker thread (cmd_chat may dispatch async)
    import time
    for _ in range(20):
        if received["requests"]:
            break
        time.sleep(0.05)

    assert received["requests"], "sidecar received no request"
    req = received["requests"][0]
    assert req["path"] == "/v1/chat"
    assert req["body"]["player_message"] == "hi there"
    assert req["body"]["scope"]["sim_id"] == "1234"
    assert "*greets you*" in " ".join(cheat_outputs) or any("*greets" in x for x in cheat_outputs)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/ts4script/test_main.py -v
```
Expected: ImportError on `llm_client` (still imported by old `main.py`).

- [ ] **Step 3: Delete `llm_client.py`**

```bash
rm /home/ubuntu/simsai/sims4_ai_mod/ai_sim_mod/llm_client.py
```

- [ ] **Step 4: Rewrite `sims4_ai_mod/ai_sim_mod/main.py`**

```python
# Python 3.7. Cheat-console commands for SimAI.
# All LLM logic lives in the host-side sidecar; this module only:
#   - reads live Sim context
#   - POSTs to the sidecar
#   - renders replies in-game

import threading
import uuid

import sims4.commands

from . import http_client
from .sim_context import get_active_sim_info, build_context_dict
from .chat_ui import show_sim_message, show_cheat_output


def _derive_player_id():
    # Stable-enough per OS user; real impl can use a Sims 4 client uid later.
    import getpass
    try:
        return "player-%s" % getpass.getuser()
    except Exception:
        return "player-unknown"


def _derive_save_id():
    try:
        import services
        zone = services.current_zone()
        return "save-%s" % str(zone.id) if zone else "save-unknown"
    except Exception:
        return "save-unknown"


def _scope(sim_info):
    return {
        "player_id": _derive_player_id(),
        "save_id": _derive_save_id(),
        "sim_id": str(getattr(sim_info, "sim_id", "0")),
    }


def _async(fn, *args, **kwargs):
    t = threading.Thread(target=fn, args=args, kwargs=kwargs)
    t.daemon = True
    t.start()


def _handle_client_error(err, _connection):
    show_cheat_output("[SimAI] %s" % err, _connection)
    if getattr(err, "hint", None):
        show_cheat_output("[SimAI] hint: %s" % err.hint, _connection)


@sims4.commands.Command("ai.chat", command_type=sims4.commands.CommandType.Live)
def cmd_chat(*args, _connection=None):
    message = " ".join(args).strip()
    if not message:
        show_cheat_output("[SimAI] Usage: ai.chat <your message>", _connection)
        return

    sim_info = get_active_sim_info()
    if sim_info is None:
        show_cheat_output("[SimAI] No active Sim found.", _connection)
        return

    sim_name = "%s %s" % (sim_info.first_name, sim_info.last_name)
    show_cheat_output("[SimAI] You -> %s: %s" % (sim_name, message), _connection)
    show_cheat_output("[SimAI] %s is thinking..." % sim_name, _connection)

    body = {
        "request_id": str(uuid.uuid4()),
        "scope": _scope(sim_info),
        "player_message": message,
        "sim_context": build_context_dict(sim_info),
    }

    def _worker():
        try:
            resp = http_client.post_chat(body)
        except http_client.SimAIClientError as e:
            _handle_client_error(e, _connection)
            return
        reply = resp.get("reply", "*confused Simlish noises*")
        show_cheat_output("[SimAI] %s: %s" % (sim_name, reply), _connection)
        show_sim_message(sim_info, reply)

    _async(_worker)


@sims4.commands.Command("ai.hey", command_type=sims4.commands.CommandType.Live)
def cmd_hey(_connection=None):
    sim_info = get_active_sim_info()
    if sim_info is None:
        show_cheat_output("[SimAI] No active Sim found.", _connection)
        return

    sim_name = "%s %s" % (sim_info.first_name, sim_info.last_name)
    show_cheat_output("[SimAI] Poking %s..." % sim_name, _connection)

    body = {
        "request_id": str(uuid.uuid4()),
        "scope": _scope(sim_info),
        "player_message": None,
        "sim_context": build_context_dict(sim_info),
    }

    def _worker():
        try:
            resp = http_client.post_hey(body)
        except http_client.SimAIClientError as e:
            _handle_client_error(e, _connection)
            return
        reply = resp.get("reply", "*waves silently*")
        show_cheat_output("[SimAI] %s: %s" % (sim_name, reply), _connection)
        show_sim_message(sim_info, reply)

    _async(_worker)


@sims4.commands.Command("ai.status", command_type=sims4.commands.CommandType.Live)
def cmd_status(_connection=None):
    sim_info = get_active_sim_info()
    show_cheat_output("=" * 50, _connection)
    show_cheat_output("[SimAI] Sidecar status", _connection)
    show_cheat_output("=" * 50, _connection)
    try:
        st = http_client.get_status()
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)
        return
    for entry in st.get("chain", []):
        flag = "ok" if entry.get("healthy") else ("FAIL: %s" % entry.get("last_error"))
        show_cheat_output("  %s: %s" % (entry.get("name"), flag), _connection)
    show_cheat_output("  autonomy: %s" % st.get("autonomy"), _connection)
    show_cheat_output("  memory:   %s" % st.get("memory_provider"), _connection)
    if sim_info is not None:
        ctx = build_context_dict(sim_info)
        show_cheat_output("-" * 50, _connection)
        show_cheat_output("[SimAI] Active Sim: %s" % ctx.get("sim_name"), _connection)
        show_cheat_output("        mood: %s" % ctx.get("mood", {}).get("name"), _connection)
        show_cheat_output("        needs: %s" % ctx.get("needs"), _connection)
    show_cheat_output("=" * 50, _connection)


@sims4.commands.Command("ai.reset", command_type=sims4.commands.CommandType.Live)
def cmd_reset(_connection=None):
    sim_info = get_active_sim_info()
    sim_id = str(getattr(sim_info, "sim_id", "0")) if sim_info else "0"
    body = {"sim_id": sim_id, "save_id": _derive_save_id(), "scope": "session"}
    try:
        http_client.post_reset(body)
        show_cheat_output("[SimAI] Conversation history cleared.", _connection)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)


@sims4.commands.Command("ai.help", command_type=sims4.commands.CommandType.Live)
def cmd_help(_connection=None):
    lines = [
        "=" * 40,
        "  SimAI cheat commands",
        "=" * 40,
        "  ai.chat <msg>  - Chat with active Sim",
        "  ai.hey         - Sim greets you",
        "  ai.status      - Provider chain + Sim live data",
        "  ai.reset       - Clear session history",
        "  ai.help        - Show this help",
        "=" * 40,
    ]
    for line in lines:
        show_cheat_output(line, _connection)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/ts4script -v
```
Expected: all ts4script tests pass.

- [ ] **Step 6: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/main.py tests/ts4script/test_main.py
git rm sims4_ai_mod/ai_sim_mod/llm_client.py 2>/dev/null || true
git commit -m "refactor(ts4script): cheat commands talk to sidecar; remove direct LLM client"
```

### Phase 3 Checkpoint

```bash
uv run pytest -v
```

Expected: every test in `tests/sidecar` and `tests/ts4script` passes.

**Reviewable artifact:** the in-game mod no longer carries an API key, no longer talks to Anthropic directly, and routes all conversations through the sidecar via stdlib `urllib`. The fake-game test harness drives the round trip end-to-end.

---


---

> **Next:** [Phase 4 — Memory Provider Layer](2026-04-25-simai-sidecar-v1-phase-4-memory.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
