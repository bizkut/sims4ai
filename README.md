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
python build.py         # produces SimAI.ts4script (Python 3.7 .pyc — required)
# copy SimAI.ts4script to:
#   Windows:  Documents\Electronic Arts\The Sims 4\Mods\
#   macOS:    ~/Documents/Electronic Arts/The Sims 4/Mods/
```

> **Build prerequisite:** Sims 4 ships its own Python 3.7 interpreter and (since
> patch 1.108) only loads pre-compiled `.pyc` files. `build.py` invokes Python
> 3.7 to produce loadable bytecode, so you need it installed once. Grab the
> [Windows installer for 3.7.17](https://www.python.org/downloads/release/python-3717/),
> tick **"Add Python 3.7 to PATH"**, and `build.py` will auto-detect it.

> **OneDrive caveat:** if your Documents folder is OneDrive-redirected (default
> on modern Windows), Sims 4's script-mod loader silently rejects `.ts4script`
> files there because OneDrive wraps everything in reparse-point placeholders.
> Either disable OneDrive backup of Documents (OneDrive Settings → Sync and
> backup → Manage backup → toggle Documents off), or use a Mods folder outside
> OneDrive's purview.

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
