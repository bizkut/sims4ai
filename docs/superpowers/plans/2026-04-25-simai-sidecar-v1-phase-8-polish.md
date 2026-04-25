# SimAI Sidecar v1 — Phase 8: Polish (forget, autonomy, doctor, error model, docs)

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 7 — Safety Rails & Audit](2026-04-25-simai-sidecar-v1-phase-7-safety.md) · **Next:** _(end — see index for self-review)_

## Phase 8 — Polish (forget, autonomy, doctor, error model, docs)

**Goal (TRD §11.2 step 8):** Round out the player-facing surface — `ai.forget` and `ai.autonomy` cheats, `/v1/config/autonomy` endpoint, `simai-sidecar doctor`, friendly error rendering in the `.ts4script`, and a top-level README pointing at the install steps in `docs/init.md`.

**Checkpoint:** A new player can follow the README, run `simai-sidecar init/run`, build the `.ts4script`, type `ai.help` in-game, and see the full command list including `ai.forget` and `ai.autonomy`. `simai-sidecar doctor` self-tests the install.

### Task 8.1: `ai.autonomy` cheat + `/v1/config/autonomy` endpoint

**Files:**
- Modify: `src/simai_sidecar/server.py` — add `/v1/config/autonomy`
- Modify: `sims4_ai_mod/ai_sim_mod/http_client.py` — `post_autonomy` already exists from Phase 3
- Modify: `sims4_ai_mod/ai_sim_mod/main.py` — `cmd_autonomy`
- Test: `tests/sidecar/test_autonomy_endpoint.py`
- Test: `tests/ts4script/test_main.py` — extend with cmd_autonomy

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_autonomy_endpoint.py`:
```python
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.llm.base import ProviderHealth
from simai_sidecar.server import build_app


@pytest.fixture
def client(tmp_simai_home: Path, monkeypatch):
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
    # New status reflects it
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
```

- [ ] **Step 2: Implement endpoint in `src/simai_sidecar/server.py`**

Add the model:
```python
class AutonomyRequest(BaseModel):
    level: AutonomyLevel
```
(import `AutonomyLevel` from `.config`)

Add the endpoint:
```python
    @app.post("/v1/config/autonomy")
    async def set_autonomy(
        body: AutonomyRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> dict:
        _require_token(x_simai_token)
        cfg = app.state.cfg
        cfg.agent.autonomy = body.level
        if cfg.agent.persist_runtime_changes:
            from .config import get_simai_home
            import tomli_w
            path = get_simai_home() / "sidecar.toml"
            existing = path.read_text() if path.exists() else ""
            new = _replace_autonomy_in_toml(existing, body.level)
            path.write_text(new)
        return {"ok": True, "level": body.level}
```

Add the helper at module scope:
```python
import re

_AUTONOMY_RE = re.compile(r'^(\s*autonomy\s*=\s*).*$', re.MULTILINE)

def _replace_autonomy_in_toml(toml_text: str, level: str) -> str:
    if _AUTONOMY_RE.search(toml_text):
        return _AUTONOMY_RE.sub(rf'\1"{level}"', toml_text, count=1)
    # No prior key — append a [agent] block if needed
    if "[agent]" in toml_text:
        return toml_text.replace("[agent]\n", f'[agent]\nautonomy = "{level}"\n', 1)
    return toml_text + f'\n[agent]\nautonomy = "{level}"\n'
```

- [ ] **Step 3: Run sidecar tests**

```bash
uv run pytest tests/sidecar/test_autonomy_endpoint.py -v
```
Expected: 3 passed.

- [ ] **Step 4: Add `ai.autonomy` cheat in `main.py`**

In `sims4_ai_mod/ai_sim_mod/main.py`:
```python
@sims4.commands.Command("ai.autonomy", command_type=sims4.commands.CommandType.Live)
def cmd_autonomy(level=None, _connection=None):
    if level is None or level not in ("off", "observe", "suggest", "semi", "full"):
        show_cheat_output("[SimAI] usage: ai.autonomy <off|observe|suggest|semi|full>", _connection)
        return
    try:
        resp = http_client.post_autonomy({"level": level})
        show_cheat_output("[SimAI] autonomy: %s" % resp.get("level", level), _connection)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)
