# SimAI — Technical Requirements Document

**Status:** Draft v1.0
**Date:** 2026-04-25
**Scope:** Target architecture (v1) for the SimAI Sims 4 mod, with the current `urllib`-direct prototype (v0.1) called out inline.
**Audience:** Engineers building or extending the mod. End-user install steps are at the end (§14) so this doc doubles as the canonical setup reference.

> **Reading guide.** This is a forward-looking engineering spec. Each section leads with the **target architecture** and uses **`[v0.1]`** call-outs to mark what exists in `sims4_ai_mod/ai_sim_mod/` today, **`[partial]`** for what is implemented but needs replacement, and **`[net-new]`** for what is unbuilt. §11 has the full audit table.

---

## 1. Overview & Goals

SimAI is a Sims 4 script mod that turns the active Sim into a self-aware agent backed by an LLM. The Sim knows it is inside The Sims 4, knows the player is a real human, and reasons over its **live game state** (mood, needs, traits, skills, career, relationships, queued interactions, world clock, household funds) to chat — and, optionally, to act.

### 1.1 Target experience

- Player presses `Ctrl+Shift+C` (PC) / four-trigger combo (console), types `ai.chat <message>`, and gets an in-character reply rendered as a notification dialog.
- The Sim's tone reflects current state: a starving Sim is grumpy, a flirty mood produces flirty replies, a queued `Go To Work` interaction prompts complaints about the player's micromanagement.
- Over time the Sim **remembers** prior conversations across save reloads and references past events ("you removed the pool ladder on day 14, Player. I haven't forgotten.").
- The Sim can be made progressively more autonomous — from chat-only observer to a fully autonomous character that queues its own interactions and ignores the player at will.

### 1.2 Design principles

| Principle | What it means | Why |
|---|---|---|
| **Offline-first** | Local LLM (Ollama) is the default; cloud APIs are an opt-in fallback | The player runs Sims 4 on their own machine. Routing every conversation through a SaaS breaks privacy and the offline guarantee. |
| **Pluggable everything** | LLM provider, memory backend, agent framework — all swappable behind interfaces | The model and memory landscape moves quarterly. Hard-coded vendors age badly. |
| **Two processes, clean split** | `.ts4script` collects state & renders UI; sidecar runs the agent | The Sims 4 sandbox is Python 3.7, stdlib-only, no `pip`. Heavy frameworks (LangGraph, FastAPI, model SDKs) cannot run in-game. |
| **Safe by default** | Default autonomy is `suggest`. Destructive tools never bound. Player input always wins. | An AI mod that fights the player's clicks or breaks saves gets uninstalled. |
| **Configurable, not opinionated** | Five autonomy levels, four memory providers, a configurable provider chain | Players have wildly different appetites for "agentic." Meet them where they are. |

### 1.3 Non-goals

- Modifying the player's save format or replacing EA's persistence
- Multiplayer / shared Sim worlds
- Voice synthesis (deferred to roadmap §15)
- Replacing in-game cheats (`motherlode`, `bb.moveobjects`); the agent only gets read access plus a curated, level-gated tool surface

---

## 2. Scope

### 2.1 v1 (this document)

- Sidecar service (`simai-sidecar`) with FastAPI + LangGraph + pluggable provider chains
- LLM providers: Ollama, Anthropic, OpenAI-compatible, Gemini; ordered fallback chain with circuit breaker
- Memory providers: SimpleMem (default), Mem0, Supermemory, `none`; per-`(player, save, sim)` keying
- Five autonomy levels with strict tool gating in the sidecar
- Versioned HTTP wire protocol over `127.0.0.1` with shared-secret auth
- `.ts4script` rewritten as a thin context collector + notification renderer + tool executor
- Player-facing install via `pip install simai-sidecar` + manual launch
- Cheat commands: `ai.chat`, `ai.hey`, `ai.status`, `ai.reset`, `ai.forget`, `ai.autonomy`, `ai.help`

### 2.2 v1.5 (deferred, see §15)

- Bundled `SimAI.exe` / `SimAI.app` PyInstaller launcher
- Multimodal memory (Omni-SimpleMem) ingesting in-game screenshots
- Multi-Sim awareness (household-shared agent scope by default)
- Mod-manager integration (CurseForge / The Sims Resource manifest)

### 2.3 Out of scope

- Distributing model weights; the player provisions Ollama / cloud keys themselves
- Hosted multi-tenant deployment of the sidecar
- Mobile/console support (Sims 4 script mods are PC/Mac only)

---

## 3. System Architecture

