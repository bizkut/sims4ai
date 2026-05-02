# SimAI — Installation & Setup

This is the canonical install guide. It covers Linux, macOS, native Windows, and **WSL2 + Sims 4 on Windows** (the most common dev layout). For architecture, see [`init.md`](init.md). For when something breaks, see [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md).

---

## What you're installing

Two cooperating processes:

| Process | Where it runs | What it does |
|---|---|---|
| **`simai-sidecar`** | Your host OS (Linux/macOS/Windows/WSL) | FastAPI app, LLM calls, memory, autonomy gating, audit log. Listens on `127.0.0.1:8765`. |
| **`SimAI.ts4script`** | Inside The Sims 4 (Windows or macOS) | Collects live Sim state, posts to the sidecar, renders replies. |

They communicate over `127.0.0.1` with a shared token in `~/.simai/token`. No data leaves the machine unless you configure a cloud LLM (Anthropic / OpenAI-compatible).

## Prerequisites

| Need | Why | Where to get it |
|---|---|---|
| **Python 3.12** | Sidecar runtime | `uv` (recommended), `pyenv`, or your distro's package manager |
| **Python 3.7** (build only) | Sims 4 ships its own Python 3.7 and only loads `.pyc` files compiled against that version | [python.org/downloads/release/python-3717](https://www.python.org/downloads/release/python-3717/) — install on whatever machine runs `build.py` |
| **`uv`** | Lockless Python project tool used by the Makefile | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **The Sims 4** | Obvious | Steam, EA App, or Origin |
| **Anthropic API key** _(if cloud)_ | Default sidecar config uses Anthropic | https://console.anthropic.com |
| **Ollama** _(if local)_ | Local-first LLM | https://ollama.com — then `ollama pull llama3.1:8b` |

> **Why two Python versions?** The sidecar uses modern features (Pydantic v2, FastAPI, LangGraph) that need 3.12. The in-game mod runs inside Sims 4's locked-down Python 3.7. They have nothing to share at runtime; they just both need to exist on the build machine.

---

## Install — Linux / macOS (everything local)

If The Sims 4 runs on the same machine as the sidecar — i.e., macOS native, or a hypothetical Linux Sims 4 install — this is the straightforward path.

### 1. Clone and install

```bash
git clone <repo-url> simsai && cd simsai
uv venv .venv
source .venv/bin/activate
uv pip install -e ".[simplemem]" --group dev
```

Or use the Makefile:

```bash
make install
```

### 2. Configure

```bash
make init      # writes ~/.simai/sidecar.toml + token
```

Edit `~/.simai/sidecar.toml` to suit your providers:

```toml
[llm]
chain                  = ["anthropic"]    # or ["ollama", "anthropic"] for local-first
confirm_paid_fallback  = false

[llm.providers.anthropic]
model     = "claude-sonnet-4-6"
api_key   = "${ANTHROPIC_API_KEY}"
timeout_s = 20

[memory]
provider = "simplemem"   # or "none" if you skip the simplemem extra

[agent]
autonomy = "suggest"     # off | observe | suggest | semi | full
```

For an OpenAI-compatible endpoint, use `openai` in the chain and point `base_url` at the provider's `/v1` API:

```toml
[llm]
chain = ["openai"]

[llm.providers.openai]
model          = "gpt-4o-mini"
base_url       = "https://api.openai.com/v1"
api_key        = "${OPENAI_API_KEY}"
timeout_s      = 20
supports_tools = true
is_paid        = true
```

For local OpenAI-compatible servers, set `base_url` to their local `/v1` URL. If that model or server does not support tool calls, set `supports_tools = false`; SimAI will skip it for autonomous tool-use turns and fall through to the next eligible provider in the chain.

To see the exact prompt messages sent to the selected LLM provider and the model response in the sidecar console and `~/.simai/sidecar.log`, opt in explicitly:

```toml
[logging]
audit_llm_io = true
```

These logs can include player text, Sim context, recalled memories, tool results, and model output.

### 3. Provide credentials

Create a `.env` file at the repo root (gitignored):

```env
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
```

The Makefile passes this to `uv run` automatically. If you'd rather export keys in your shell, do `export ANTHROPIC_API_KEY=...` or `export OPENAI_API_KEY=...` instead.

### 4. Health check + run

```bash
make doctor    # Python, config, port, provider chain, mods folder
make run       # leave running while you play
```

`doctor` should report `anthropic: ok` and find your Mods folder. `run` prints `Uvicorn running on http://127.0.0.1:8765`.

### 5. Build and install the mod

In a separate terminal:

```bash
make install-mod
```

This:
- Locates Python 3.7,
- Compiles `sims4_ai_mod/ai_sim_mod/*.py` to `.pyc`,
- Packages into `SimAI.ts4script`,
- Copies it to your Mods folder.

### 6. Enable in-game

Open The Sims 4 → **Game Options → Other**:
- ✅ **Custom Content and Mods**
- ✅ **Script Mods Allowed**

Apply, then **fully quit** the game (script mods only attach at startup) and **relaunch from Steam**.

### 7. Verify

In-game: load any household, **Ctrl+Shift+C**, then:
```
ai.help
ai.status
ai.chat hello
```

You should see help text, then a status block (`anthropic: ok`), then an in-character reply both in the cheat console and as a notification dialog.

---

## Install — WSL2 (sidecar) + Sims 4 on Windows

This is what most dev machines look like. The sidecar runs in WSL; Sims 4 is a Windows binary; they cooperate via WSL2's automatic localhost forwarding.

### 1. Clone in WSL and install

```bash
git clone <repo-url> ~/simsai && cd ~/simsai
make install
```

### 2. Make `~/.simai` visible to both sides

Sims 4 (running on Windows) reads `~/.simai/token` and `~/.simai/port`. On Windows, `~` is `%USERPROFILE%` = `C:\Users\<you>\`. We want the sidecar (running in WSL) to write to a path Windows sees too.

Set `SIMAI_HOME` to the Windows-side `.simai`:

```bash
echo "export SIMAI_HOME=/mnt/c/Users/<your-windows-user>/.simai" >> ~/.bashrc
source ~/.bashrc
```

Now both processes read/write the same `token`/`port`/`sidecar.toml`/`sidecar.log`.

### 3. Configure

```bash
make init
```

Edit `$SIMAI_HOME/sidecar.toml` (which is also `C:\Users\<you>\.simai\sidecar.toml`) the same way as the Linux/macOS instructions above. Put your `.env` at the WSL repo root.

### 4. Disable OneDrive backup of Documents — IMPORTANT

This is the single most common reason script mods fail to load on modern Windows.

**Symptom:** Sims 4's in-game Mods dialog lists `SimAI.ts4script`, but cheat commands silently do nothing. No `lastException.txt`. No errors anywhere.

**Cause:** OneDrive wraps every file under `Documents\` in NTFS reparse-point placeholders, even when "Always keep on this device" is on. Sims 4's script-mod loader rejects reparse-point files. Junctions and symlinks don't help — the loader bails on the directory itself if it's a reparse point.

**Fix:**
1. Right-click the **OneDrive cloud icon** in the Windows system tray.
2. **Settings → Sync and backup → Manage backup**.
3. Toggle **Documents** OFF, click **Stop backup**.

After that, `C:\Users\<you>\Documents\` is a real local folder again. Existing files stay in `C:\Users\<you>\OneDrive\Documents\` as an archive.

### 5. Health check

```bash
make doctor
```

Confirms it found the new local Mods path: `C:\Users\<you>\Documents\Electronic Arts\The Sims 4\Mods` (the Makefile auto-detects).

### 6. Run sidecar

```bash
make run
```

WSL2's default localhost forwarding routes `127.0.0.1:8765` requests from Windows-side processes (i.e., Sims 4) into WSL automatically. **No firewall config or `0.0.0.0` binding is needed.**

> **Verify localhost forwarding works:** from Windows PowerShell, run `Test-NetConnection -ComputerName 127.0.0.1 -Port 8765`. If TcpTestSucceeded is `True`, you're set. If not, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md#wsl2-network).

### 7. Build the mod

```bash
make install-mod
```

`build.py` invokes Windows-side Python 3.7 (visible from WSL via `/mnt/c/`) to produce the `.pyc` files, then packs and copies to your Mods folder. The Makefile auto-detects the destination path; override with `MODS_DIR=` if needed.

### 8. Enable in-game and verify

Same as the Linux/macOS section — Game Options → Other → both checkboxes, fully restart, `ai.help` then `ai.status` then `ai.chat hello`.

---

## Install — Native Windows (PowerShell)

Identical to the Linux/macOS path, but Python 3.7 must already be installed (which it is, since you needed it for the build step anyway). Use Git Bash or PowerShell. The Makefile assumes a Unix-like shell — on Windows native, run the underlying commands directly:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[simplemem]"
$env:ANTHROPIC_API_KEY = "sk-ant-..."
simai-sidecar init
simai-sidecar run
```

In a second terminal:

```powershell
cd sims4_ai_mod
python build.py
copy SimAI.ts4script "$env:USERPROFILE\Documents\Electronic Arts\The Sims 4\Mods\"
```

**Same OneDrive caveat applies.** If `Documents\` is OneDrive-redirected, disable backup as in WSL step 4.

---

## Day-to-day operations

### Reference (Makefile targets)

```bash
make help            # show all targets
make run             # start sidecar (foreground)
make doctor          # full health check
make status          # ping live sidecar's /v1/status
make logs            # tail sidecar log
make stop            # kill running sidecar(s)
make build-mod       # rebuild SimAI.ts4script (recompiles .pyc)
make install-mod     # build-mod + copy into Sims 4 Mods folder
make uninstall-mod   # remove from Mods folder
make test            # run pytest
make check           # lint + typecheck + tests
make clean           # remove build artefacts
make clean-data      # wipe ~/.simai data dir (memory, port, log) keep token + config
```

### After editing the sidecar code

Just `Ctrl+C` and `make run` again. Editable install means edits take effect on the next launch without reinstalling.

### After editing the in-game mod

```bash
make install-mod    # rebuilds .pyc, repacks, copies
```

Then **fully restart The Sims 4** — script mods only attach at game startup.

### Cheat commands

| Command | What it does |
|---|---|
| `ai.chat <message>` | Send a message to the active Sim |
| `ai.hey` | Sim greets you for the first time |
| `ai.status` | Provider chain health + Sim live state |
| `ai.reset` | Clear this session's chat history |
| `ai.forget [session\|sim\|save\|all]` | Clear long-term memory |
| `ai.autonomy <off\|observe\|suggest\|semi\|full>` | Set autonomy level (live; persisted) |
| `ai.iacted` | Hint that you just acted (priority-lock the next 10s; auto-fires too) |
| `ai.help` | Show this list in-game |

### Autonomy levels (what the Sim can actually do)

| Level | Capabilities |
|---|---|
| `off` | Chat only — no tool calls. |
| `observe` | + `get_needs`, `get_relationships`, `get_inventory`, `get_lot_objects`, `get_world_time` (read-only). |
| `suggest` | + `propose_action` (thought-bubble suggestions; player decides). |
| `semi` | + `queue_interaction`, `move_to`, `say_to` (self-affecting actions). |
| `full` | + `cancel_current` (the Sim can override its own queue). |

Hard-coded never-tools (cannot be called regardless of level): `delete_sim`, `kill`, `add_to_household`, `set_money`, `motherlode`, `set_skill_level`, `set_career_level`, `shell`, `exec`, `fs_write`, `fs_delete`, `http_get`, `http_post`.

---

## Provider chain options

`[llm].chain` is an ordered list of providers. The chain is tried in order; first healthy provider with the right capabilities wins.

```toml
chain = ["ollama", "anthropic"]   # local-first with cloud fallback (default)
chain = ["anthropic"]              # cloud-only
chain = ["ollama"]                 # offline-only (autonomy >suggest needs Ollama tool support — probed at runtime)
```

A circuit breaker opens after 3 failures from a provider and re-tries after 60s. `confirm_paid_fallback = true` blocks fallback to a paid provider after a local provider failure (forces an explicit config change instead of silent billing).

The Ollama tool-capability probe queries `/api/show` on first chain use and unlocks tool calls only when the model advertises `tools` (e.g. `llama3.1:8b`, `qwen2.5`, `mistral-nemo`). Probe failures default to text-only (today's behavior).

---

## Memory options

```toml
[memory]
provider        = "simplemem"   # or "none" (session-only)
share_household = false         # true = household-scoped memory shared across Sims
```

`simplemem` requires the `simplemem` extra: `uv pip install -e ".[simplemem]"`. With `share_household = true`, conversations with one Sim become recallable by other Sims in the same household.

`retention_days = 90` in `[memory.providers.simplemem]` prunes scopes whose most recent write predates the cutoff; set to `0` to keep forever.

---

## When something breaks

[`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) — full list of failure modes we've debugged, with symptoms and remedies.

The first thing to try is always:

```bash
make doctor
```

It checks Python version, config validity, token perms, port availability, provider health, and Mods folder location.