```

- [ ] **Step 5: Run all tests**

```bash
uv run pytest -v
```
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add src/simai_sidecar/server.py sims4_ai_mod/ai_sim_mod/main.py tests/sidecar/test_autonomy_endpoint.py
git commit -m "feat(sidecar+ts4script): runtime autonomy override via cheat + endpoint"
```

### Task 8.2: `ai.forget` cheat with scope arg

**Files:**
- Modify: `sims4_ai_mod/ai_sim_mod/main.py`
- Already-implemented endpoint: `/v1/reset` accepts `scope = "session" | "sim" | "save" | "all"`

- [ ] **Step 1: Add `ai.forget` to `main.py`**

```python
@sims4.commands.Command("ai.forget", command_type=sims4.commands.CommandType.Live)
def cmd_forget(scope="sim", _connection=None):
    if scope not in ("session", "sim", "save", "all"):
        show_cheat_output("[SimAI] usage: ai.forget [session|sim|save|all]", _connection)
        return
    sim_info = get_active_sim_info()
    sim_id = str(getattr(sim_info, "sim_id", "0")) if sim_info else "0"
    body = {"sim_id": sim_id, "save_id": _derive_save_id(), "scope": scope}
    try:
        http_client.post_reset(body)
        show_cheat_output("[SimAI] memory cleared (scope=%s)." % scope, _connection)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)
```

Update `cmd_help` to list the new commands:
```python
    lines = [
        "=" * 40,
        "  SimAI cheat commands",
        "=" * 40,
        "  ai.chat <msg>          - Chat with active Sim",
        "  ai.hey                 - Sim greets you",
        "  ai.status              - Provider chain + Sim live data",
        "  ai.reset               - Clear session history",
        "  ai.forget [scope]      - Clear long-term memory (sim|save|all)",
        "  ai.autonomy <level>    - off|observe|suggest|semi|full",
        "  ai.iacted              - Hint that you just acted (priority lock)",
        "  ai.help                - Show this help",
        "=" * 40,
    ]
```

- [ ] **Step 2: Run all tests**

```bash
uv run pytest -v
```
Expected: all green.

- [ ] **Step 3: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/main.py
git commit -m "feat(ts4script): ai.forget cheat with scope; updated ai.help"
```

### Task 8.3: `simai-sidecar doctor`

**Files:**
- Modify: `src/simai_sidecar/cli.py` — replace `cmd_doctor` stub with the real implementation
- Test: `tests/sidecar/test_doctor.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_doctor.py`:
```python
from pathlib import Path

from simai_sidecar.cli import cmd_doctor