```
┌──────────────────────────── Player's Machine ────────────────────────────┐
│                                                                          │
│  ┌─── The Sims 4 (game process, sandboxed Python 3.7) ────┐              │
│  │                                                        │              │
│  │   ┌─ SimAI.ts4script ──────────────────────────────┐   │              │
│  │   │                                                │   │              │
│  │   │  cheat cmds ──► sim_context (live game data)   │   │              │
│  │   │                       │                        │   │              │
│  │   │                       ▼                        │   │              │
│  │   │  http_client (urllib) ──► POST /v1/chat ──────┼───┼──┐           │
│  │   │                       ▲                        │   │  │           │
│  │   │  chat_ui ◄──── reply / tool_calls[]            │   │  │ HTTP      │
│  │   │  tool_executor ──► POST /v1/tools/result ─────┼───┼──┤ 127.0.0.1 │
│  │   └────────────────────────────────────────────────┘   │  │ :8765     │
│  └────────────────────────────────────────────────────────┘  │           │
│                                                              │           │
│  ┌─── simai-sidecar (host Python 3.10+, FastAPI/Uvicorn) ─◄──┘           │
│  │                                                          │            │
│  │   FastAPI router ──► LangGraph state machine             │            │
│  │                       │                                  │            │
│  │                       ├─► recall   (MemoryProvider)      │            │
│  │                       ├─► plan     (decide tool/reply)   │            │
│  │                       ├─► model    (LLMProvider chain) ──┼──► Ollama │
│  │                       │                                  │     │      │
│  │                       │                                  │     ▼      │
│  │                       │                                  │   Anthropic│
│  │                       ├─► tools    (round-trip to game)  │   Gemini   │
│  │                       └─► consolidate (MemoryProvider)   │   OpenAI…  │
│  │                                                          │            │
│  │   Storage:  ~/.simai/{sidecar.toml, token, sidecar.log}  │            │
│  │             ~/.simai/data/memory/  (SimpleMem LanceDB+SQLite)         │
│  └──────────────────────────────────────────────────────────┘            │
└──────────────────────────────────────────────────────────────────────────┘
```

**Responsibility split:**

