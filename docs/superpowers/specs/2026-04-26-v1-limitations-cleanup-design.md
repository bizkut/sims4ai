# SimAI v1.5 — v1 Limitations Cleanup

**Status:** Design
**Date:** 2026-04-26
**Scope:** Two small, orthogonal cleanups that close out the remaining "Known v1 limitations" from the v1 plan.

The v1 plan flagged four limitations. Two are already done in master (`auto-fire ai.iacted` via interaction subscriber, SQLite-backed pending registry). This spec covers the last two:

- **A.** Ollama tool-use capability negotiation (replace hardcoded `supports_tools = False` with a real probe)
- **B.** Opaque, persistent `player_id` (replace the `getpass.getuser()`-derived ID)

---

## A. Ollama capability negotiation

### Problem

[src/simai_sidecar/llm/ollama.py:22](../../../src/simai_sidecar/llm/ollama.py#L22) hardcodes `supports_tools = False`. When the operator runs an Ollama model that *does* support tools (e.g. `llama3.1:8b`, `qwen2.5`, `mistral-nemo`), the chain still skips Ollama for any tool-bearing request and falls through to Anthropic. This silently disables local-first tool use and surprises users.

### Goal

The chain should pick Ollama for tool-bearing requests when the configured Ollama model actually advertises tool support, and skip it (current behaviour) when it doesn't.

### Approach

**Use Ollama's `/api/show` endpoint, which returns a `capabilities` array** (introduced in Ollama 0.5+). If the array contains `"tools"` or `"completion-tools"`, the model supports tool calls. If `capabilities` is missing or doesn't list a tool capability, we conservatively report `False`.

Probe is **lazy and cached for the provider lifetime**: first time `supports_tools` is asked of an `OllamaProvider`, we hit `/api/show`, parse the response, set the attribute, and never re-probe. On probe failure (network, 404, parse error) we leave the attribute at `False` and log a warning.

### Wire-level details

`POST /api/show` with body `{"model": "<model-name>"}` returns (relevant fields only):

```json
{
  "modelfile": "...",
  "parameters": "...",
  "template": "...",
  "details": {...},
  "model_info": {...},
  "capabilities": ["completion", "tools"]
}
```

We treat the model as tool-capable iff the lowercased capability set intersects `{"tools", "tool_use", "completion-tools"}`. (Multiple spellings hedge against Ollama field churn — verified `"tools"` is the current one as of Ollama 0.5.x.)

### Integration point

`ProviderChain.generate` at [chain.py:96](../../../src/simai_sidecar/llm/chain.py#L96) and [chain.py:163](../../../src/simai_sidecar/llm/chain.py#L163) currently does:

```python
if tools and not provider.supports_tools:
    continue
```

We need this gate to consult a freshly-probed value. Cleanest design: **add an async hook on the provider protocol** that primes capabilities the first time it's needed, then read the attribute as before.

```python
# llm/base.py
class LLMProvider(Protocol):
    ...
    async def probe_capabilities(self) -> None: ...   # default no-op
```

`OllamaProvider.probe_capabilities` performs the `/api/show` call once. `AnthropicProvider.probe_capabilities` is a no-op (its capabilities are static).

`ProviderChain` calls `await provider.probe_capabilities()` once per provider per chain (guarded by an internal `_primed: set[str]`) before the `tools and not provider.supports_tools` check, on both the sync and streaming code paths.

### Failure modes

| Failure | Behaviour |
|---|---|
| `/api/show` returns 404 (older Ollama) | `supports_tools` stays `False`, log INFO once |
| `/api/show` returns 200 but no `capabilities` field | `supports_tools` stays `False`, log INFO once |
| `/api/show` connection error / timeout | `supports_tools` stays `False`, log WARN once |
| `capabilities` includes `"tools"` | `supports_tools = True` |

A failed probe doesn't break the chain — Ollama still serves text-only requests as before. The chain behaves as today (skips Ollama on tool requests) until the probe later succeeds.

### Test plan

- Unit: `test_ollama_probe_capabilities_tools` — `/api/show` mock returns `{"capabilities": ["completion", "tools"]}`, assert `supports_tools is True` after probe.
- Unit: `test_ollama_probe_capabilities_no_tools` — `{"capabilities": ["completion"]}`, assert `False`.
- Unit: `test_ollama_probe_missing_capabilities_field` — old Ollama response without `capabilities`, assert `False`, no exception.
- Unit: `test_ollama_probe_connection_error` — httpx mock raises, assert `False`, no exception, warning logged.
- Unit: `test_ollama_probe_caches` — probe twice, assert `/api/show` called once.
- Chain: `test_chain_picks_ollama_when_capabilities_unlock_tools` — chain with Ollama → Anthropic, Ollama probe says `tools`; chain selects Ollama for a tool-bearing request.
- Chain: `test_chain_skips_ollama_when_probe_says_no_tools` — same as before; Anthropic wins.

---

## B. Opaque persistent `player_id`

### Problem

[sims4_ai_mod/ai_sim_mod/main.py:25-31](../../../sims4_ai_mod/ai_sim_mod/main.py#L25) derives `player_id = "player-" + getpass.getuser()`. Two issues:

1. **PII leak:** the OS username ends up in memory rows and audit logs. Some users use real names as their OS username.
2. **No cohabitation differentiation:** two humans sharing one OS account get the same `player_id`, so memory at `share_household=true` (and even `scope=player`) merges across them with no knob to fix it.

### Goal

A stable, opaque, non-PII `player_id` that:
- Persists across sidecar restarts and Sims 4 reloads.
- Is unique per Sims 4 install on a given OS account.
- Allows a human-managed override for cohabiting players sharing one OS account.
- Loses no existing memory after the upgrade *for the common case* (most users have one OS account = one human).

### Approach

**Persist a UUIDv4 to `~/.simai/player_id` on first run.** `getuser()` is dropped entirely — no PII in the new ID. The file's mode is 0600.

```
~/.simai/player_id          # one-line text file: "player-<32-char hex>"
```

Resolution order, in `_derive_player_id()`:

1. `$SIMAI_PLAYER_ID` env var → used verbatim if set (cohabitation override).
2. File `~/.simai/player_id` exists → read and return.
3. Generate `player-<uuid4().hex>`, write to file (0600), return.

Module-level cache so we resolve once per process.

### Backwards compatibility

Existing `simplemem` rows are keyed `(player-<getuser>, save-<id>, sim-<id>)`. After upgrade those rows become orphaned — recall queries with the new opaque ID won't find them.

We will document this as a one-time memory reset on upgrade. **A migration helper is out of scope for v1.5** — v1's `ai.forget` cheat already gives players the ability to clear if anything looks weird, and the alternative (sidecar-side cross-key lookup with the legacy ID) is a multi-week-of-tech-debt risk just to preserve early-adopter conversation history. The migration cost is one player-visible round of forgetting, no data loss in the destructive sense.

### Module layout

New file `sims4_ai_mod/ai_sim_mod/player_id.py`. Python 3.7, stdlib only:

```python
# pseudocode
def get_player_id() -> str:
    if cached: return cached
    env = os.environ.get("SIMAI_PLAYER_ID")
    if env: cached = env; return cached
    p = Path.home() / ".simai" / "player_id"
    if p.exists(): cached = p.read_text().strip(); return cached
    p.parent.mkdir(parents=True, exist_ok=True)
    new_id = "player-" + uuid.uuid4().hex
    p.write_text(new_id); os.chmod(p, 0o600)
    cached = new_id; return cached
```

`main.py:_derive_player_id` becomes a one-liner: `return player_id.get_player_id()`.

### Failure modes

| Failure | Behaviour |
|---|---|
| `~/.simai` is on a read-only filesystem | Generate UUID in memory, log warning, don't persist (subsequent process restart re-rolls — acceptable for an unusual setup) |
| File exists but is empty / corrupted | Treat as missing, generate fresh UUID, overwrite file |
| `SIMAI_PLAYER_ID` env var is empty string | Treat as unset (fall through to file/generate) |

### Test plan

- Unit (pytest, even though file is in `sims4_ai_mod/`): `test_player_id_generates_and_persists` — empty `~/.simai`, call once, assert file exists with `player-<32hex>`. Call again, assert same value, file unchanged.
- Unit: `test_player_id_reads_existing_file` — pre-write `player-deadbeef`, assert returned verbatim.
- Unit: `test_player_id_env_override_takes_precedence` — set `SIMAI_PLAYER_ID=player-abc`, even with file present, assert returned.
- Unit: `test_player_id_corrupted_file_regenerates` — pre-write empty string, assert new UUID written.
- Unit: `test_player_id_caches_in_process` — patch the file, call twice, assert second call doesn't re-read.
- Integration in main.py test: `test_derive_player_id_uses_player_id_module` — confirm wiring.

### Compatibility constraints

- Must remain Python 3.7 stdlib only (`pathlib`, `uuid`, `os`).
- Must not import any sidecar code (the script runs in the Sims 4 sandbox).
- No log-spam: warnings/info one-shot per process via module guard.

---

## Out of scope

- LangGraph checkpointer for in-process pending registry → already done in master (`SqlitePendingRegistry`).
- Auto-firing `ai.iacted` → already done in master (`interaction_subscriber.py`).
- Cross-OS-account migration tool — adds dependency on sidecar-side enumeration of memory keys; punted.
- Capability negotiation for memory provider models (e.g. embedding capabilities) — separate concern.

---

## Migration / rollout

- The Ollama capability probe is purely additive and silent on failure. No config knobs needed.
- The new `player_id` resets memory continuity for existing users on first run after upgrade. README gets a one-line "v1.5 upgrade note" entry pointing players at `ai.forget all` if their Sim seems to have forgotten things — but in the common case the player just sees fresh starts on next chat.

## Verification gate

Both changes must keep the existing 165-test suite passing. New tests are added in:

- `tests/sidecar/test_llm_ollama.py` (capability probe)
- `tests/sidecar/test_llm_chain.py` (probe-aware chain selection)
- `tests/ts4script/test_player_id.py` (new file)
- `tests/ts4script/test_main.py` (wiring update)