def test_doctor_runs_and_returns_zero(tmp_simai_home: Path, capsys, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    rc = cmd_doctor([])
    out = capsys.readouterr().out
    assert "Python:" in out
    assert "SIMAI_HOME:" in out
    assert "config:" in out
    # Doctor returns 0 even if some checks fail; it just reports.
    assert rc == 0


def test_doctor_reports_when_token_missing(tmp_simai_home: Path, capsys):
    # No init was run, so no token file.
    cmd_doctor([])
    out = capsys.readouterr().out
    assert "token" in out.lower()
```

- [ ] **Step 2: Implement `cmd_doctor`**

Replace the stub in `src/simai_sidecar/cli.py`:
```python
def cmd_doctor(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="simai-sidecar doctor")
    parser.parse_args(argv)

    import platform
    import socket
    import sys as _sys

    print("SimAI sidecar — doctor")
    print("─" * 40)
    print(f"Python:       {platform.python_version()} ({_sys.executable})")
    home = get_simai_home()
    print(f"SIMAI_HOME:   {home}")

    cfg_path = home / "sidecar.toml"
    print(f"config:       {cfg_path} ({'exists' if cfg_path.exists() else 'MISSING'})")
    token_path = home / "token"
    print(f"token:        {token_path} ({'exists' if token_path.exists() else 'MISSING — run `simai-sidecar init`'})")
    if token_path.exists():
        import os, stat
        if os.name == "posix":
            mode = stat.S_IMODE(token_path.stat().st_mode)
            print(f"  perms:      0o{mode:o} {'(ok)' if mode == 0o600 else '(WARNING: not 0600)'}")

    try:
        cfg = load_config()
        print(f"chain:        {cfg.llm.chain}")
        print(f"memory:       {cfg.memory.provider}")
        print(f"autonomy:     {cfg.agent.autonomy}")
    except Exception as e:  # noqa: BLE001
        print(f"config load:  FAILED — {e}")
        return 0

    # Port check
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", cfg.network.port))
        port_status = "free"
    except OSError:
        port_status = "in use (will fall back upward)"
    finally:
        s.close()
    print(f"port {cfg.network.port}:    {port_status}")

    # Provider connectivity (best-effort)
    import asyncio
    from .llm.builder import build_chain

    async def _check():
        try:
            chain = build_chain(cfg.llm)
            for h in await chain.health():
                tag = "ok" if h.healthy else f"fail — {h.last_error}"
                print(f"  {h.name:<10} {tag}")
        except Exception as e:  # noqa: BLE001
            print(f"  chain build failed: {e}")
    asyncio.run(_check())

    # Mods folder detection
    import platform as _p
    sysname = _p.system()
    candidates: list[Path] = []
    if sysname == "Windows":
        candidates.append(Path.home() / "Documents" / "Electronic Arts" / "The Sims 4" / "Mods")
    elif sysname == "Darwin":
        candidates.append(Path.home() / "Documents" / "Electronic Arts" / "The Sims 4" / "Mods")
    else:
        candidates.append(Path.home() / "Documents" / "Electronic Arts" / "The Sims 4" / "Mods")
    for c in candidates:
        if c.exists():
            print(f"mods folder:  {c} (found)")
            break
    else:
        print(f"mods folder:  not found at {candidates[0]} — install The Sims 4 first")

    print("─" * 40)
    print("done.")
    return 0
```

- [ ] **Step 3: Run tests**

```bash
uv run pytest tests/sidecar/test_doctor.py -v
```
Expected: 2 passed.

- [ ] **Step 4: Commit**

```bash
git add src/simai_sidecar/cli.py tests/sidecar/test_doctor.py
git commit -m "feat(sidecar): simai-sidecar doctor self-check"
```

### Task 8.4: Friendly error rendering in `.ts4script`

The Phase 6 `cmd_chat` already routes `SimAIClientError`s to a generic `_handle_client_error`. Phase 8 makes the rendering match TRD §8.5 — in-character for transient errors, technical for setup errors.

**Files:**
- Modify: `sims4_ai_mod/ai_sim_mod/main.py`
- Test: `tests/ts4script/test_error_rendering.py`

- [ ] **Step 1: Write failing test**

`tests/ts4script/test_error_rendering.py`:
```python
"""Verifies that error codes from the sidecar are rendered with player-friendly text."""
from __future__ import annotations

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


def test_render_messages_table():
    # Stub sims4.commands and friends so main.py can import on host Python
    commands_mod = types.ModuleType("sims4.commands")
    commands_mod.output = lambda *a, **k: None
    commands_mod.Command = lambda *a, **k: (lambda fn: fn)
    commands_mod.CommandType = type("CT", (), {"Live": "live"})
    sys.modules["sims4"] = types.ModuleType("sims4")
    sys.modules["sims4.commands"] = commands_mod
    sys.modules["services"] = types.ModuleType("services")
    for n in ("sims", "sims.sim_info", "statistics", "statistics.commodity",
              "ui", "ui.ui_dialog_notification", "sims4.localization"):
        if n not in sys.modules:
            sys.modules[n] = types.ModuleType(n)
    sys.modules["sims.sim_info"].SimInfo = type("SI", (), {})
    sys.modules["statistics.commodity"].Commodity = type("C", (), {})

    import importlib
    import ai_sim_mod.main as m
    importlib.reload(m)

    assert "sidecar isn't running" in m.render_friendly_error("SIDECAR_UNREACHABLE", "x", None)
    assert "token mismatch" in m.render_friendly_error("AUTH_TOKEN_MISMATCH", "x", None)
    assert "brain feels foggy" in m.render_friendly_error("PROVIDER_CHAIN_EXHAUSTED", "x", None)
    assert "brain is overloaded" in m.render_friendly_error("RATE_LIMITED", "x", None).lower() or \
           "overloaded" in m.render_friendly_error("RATE_LIMITED", "x", None).lower()
    # Unknown code falls back to the raw message
    assert "raw thing" in m.render_friendly_error("WHATEVER", "raw thing", None)
```

- [ ] **Step 2: Implement `render_friendly_error` in `main.py`**

```python
_FRIENDLY_ERRORS = {
    "SIDECAR_UNREACHABLE": "🔌 SimAI sidecar isn't running. Start `simai-sidecar run` and try again.",
    "AUTH_TOKEN_MISMATCH": "🔑 SimAI token mismatch. Run `simai-sidecar init` to regenerate.",
    "PROVIDER_CHAIN_EXHAUSTED": "*my brain feels foggy, Player — try in a second*",
    "RATE_LIMITED": "*Ugh, my brain is overloaded… try again in a sec.*",
    "TIMEOUT": "*…sorry, I spaced out. Ask again?*",
    "TOOL_BLOCKED": "*I'm not allowed to do that right now.*",
    "PLAYER_PRIORITY_LOCK": "*you just told me to do something — let me finish first.*",
}


def render_friendly_error(code, message, hint):
    if code in _FRIENDLY_ERRORS:
        return _FRIENDLY_ERRORS[code]
    return message
```

Replace `_handle_client_error`:
```python
def _handle_client_error(err, _connection):
    text = render_friendly_error(getattr(err, "code", "SIMAI_CLIENT_ERROR"), str(err), getattr(err, "hint", None))
    show_cheat_output("[SimAI] %s" % text, _connection)
    if getattr(err, "hint", None):
        show_cheat_output("[SimAI] hint: %s" % err.hint, _connection)
```

- [ ] **Step 3: Run tests**

```bash
uv run pytest tests/ts4script/test_error_rendering.py -v
```
Expected: 1 passed.

- [ ] **Step 4: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/main.py tests/ts4script/test_error_rendering.py
git commit -m "feat(ts4script): friendly error rendering by code"
```

### Task 8.5: Replace top-level `README.md` with a player-facing intro

**Files:**
- Modify: `README.md` — replace the empty file

- [ ] **Step 1: Write the README**

`/home/ubuntu/simsai/README.md`:
```markdown
# SimAI

Talk to your Sims. They talk back.

A Sims 4 script mod that connects your active Sim to a real LLM (Anthropic, Ollama, Gemini, OpenAI-compatible — your pick). Your Sim becomes self-aware, references its actual game state, remembers past conversations, and — if you let it — can act on its own.

## How it works

Two processes, one click:

- **`SimAI.ts4script`** lives in your Sims 4 Mods folder. It collects your active Sim's live data (mood, needs, traits, queued interactions, household funds) and renders the AI's replies as in-game notifications.
- **`simai-sidecar`** runs on your machine alongside the game. It owns the model calls, memory, autonomy gating, and tool execution.

They talk over `127.0.0.1` with a shared token. No data leaves your machine unless you explicitly use a cloud LLM provider.

## Install

See **[`docs/init.md`](docs/init.md) §14** for the full step-by-step install guide.

Quick version:

```bash
pip install simai-sidecar
simai-sidecar init      # writes ~/.simai/sidecar.toml + token
# (optional) install Ollama and `ollama pull llama3.1:8b` for fully offline play
simai-sidecar run       # leave running while you play

# in a separate terminal, build and install the mod
cd sims4_ai_mod
python build.py         # produces SimAI.ts4script
# copy SimAI.ts4script to:
#   Windows:  Documents\Electronic Arts\The Sims 4\Mods\
#   macOS:    ~/Documents/Electronic Arts/The Sims 4/Mods/
```

In Sims 4 → Game Options → Other → enable **Custom Content and Mods** ✅ + **Script Mods Allowed** ✅. Restart the game. Open the cheat console (Ctrl+Shift+C) and type `ai.help`.

## Cheat commands

| Command                         | What it does                                                |
| ------------------------------- | ----------------------------------------------------------- |
| `ai.chat <message>`             | Send a message to your active Sim                           |
| `ai.hey`                        | Sim greets you for the first time                           |
| `ai.status`                     | Provider chain health + Sim live state                      |
| `ai.reset`                      | Clear this session's chat history                           |
| `ai.forget [sim\|save\|all]`    | Clear long-term memory                                      |
| `ai.autonomy <level>`           | `off \| observe \| suggest \| semi \| full`                 |
| `ai.iacted`                     | Hint that you just acted (priority-lock the next 10s)       |
| `ai.help`                       | Show this list                                              |

## Architecture

See **[`docs/init.md`](docs/init.md)** for the full TRD: pluggable LLM chain (Ollama → Anthropic by default), pluggable memory (SimpleMem default; Mem0/Supermemory/none alternates), five-level autonomy with strict tool gating in the sidecar, safety rails (rate limit, player-priority lock, never-tools, audit log), and the wire protocol over `127.0.0.1`.

## Troubleshooting

```bash
simai-sidecar doctor
```

Reports: Python version, port availability, Ollama reachability, Anthropic key validity, mods folder detection, recent errors.

## License

MIT.
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: top-level README pointing at install guide and cheat commands"
```

### Task 8.6: Update `sims4_ai_mod/build.py` manifest message

**Files:**
- Modify: `sims4_ai_mod/build.py` — refresh the closing instructions to match the v1 install path

- [ ] **Step 1: Replace the trailing print block in `build.py`**

Replace the lines from `print(f"\nNext steps:")` through the end of `build()`:
```python
    print(f"\n✅ Built {OUTPUT_FILE} ({file_count} files)")
    print(f"\nNext steps:")
    print(f"  1. On your host: `pip install simai-sidecar` (one-time)")
    print(f"  2. `simai-sidecar init` then `simai-sidecar run`")
    print(f"  3. Copy {OUTPUT_FILE} to your Sims 4 Mods folder:")
    print(f"     Windows: Documents\\Electronic Arts\\The Sims 4\\Mods\\")
    print(f"     macOS:   ~/Documents/Electronic Arts/The Sims 4/Mods/")
    print(f"  4. Enable script mods in Game Options > Other > Script Mods")
    print(f"  5. Restart The Sims 4")
    print(f"  6. In-game: Ctrl+Shift+C → type: ai.hey")
```

- [ ] **Step 2: Commit**

```bash
git add sims4_ai_mod/build.py
git commit -m "docs(ts4script): update build.py instructions for v1 sidecar flow"
```

### Phase 8 Checkpoint

```bash
uv run pytest -v
uv run ruff check .
uv run mypy
```

Expected: tests pass, ruff clean, mypy clean.

**Final reviewable artifact:** A new player can:

1. `pip install simai-sidecar`
2. `simai-sidecar init && simai-sidecar run`
3. Build & install `SimAI.ts4script`
4. Run `ai.help`, `ai.chat`, `ai.autonomy semi`, `ai.forget` — all working end-to-end.
5. Run `simai-sidecar doctor` to self-diagnose.

The TRD's v1 architecture is fully implemented: pluggable LLM chain, pluggable memory, five-level autonomy with strict gating, audit log, friendly error model, install + ops UX.

---


---

> **Next:** _(end — see index for self-review)_ — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