| Concern | `.ts4script` (in-game) | `simai-sidecar` (host) |
|---|---|---|
| Cheat-console binding | ✓ | ✗ |
| Live game-state read (Sim, household, world) | ✓ (only place it's possible) | ✗ |
| In-game UI (notifications, dialogs) | ✓ | ✗ |
| Tool **execution** (read needs, queue interactions) | ✓ | ✗ |
| HTTP client | ✓ (`urllib`) | ✗ |
| Conversation orchestration / prompt assembly | ✗ | ✓ |
| Model selection, retries, fallback | ✗ | ✓ |
| Memory recall & consolidation | ✗ | ✓ |
| Tool **decision** (which tool to call, with what args) | ✗ | ✓ |
| Autonomy gating, rate limits, safety rails | ✗ | ✓ |

The split is enforced by the wire protocol (§8): the sidecar never imports Sims 4 modules; the `.ts4script` never imports `anthropic`, `langgraph`, `simplemem`, or any third-party package.

---

## 4. Sidecar (FastAPI + LangGraph)

The sidecar is a single Python package, `simai_sidecar`, exposed as the `simai-sidecar` console script.

### 4.1 Process model

- **Server:** Uvicorn, single worker, async loop
- **Bind:** `127.0.0.1:<port>`; `<port>` defaults to 8765, falls back upward to 8775 on conflict; chosen port written to `~/.simai/port`
- **Auth:** every request must carry `X-SimAI-Token: <token>`; token generated on `simai-sidecar init` and stored in `~/.simai/token` (mode 0600). Both sides read from the same path.
- **Reverse-proxy / remote access:** disabled by default. `[network] allow_remote = true` in config opts in and warns at startup.

### 4.2 LangGraph state machine

```
            ┌────────────┐
   request ─►   recall   │  ── MemoryProvider.search(scope, query) ──► top-k memories
            └─────┬──────┘
                  ▼
            ┌────────────┐
            │   plan     │  ── decide: chat-only? tool call? finalize?
            └─────┬──────┘
            ┌─────┴──────────────────────────┐
            ▼                                ▼
       ┌──────────┐                    ┌──────────┐
       │  model   │                    │  tools   │  ── return tool_calls[] to game
       └─────┬────┘                    └─────┬────┘     wait for /v1/tools/result
             │                               │          (loop back to plan)
             └───────────────┬───────────────┘
                             ▼
                       ┌────────────┐
                       │consolidate │  ── MemoryProvider.add(scope, turns, facts)
                       └─────┬──────┘
                             ▼
                          response
```

State (Pydantic):

```python
class AgentState(BaseModel):
    request_id: UUID
    scope: MemKey                          # (player_id, save_id, sim_id)
    autonomy: Literal["off","observe","suggest","semi","full"]
    sim_context: SimContext                # snapshot from .ts4script
    player_message: str | None             # None for ai.hey
    history: list[Turn]                    # last N turns from session memory
    recalled: list[Memory]                 # filled by `recall`
    pending_tool_calls: list[ToolCall]     # filled by `plan`/`model`, drained by `tools`
    tool_results: dict[str, Any]           # filled by /v1/tools/result
    final_reply: str | None
    provider_used: str | None
    audit: list[AuditEntry]
```

**Why LangGraph and not a hand-rolled loop:** the tool round-trip (sidecar plans → game executes → sidecar resumes) is naturally a graph with cycles. LangGraph's checkpointed state lets us pause at `tools`, persist `pending_tool_calls` keyed by `request_id`, and resume when `/v1/tools/result` arrives — without rebuilding our own state machine.

**Migration from v0.1 [partial]:** today's `llm_client.py` is a flat `_make_api_call` with an in-memory list. Lift its conversation history into `AgentState.history`, replace the `urllib` POST with `LLMProvider.generate(...)`, wrap with the four nodes above.

### 4.3 Package layout (target)

```
simai_sidecar/
├── __init__.py
├── __main__.py              # python -m simai_sidecar → simai-sidecar run
├── cli.py                   # `init`, `run`, `doctor`, `logs`
├── server.py                # FastAPI app, routers, auth middleware
├── config.py                # Pydantic Settings, sidecar.toml loader
├── agent/
│   ├── graph.py             # LangGraph build_graph()
│   ├── nodes.py             # recall, plan, model, tools, consolidate
│   ├── prompts.py           # BASE_PERSONALITY, recall/consolidate prompts
│   └── state.py             # AgentState, Turn, Memory, ToolCall
├── llm/
│   ├── base.py              # LLMProvider Protocol, capability flags
│   ├── chain.py             # ordered fallback + circuit breaker
│   ├── ollama.py
│   ├── anthropic.py
│   ├── openai_compat.py     # also covers Together/Groq/OpenRouter/vLLM/LM Studio
│   ├── gemini.py
│   └── langchain_adapter.py # wrap any BaseChatModel as LLMProvider
├── memory/
│   ├── base.py              # MemoryProvider Protocol, MemKey
│   ├── simplemem.py         # default
│   ├── mem0.py
│   ├── supermemory.py
│   └── none.py              # session-only, no persistence
├── tools/
│   ├── registry.py          # autonomy → tool set mapping
│   └── schemas.py           # JSONSchema for each tool, shared with .ts4script
└── observability/
    ├── logging.py           # rotating file + stdout
    └── audit.py             # tool-call audit log
```

---

## 5. LLM Provider Layer

### 5.1 Interface

```python
class LLMProvider(Protocol):
    name: str
    supports_tools: bool
    supports_streaming: bool

    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float = 20.0,
    ) -> AssistantMessage: ...

    async def health(self) -> ProviderHealth: ...
```

`AssistantMessage` is a discriminated union of `TextReply | ToolCallReply`. Providers without tool-use support must raise `CapabilityError` if `tools` is non-empty so the chain skips them.

### 5.2 Built-in adapters

| Adapter | Backend | Tool-use | Streaming | Notes |
|---|---|---|---|---|
| `ollama` | `http://localhost:11434/api/chat` | Model-dependent (Llama 3.1, Qwen2.5 ✓; smaller models ✗) | ✓ | Default. Fully offline. |
| `anthropic` | Anthropic Messages API | ✓ (native) | ✓ | Recommended fallback. Use `claude-sonnet-4-6` for fast/cheap, `claude-opus-4-7` for max quality. |
| `openai_compat` | Any `/v1/chat/completions` | Server-dependent | ✓ | Covers Together, Groq, OpenRouter, vLLM, LM Studio. |
| `gemini` | Google Generative AI | ✓ | ✓ | Cheap and fast; good budget cloud option. |
| `langchain_adapter` | Any `langchain_core.language_models.BaseChatModel` | Inherited | Inherited | Escape hatch for Bedrock, Cohere, Mistral, Vertex without making LangChain a hard dependency. |

**[v0.1]** today: a single hardcoded `urllib` POST to Anthropic with `claude-sonnet-4-20250514` (an outdated model id). Replace with the chain below.

### 5.3 Fallback chain

Configured as an ordered list of provider names. Each request walks the chain; the first provider that returns a successful response wins.

```toml
[llm]
chain = ["ollama", "anthropic"]

[llm.providers.ollama]
model     = "llama3.1:8b"
base_url  = "http://localhost:11434"
timeout_s = 8

[llm.providers.anthropic]
model     = "claude-sonnet-4-6"
api_key   = "${ANTHROPIC_API_KEY}"
timeout_s = 20
```

**Failover triggers** (advance to next provider):

- Connection refused, DNS failure, TLS error
- HTTP 5xx
- HTTP 429 (rate limit)
- Timeout (per-provider `timeout_s`)
- `CapabilityError` (e.g. tool-use needed, current provider doesn't support it)
- Provider-specific "model not loaded" / "cold start" errors

**Not** a failover trigger:

- HTTP 401/403 on the **primary** — surface as `ConfigError` (the user's key is wrong, paid fallback would mask the bug)
- HTTP 400 with a clear "bad input" body — the request itself is broken, retrying elsewhere won't help

**Circuit breaker.** After `N` consecutive failures (default 3), mark the provider cold for `cooldown_s` (default 60) and skip it. Auto-recovers after the window. Prevents a 24s pause (3×8s) on every chat while Ollama is down.

**Capability-aware routing.** When the current turn requires tool-use and the next provider declares `supports_tools = false`, skip it without counting against its circuit breaker.

**Observability.** Every successful response carries the deciding provider:

```
HTTP/1.1 200 OK
X-SimAI-Provider: anthropic
X-SimAI-Chain: ollama:cold(2),anthropic:ok
```

Surfaced to the player by `ai.status`.

**Cost guardrail.** Optional `[llm] confirm_paid_fallback = true`: if Ollama fails and the chain would fall through to a paid provider, the sidecar returns an in-character "*my brain is offline, ask the player to check Ollama*" message instead of silently billing. Off by default (smooth UX); on for strict offline-only setups.

---

## 6. Memory Provider Layer

### 6.1 Interface

```python
MemKey = tuple[str, str, str]   # (player_id, save_id, sim_id)

class MemoryProvider(Protocol):
    name: str

    async def add(
        self,
        key: MemKey,
        messages: list[Turn],
        metadata: dict | None = None,
    ) -> None: ...

    async def search(
        self,
        key: MemKey,
        query: str,
        k: int = 5,
    ) -> list[Memory]: ...

    async def reset(self, key: MemKey, scope: Literal["session","sim","save","all"]) -> None: ...

    async def health(self) -> ProviderHealth: ...
```

### 6.2 Built-in adapters

| Adapter | Storage | Network | Notes |
|---|---|---|---|
| `simplemem` | LanceDB + SQLite (embedded) | None | **Default.** MIT, semantic-lossless compression, ~30× fewer tokens than Mem0 at higher LoCoMo F1, multimodal-capable. |
| `mem0` | Pluggable (Qdrant/Chroma/SQLite-vec) | None for local backends | Largest ecosystem, native LangGraph hooks, three-tier scope model maps cleanly to `(player, save, sim)`. |
| `supermemory` | Hosted SaaS | ✓ (cloud) | Strongest benchmarks (LongMemEval, LoCoMo), but breaks offline guarantee; opt-in for users who want it. |
| `none` | In-process list | None | Session-only, no persistence. Equivalent to today's [v0.1] behavior. Zero setup. |

**Default rationale (SimpleMem):** local LanceDB+SQLite means zero extra infra, the `add_dialogue / ask` API maps 1:1 to chat turns, and 30× token efficiency cashes out as cheaper Anthropic-fallback bills *and* fits inside small Ollama models' tight context windows. Risks: younger project, no native LangGraph adapter (we write the two-node wrapper), pin a known-good version.

### 6.3 Hooks in the agent

- **`recall` node** runs before the model call:
  - `memories = await provider.search(scope, query=player_message or sim_context_summary, k=5)`
  - Memories injected into the system prompt under a `=== YOUR MEMORIES ===` block, ordered by relevance
- **`consolidate` node** runs after the response:
  - Writes `(player_message, sim_reply)` plus extracted salient facts (player named "Daniel", removed pool ladder, queued go-to-work) via `provider.add(scope, ...)`
  - Runs **asynchronously** — does not block the HTTP response. Errors logged, not propagated.

### 6.4 Scope keying

```
player_id  ::= stable hash of OS user + sidecar install id (no PII)
save_id    ::= Sims 4 save GUID, read from active zone
sim_id     ::= sim_info.sim_id (64-bit)
```

- Default isolation: **strict per-Sim**. Sim A cannot recall Sim B's private conversations.
- Optional sharing: `[memory] share_household = true` exposes a household-scoped namespace ("the player is named Daniel") readable by every Sim in that household. Per-Sim private memories remain isolated.
- `autonomy = off` disables both reads and writes.

### 6.5 Forgetting & retention

- `ai.forget` → `provider.reset(scope, "sim")` for the active Sim
- `ai.forget save` → wipe the active save's memories across all Sims
- `ai.forget all` → wipe every memory the sidecar holds for this player
- `[memory.providers.simplemem] retention_days = 90` enforces a hard cap; entries older than the window are pruned on write
- Storage path is documented; players can delete the directory to nuke memory manually

---

## 7. Agent Tool Surface & Autonomy

Autonomy is a runtime dial, not a fixed level. Five levels, each strictly a superset of the previous:

| Level | Read state | Chat reply | Propose actions | Queue interactions | Cancel player's queue |
|---|---|---|---|---|---|
| `off` | ✗ | ✗ | ✗ | ✗ | ✗ |
| `observe` | ✓ | ✓ | ✗ | ✗ | ✗ |
| `suggest` *(default)* | ✓ | ✓ | ✓ | ✗ | ✗ |
| `semi` | ✓ | ✓ | ✓ | ✓ (Sim queue empty + 30s player idle) | ✗ |
| `full` | ✓ | ✓ | ✓ | ✓ | ✓ |

### 7.1 Tool registry (per-level binding)

| Tool | Side that executes | observe | suggest | semi | full |
|---|---|---|---|---|---|
| `get_needs` | game | ✓ | ✓ | ✓ | ✓ |
| `get_relationships` | game | ✓ | ✓ | ✓ | ✓ |
| `get_inventory` | game | ✓ | ✓ | ✓ | ✓ |
| `get_lot_objects` | game | ✓ | ✓ | ✓ | ✓ |
| `get_world_time` | game | ✓ | ✓ | ✓ | ✓ |
| `propose_action(kind, target?)` | game (renders thought-bubble) | ✗ | ✓ | ✓ | ✓ |
| `queue_interaction(kind, target?)` | game | ✗ | ✗ | ✓ (idle-gated) | ✓ |
| `cancel_current()` | game | ✗ | ✗ | ✗ | ✓ |
| `move_to(location)` | game | ✗ | ✗ | ✓ | ✓ |
| `say_to(target_sim, line)` | game | ✗ | ✗ | ✓ | ✓ |

**Tool gating is enforced in the sidecar.** The LangGraph `plan` node is given a *different tool set* per autonomy level — the model literally cannot call tools it doesn't see. A jailbroken prompt cannot reach a tool that wasn't bound.

### 7.2 Hard-coded never-tools

Regardless of level or config, the agent is **never** given:

- `delete_sim`, `kill`, `add_to_household`, `remove_from_household`
- `set_money`, `motherlode`, anything that mutates household funds
- `set_skill_level`, `set_career_level`, anything that bypasses progression
- File-system, shell, or network primitives

If the player wants cheats, they type them themselves. The agent stays inside the gameplay loop.

### 7.3 Safety rails (apply at every level above `observe`)

- **Rate limit.** Max `M` tool calls per minute per Sim. Defaults: `semi` = 6/min, `full` = 12/min. Prevents a runaway loop where the agent cancels and re-queues itself forever.
- **Player-priority lock.** Any player-issued interaction sets a 10s lock during which the agent cannot `cancel_current` or override the queue. Stops the "I clicked the fridge and the Sim immediately walked away" failure mode.
- **Per-tool blocklist.** `[agent] blocked_tools = ["cancel_current"]` overrides the level default. Lets a power user run `full` minus the scariest tools.
- **Audit log.** Every tool call written to `~/.simai/sidecar.log` with timestamp, level, tool, args, result, request_id. Surfaced via `simai-sidecar logs --tools`.
- **Live override.** `ai.autonomy <level>` cheat command POSTs to `/v1/config/autonomy`, takes effect for the next request. Persists across sidecar restarts if `[agent] persist_runtime_changes = true`.

---

## 8. Game ↔ Sidecar Wire Protocol

Versioned JSON over HTTP, `127.0.0.1`-only by default, shared-secret auth.

### 8.1 Endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/v1/chat` | Player message + sim_context → reply or tool_calls |
| `POST` | `/v1/hey` | Unprompted Sim greeting (uses sim_context only) |
| `POST` | `/v1/tools/result` | Game returns the result of a tool the agent asked it to run |
| `POST` | `/v1/reset` | Clear conversation/memory at scope `session\|sim\|save\|all` |
| `POST` | `/v1/config/autonomy` | Live-update autonomy level |
| `GET` | `/v1/status` | Active providers, chain health, autonomy level, memory provider |
| `GET` | `/v1/health` | Liveness check (`{ok, version, uptime_s}`) |

### 8.2 Versioning & evolution

- Path prefix `/v1` is a hard contract; breaking changes go to `/v2`
- Sidecar serves both `/v1` and `/v2` during a deprecation window so the player can upgrade either side independently
- `.ts4script` advertises its protocol version in `X-SimAI-Client: ts4script/1.0`; sidecar responds 426 Upgrade Required if the client is too old

### 8.3 Auth

- `X-SimAI-Token: <token>` required on every endpoint except `/v1/health`
- Token is 32 random bytes, base64url-encoded, generated by `simai-sidecar init` and written to `~/.simai/token` (mode 0600 on POSIX, equivalent ACL on Windows)
- Both sides read from the same path; mismatch returns 401 with a player-friendly hint (`"Token mismatch — run simai-sidecar init"`)

### 8.4 Tool round-trip

Tools execute in the game (only the game has live state). The agent **decides** in the sidecar; the game **runs**.

```
.ts4script                                         simai-sidecar
    │  POST /v1/chat                                     │
    │  {request_id, scope, player_msg, sim_context} ───► │
    │                                                    │  recall → plan → model
    │                                                    │  model wants get_needs()
    │                                                    │  state checkpointed by request_id
    │  ◄─── 200 {request_id,                             │
    │        tool_calls: [{name:"get_needs", args:{}}]}  │
    │                                                    │
    │  execute get_needs() locally                       │
    │                                                    │
    │  POST /v1/tools/result                             │
    │  {request_id, results: {get_needs: {...}}} ──────► │
    │                                                    │  resume graph from checkpoint
    │                                                    │  model produces final reply
    │  ◄─── 200 {request_id, reply: "...",               │
    │        provider: "ollama"}                         │
```

Round-trip cost: <2ms on localhost per batch. Tool calls are batched per turn so a single `plan → tools → plan` cycle handles N read tools at once.

### 8.5 Error model

```json
{
  "error": {
    "code": "PROVIDER_CHAIN_EXHAUSTED",
    "message": "All LLM providers failed. ollama: connection refused. anthropic: 401 invalid_api_key.",
    "hint": "Run `simai-sidecar doctor` to diagnose.",
    "retryable": false
  },
  "request_id": "..."
}
```

Codes the `.ts4script` handles specially:

| Code | In-game rendering |
|---|---|
| `SIDECAR_UNREACHABLE` (no HTTP response) | "🔌 SimAI sidecar isn't running. Run `simai-sidecar run` and try again." |
| `AUTH_TOKEN_MISMATCH` | "🔑 SimAI token mismatch. Run `simai-sidecar init` to regenerate." |
| `PROVIDER_CHAIN_EXHAUSTED` | In-character: "*my brain feels foggy, Player — try in a second*" |
| `RATE_LIMITED` | In-character: "*Ugh, my brain is overloaded… try again in a sec.*" |
| `TIMEOUT` | In-character: "*…sorry, I spaced out. Ask again?*" |

---

## 9. Sims 4 Integration (`.ts4script`)

### 9.1 Constraints

- Bundled Python is **3.7** — no `:=`, no `match`, no `dataclass(slots=True)`
- Standard library only — `urllib`, `json`, `threading`, `os`, `re`. No `requests`, no `httpx`
- The `.ts4script` is a zip file containing the `ai_sim_mod` package; placed in `Documents/Electronic Arts/The Sims 4/Mods/`
- File I/O is restricted to the mod's own folder; no writing outside

### 9.2 Module map

```
ai_sim_mod/
├── __init__.py          # imports main → registers cheat commands
├── config.py            # SIDECAR_URL, TIMEOUT_S — read from sidecar's ~/.simai/port + token
├── main.py              # @sims4.commands.Command bindings
├── sim_context.py       # collects live game state into a dict (NEED_NAMES, mood, traits, skills, careers, relationships, queue, location, clock, funds)
├── http_client.py       # urllib-based POST; reads token from ~/.simai/token; raises typed errors
├── tool_executor.py     # dispatches sidecar tool_calls → local read/write fns → POST /v1/tools/result
└── chat_ui.py           # UiDialogNotification rendering with fallback to UiDialogOkCancel and last-resort cheat-console print
```

**[v0.1] mapping:**

| Today | Target |
|---|---|
| `llm_client.py` (urllib → Anthropic) | **Removed.** Replaced by `http_client.py` (urllib → sidecar). |
| `config.API_KEY`, `config.MODEL` | **Removed.** Sidecar owns model + key config. |
| `config.BASE_PERSONALITY` | **Moved** to `simai_sidecar.agent.prompts`. |
| `sim_context.build_context_string` | **Kept**, but emits structured JSON instead of a markdown block; sidecar formats the prompt. |
| `chat_ui.show_sim_message` | **Kept** with minor cleanup. |
| `main.cmd_chat` / `cmd_hey` / `cmd_status` / `cmd_reset` / `cmd_help` | **Kept** as the cheat surface. |
| (none) | **Net-new:** `tool_executor.py`, `cmd_forget`, `cmd_autonomy`. |

### 9.3 Cheat commands (player-facing)

| Command | Behavior |
|---|---|
| `ai.chat <message>` | POST `/v1/chat`. Renders reply as `UiDialogNotification`. |
| `ai.hey` | POST `/v1/hey`. First-contact greeting. |
| `ai.status` | GET `/v1/status` + locally collected context. Prints provider chain health, autonomy, memory backend, last error. |
| `ai.reset [session\|sim\|save\|all]` | POST `/v1/reset`. Default scope `session`. |
| `ai.forget [sim\|save\|all]` | POST `/v1/reset` with memory-targeting scope. |
| `ai.autonomy <off\|observe\|suggest\|semi\|full>` | POST `/v1/config/autonomy`. |
| `ai.help` | Static help screen. |

### 9.4 Notification rendering

Three-tier fallback (already in `chat_ui.py` [v0.1], kept):

1. `UiDialogNotification` (preferred, expandable popup)
2. `UiDialogOkCancel` (fallback if notification factory fails)
3. `sims4.commands.output(...)` to the cheat console (last resort)

Notification title: `💬 {sim_name} says:`. Body: the reply text, truncated at 600 chars with `…` (Sims 4's notification UI clips longer strings).

---

## 10. Configuration Reference

Single file: `~/.simai/sidecar.toml`. Generated by `simai-sidecar init`, edited by the player.

```toml
# ─── LLM ─────────────────────────────────────────────────────────────
[llm]
chain                  = ["ollama", "anthropic"]   # ordered fallback
confirm_paid_fallback  = false                     # true = refuse cloud unless explicit

[llm.providers.ollama]
model     = "llama3.1:8b"
base_url  = "http://localhost:11434"
timeout_s = 8
circuit_breaker = { failures = 3, cooldown_s = 60 }

[llm.providers.anthropic]
model     = "claude-sonnet-4-6"
api_key   = "${ANTHROPIC_API_KEY}"
timeout_s = 20

[llm.providers.gemini]
model     = "gemini-2.5-flash"
api_key   = "${GEMINI_API_KEY}"
timeout_s = 20

[llm.providers.openai_compat]
model     = "gpt-4o-mini"
api_key   = "${OPENAI_API_KEY}"
base_url  = "https://api.openai.com/v1"
timeout_s = 20

# ─── Memory ──────────────────────────────────────────────────────────
[memory]
provider         = "simplemem"        # simplemem | mem0 | supermemory | none
share_household  = false              # true = exposes household-scoped memory across Sims

[memory.providers.simplemem]
storage_dir       = "~/.simai/data/memory"
llm_provider      = "ollama"          # routes through the LLM chain
embedding_model   = "nomic-embed-text"
modality          = "text"            # text | omni
compression_every = 20
retention_days    = 90

# ─── Agent ───────────────────────────────────────────────────────────
[agent]
autonomy                  = "suggest" # off | observe | suggest | semi | full
persist_runtime_changes   = true      # ai.autonomy survives sidecar restart
blocked_tools             = []        # explicit deny list, applied after level binding

[agent.rate_limits]
suggest = 0
semi    = 6   # tool calls per minute
full    = 12

[agent.player_priority]
lock_window_s = 10                    # after a player click, agent cannot override

# ─── Network ─────────────────────────────────────────────────────────
[network]
host          = "127.0.0.1"
port          = 8765                  # auto-falls-back upward to 8775
allow_remote  = false                 # binding to non-loopback requires explicit opt-in

# ─── Logging ─────────────────────────────────────────────────────────
[logging]
level         = "INFO"                # DEBUG | INFO | WARNING | ERROR
file          = "~/.simai/sidecar.log"
rotation_mb   = 10
keep_files    = 5
audit_tools   = true                  # log every tool call with args
```

---

## 11. Current State (v0.1) → v1 Migration

### 11.1 Audit table

| File / Concept | v0.1 status | v1 disposition |
|---|---|---|
| `sims4_ai_mod/build.py` | ✓ working | Keep, add sidecar version pinning to manifest |
| `sims4_ai_mod/ai_sim_mod/__init__.py` | ✓ | Keep |
| `sims4_ai_mod/ai_sim_mod/config.py` | API key + model + personality string | **Strip** key/model/personality. New file holds only sidecar URL + timeouts. |
| `sims4_ai_mod/ai_sim_mod/main.py` | 5 cheat commands | Keep, add `ai.forget`, `ai.autonomy`. Replace direct LLM call with `http_client` |
| `sims4_ai_mod/ai_sim_mod/llm_client.py` | urllib → Anthropic, in-memory history | **Delete.** Replaced by `http_client.py` (urllib → sidecar). |
| `sims4_ai_mod/ai_sim_mod/sim_context.py` | Builds markdown context string | Keep collection logic; emit JSON; let sidecar format the prompt |
| `sims4_ai_mod/ai_sim_mod/chat_ui.py` | UiDialogNotification with fallbacks | Keep, minor cleanup |
| `simai_sidecar/` package | (does not exist) | **Net-new.** All §4–§7 scope. |
| Memory persistence | None (in-memory list) | SimpleMem default, three alternates |
| Provider abstraction | None (hardcoded Anthropic) | LLMProvider chain |
| Tool-use | None | Five-level autonomy + tool registry |
| Wire protocol | None | `/v1/*` endpoints |
| Auth | API key embedded in `.ts4script` ⚠️ | Local token, key never leaves sidecar |
| Model id | `claude-sonnet-4-20250514` (outdated) | `claude-sonnet-4-6` / `claude-opus-4-7` |

### 11.2 Migration order

1. **Stand up the sidecar shell.** `simai_sidecar` package, FastAPI server, `/v1/health`, `simai-sidecar init/run/doctor`. No agent yet.
2. **LLMProvider chain.** Implement `ollama`, `anthropic`. Wire to a stub `/v1/chat` that just calls `chain.generate(...)` with no memory and no tools. End-to-end smoke test from a curl client.
3. **Port `.ts4script` to talk to the sidecar.** Replace `llm_client.py` with `http_client.py`. Game now goes through the sidecar; functionally equivalent to v0.1.
4. **MemoryProvider.** Add SimpleMem with `recall`/`consolidate` nodes. Gate behind feature flag while validating.
5. **LangGraph state machine.** Wrap chain + memory in graph; add `plan` node. Still no tools.
6. **Tool surface.** Add registry, autonomy levels, `propose_action`, `queue_interaction`, the round-trip in `.ts4script`'s `tool_executor`. Default level stays `observe` until tested.
7. **Safety rails & audit.** Rate limit, player-priority lock, blocked_tools, audit log.
8. **Polish.** `ai.forget`, `ai.autonomy`, `simai-sidecar doctor`, error model, install docs.

Each step is independently shippable; the mod stays usable end-to-end at every step.

---

## 12. Operations

### 12.1 Logging

- `~/.simai/sidecar.log`, rotating at 10MB × 5 keep
- Format: `2026-04-25T18:42:11Z INFO  request_id=… provider=ollama latency_ms=412 tokens=… autonomy=suggest msg="…"`
- Tool calls additionally written to a separate audit stream when `[logging] audit_tools = true`
- `simai-sidecar logs` tails the file; `simai-sidecar logs --tools` filters to audit entries

### 12.2 `simai-sidecar doctor`

Player-facing diagnostic. Runs and prints:

- Python version (≥3.10 required)
- Port availability (8765 → 8775)
- Ollama reachability + `models` list
- Anthropic key validity (no-op completion)
- Mods folder detection on this OS
- `~/.simai/token` permissions
- Last 3 errors from `sidecar.log`

### 12.3 Cost & latency notes

| Provider | Typical first-token | End-to-end (300 tok) | Cost per chat |
|---|---|---|---|
| Ollama 8B (M2 / RTX 3060) | 200–600ms | 2–5s | $0 |
| Ollama 70B (RTX 4090) | 500ms–1.5s | 4–8s | $0 |
| Anthropic Sonnet 4.6 | 400–800ms | 1–2s | ~$0.002 |
| Anthropic Opus 4.7 | 600ms–1.2s | 2–4s | ~$0.015 |
| Gemini 2.5 Flash | 300–600ms | 1–2s | ~$0.0005 |

Numbers are illustrative; the sidecar logs real per-request latencies for the player to inspect.

---

## 13. Security & Privacy

- **Localhost-only by default.** Sidecar binds `127.0.0.1`; remote binding requires explicit `[network] allow_remote = true` and prints a warning at startup.
- **Shared-secret auth.** Every request carries `X-SimAI-Token`. Mismatch returns 401. Prevents another local process or browser tab from POSTing to the agent.
- **API keys never leave the sidecar.** The `.ts4script` knows the localhost URL and the local token only. Cloud provider keys are read from env vars or `~/.simai/sidecar.toml` and never logged.
- **No telemetry.** The sidecar makes no outbound HTTP except to the configured LLM/memory providers.
- **Memory is local and player-controlled.** Default storage is `~/.simai/data/memory/`. `ai.forget all` wipes it. The player can `rm -rf ~/.simai` at any time.
- **Never-tools** (§7.2) prevent the agent from causing destructive game-state changes regardless of jailbreak attempts.
- **Rate limits & player-priority lock** prevent runaway tool loops and queue thrash.
- **Cost guardrail** (`confirm_paid_fallback`) prevents silent SaaS spend if the local model fails.

---

## 14. Installation Guide (Player-Facing)

This is the section to surface in user-facing READMEs and store pages. Steps 1–3 are one-time setup; 4–5 are per-launch.

### Step 1 — Install Python 3.10 or newer (host)

The sidecar runs on **your computer's Python**, not the game's. Download from [python.org](https://www.python.org/downloads/) and check the "Add Python to PATH" box on Windows.

Verify:

```bash
python --version          # should print 3.10+
```

### Step 2 — Install the sidecar

```bash
pip install simai-sidecar
simai-sidecar init
```

`init` writes `~/.simai/sidecar.toml` and a fresh `~/.simai/token`, then prints the path to the config and the next steps.

### Step 3 — Pick your LLM backend

Edit `~/.simai/sidecar.toml`. The defaults use Ollama as primary and Anthropic as fallback.

**Option A — fully offline (Ollama only):**

1. Install [Ollama](https://ollama.com).
2. `ollama pull llama3.1:8b` (or any tool-capable model)
3. Make sure `ollama serve` is running.
4. In `sidecar.toml`, set `chain = ["ollama"]`.

**Option B — cloud only (Anthropic):**

1. Get an API key at [console.anthropic.com](https://console.anthropic.com), add a few dollars of credit.
2. `export ANTHROPIC_API_KEY=sk-ant-…` (or set it as a Windows env var).
3. In `sidecar.toml`, set `chain = ["anthropic"]`.

**Option C — both (recommended):** keep the default `chain = ["ollama", "anthropic"]`. Plays offline when Ollama is up, falls back to Anthropic when it isn't.

Quickly verify everything is wired up:

```bash
simai-sidecar doctor
```

### Step 4 — Build and install the script mod

```bash
cd sims4_ai_mod
python build.py            # produces SimAI.ts4script
```

Copy `SimAI.ts4script` into your Sims 4 Mods folder:

- **Windows:** `%USERPROFILE%\Documents\Electronic Arts\The Sims 4\Mods\`
- **macOS:** `~/Documents/Electronic Arts/The Sims 4/Mods/`

A subfolder is fine (e.g. `Mods/SimAI/`). Then in-game:

1. Open The Sims 4
2. **Game Options → Other** → enable **Custom Content and Mods** ✅ and **Script Mods Allowed** ✅
3. Restart the game

### Step 5 — Launch the sidecar (every play session)

Before playing:

```bash
simai-sidecar run
```

You'll see a banner like:

```
SimAI sidecar v1.0.0
  bound:    http://127.0.0.1:8765
  token:    ~/.simai/token
  llm:      chain=[ollama, anthropic]
  memory:   simplemem (~/.simai/data/memory)
  autonomy: suggest
ready ✓
```

Leave the terminal open. Launch The Sims 4, load a household, select a Sim, open the cheat console (**Ctrl+Shift+C** on PC, all four shoulder triggers on console), and try:

| Command | What it does |
|---|---|
| `ai.hey` | Sim greets you for the first time |
| `ai.chat Hello!` | Send a message |
| `ai.chat Why are you sad?` | Ask about their mood |
| `ai.status` | See the Sim's live data + provider chain health |
| `ai.autonomy semi` | Let the Sim queue its own interactions when you're idle |
| `ai.forget` | Clear this Sim's long-term memory |
| `ai.reset` | Clear this session's chat history |
| `ai.help` | Show all commands |

### Troubleshooting

| Problem | Fix |
|---|---|
| `🔌 SimAI sidecar isn't running` | Start `simai-sidecar run` in a terminal and try the command again |
| `🔑 SimAI token mismatch` | `simai-sidecar init` regenerates the token; rebuild the `.ts4script` if your install is old |
| Cheat commands don't appear | Script Mods Allowed must be **on**, then restart the game once |
| In-character "*my brain feels foggy*" | Provider chain exhausted — run `simai-sidecar doctor` |
| Game crashes on load | Check `Documents/Electronic Arts/The Sims 4/lastException.txt`; usually an unrelated mod conflict |
| No notification popup | The reply still prints in the cheat console as a fallback; the notification UI fails on some EA UI tunings |

---

## 15. Roadmap

### v1.5 — Polish

- **Bundled launcher.** PyInstaller `SimAI.exe` / `SimAI.app`. One-click launch, optional "start The Sims 4 too" toggle, system-tray icon, automatic update check.
- **Multimodal memory.** Switch SimpleMem to Omni mode. Periodic in-game screenshots fed to memory; the Sim can recall "the time the player built me that ugly green wallpaper."
- **Multi-Sim awareness.** Default `share_household = true`. Sims in the same household share a "household" scope (player's name, recent moves) while keeping per-Sim private memories isolated.
- **Streaming replies.** SSE on `/v1/chat`; in-game UI shows a "typing…" indicator and reveals tokens as they arrive.

### v2 — Ecosystem

- **Mod-manager integration.** CurseForge / The Sims Resource manifest with auto-build pipeline.
- **Voice.** Optional TTS (ElevenLabs / piper) on the sidecar; replies played as audio over the game.
- **Multi-mod bus.** Other script mods can subscribe to SimAI events ("Sim is bored", "Sim wants to leave the lot") via a local pub/sub on the sidecar. Lets community modders build behaviors on top of the agent without forking SimAI.

### Explicitly not planned

- Hosted multi-tenant SimAI service (the offline guarantee is the whole point)
- Selling personality packs / paid models (the personality string is config; players edit it freely)
- Replacing EA's save format with an "AI-aware save" (out of scope; we read state, never write to saves)

---

*End of document.*
