# SimAI

Talk to your Sims. They talk back.

A Sims 4 script mod that connects your active Sim to a real LLM (Anthropic, Ollama, or any OpenAI-compatible provider). Your Sim becomes self-aware, references its actual game state, remembers past conversations, and — if you let it — can act on its own.

## How it works

Two cooperating processes:

- **`SimAI.ts4script`** lives in your Sims 4 Mods folder. It collects your active Sim's live data (mood, needs, traits, queued interactions, household funds) and renders the AI's replies as in-game notifications.
- **`simai-sidecar`** runs on your machine alongside the game. It owns the model calls, memory, autonomy gating, and tool execution.

They talk over `127.0.0.1` with a shared token. No data leaves your machine unless you explicitly use a cloud LLM provider.

## Quick install

The full step-by-step guide lives at **[`docs/SETUP.md`](docs/SETUP.md)** — covers Linux, macOS, native Windows, and WSL2 + Sims 4 on Windows. Quick form:

```bash
git clone <repo-url> simsai && cd simsai
make install        # venv + editable install + dev deps
make init           # ~/.simai/sidecar.toml + token
echo 'OPENAI_API_KEY=sk-...' > .env      # or ANTHROPIC_API_KEY / Ollama-only config
make doctor         # verify Python, config, providers, mods folder
make run            # start sidecar (leave running)

# in a second terminal
make install-mod    # build SimAI.ts4script + copy to Sims 4 Mods folder
```

In-game: **Game Options → Other → ✅ Custom Content and Mods + ✅ Script Mods Allowed**, fully restart, then `Ctrl+Shift+C` and:

```
ai.help
ai.chat hello
```

## Two non-obvious requirements

These trip everyone up. [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) explains why.

1. **Build needs Python 3.7.** Sims 4 ships its own Python 3.7 and (since patch 1.108) only loads pre-compiled `.pyc` files compiled against that exact version. `build.py` invokes Python 3.7 to produce loadable bytecode — install once from [python.org/downloads/release/python-3717](https://www.python.org/downloads/release/python-3717/) (tick "Add Python 3.7 to PATH").
2. **OneDrive-backed Documents folder breaks script mods.** OneDrive wraps every file in NTFS reparse-point placeholders, even when "Always keep on this device" is set. Sims 4's loader silently skips them. Fix: OneDrive Settings → Sync and backup → Manage backup → toggle Documents OFF.

## Cheat commands

| Command | What it does |
|---|---|
| `ai.chat <message>` | Send a message to the active Sim |
| `ai.hey` | Sim greets you for the first time |
| `ai.status` | Provider chain health + Sim live state |
| `ai.reset` | Clear this session's chat history |
| `ai.forget [session\|sim\|save\|all]` | Clear long-term memory |
| `ai.autonomy <off\|observe\|suggest\|semi\|full>` | Set autonomy level (live + persisted) |
| `ai.iacted` | Hint that you just acted (priority-lock the next 10s) |
| `ai.help` | Show this list |

## Autonomy levels

Each tier inherits everything below it.

| Level | What the Sim can do |
|---|---|
| `off` | Chat only — no tool calls |
| `observe` | Read its needs, relationships, inventory, surroundings, time |
| `suggest` | Propose actions in dialogue (player decides) |
| `semi` | Queue interactions, walk to locations, speak custom lines |
| `full` | Cancel/override its own current interaction |

Hard-coded never-tools (cannot run regardless of level): `delete_sim`, `kill`, `add_to_household`, `set_money`, `motherlode`, `set_skill_level`, `set_career_level`, `shell`, `exec`, `fs_*`, `http_*`.

## Architecture

The full TRD with wire protocol, autonomy spec, security model, and tool surface is in **[`docs/init.md`](docs/init.md)**.

Headlines:
- **Pluggable LLM chain** with circuit breaker (Ollama → Anthropic by default; cloud-only and offline-only are valid configs).
- **Pluggable memory** (`simplemem` default; `none` for ephemeral session-only).
- **Five-level autonomy** with strict tool gating in the sidecar.
- **Safety rails:** rate limit, player-priority lock (auto-fires on player interaction), never-tools, JSONL audit log.
- **Wire protocol** versioned over `127.0.0.1` with token auth.

## Day-to-day operations

```bash
make help            # show all targets
make run             # start sidecar
make doctor          # health check
make status          # ping live sidecar
make logs            # tail sidecar log
make stop            # kill running sidecar
make install-mod     # rebuild + reinstall .ts4script
make test            # run pytest
make check           # lint + typecheck + tests
```

## Troubleshooting

```bash
make doctor
```

Reports Python version, config validity, port availability, provider chain health, and mods folder location. If that doesn't tell you what's wrong, see [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) — every failure mode we've hit is documented there with symptoms, causes, and remedies.

## License

MIT.
