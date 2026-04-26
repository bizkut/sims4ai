# SimAI Sidecar v1 Implementation Plan — Index

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build SimAI v1 — a host-side FastAPI/LangGraph sidecar with pluggable LLM and memory providers, and rewire the existing `.ts4script` to talk to the sidecar instead of calling Anthropic directly.

**Architecture:** Two-process model. The sandboxed in-game `.ts4script` (Python 3.7, stdlib only) collects Sim state and renders UI; the host-side `simai-sidecar` (Python 3.12, FastAPI + LangGraph) runs the agent, talks to LLM and memory backends, and gates tool execution by autonomy level. They communicate over HTTP on `127.0.0.1` with a shared-secret token.

**Tech Stack:** Python 3.12 (sidecar), Python 3.7 (in-game, stdlib only), FastAPI, Uvicorn, Pydantic v2, LangGraph, anthropic SDK, httpx (for Ollama), simplemem, pytest, pytest-asyncio, ruff.

**Spec:** `/home/ubuntu/simsai/docs/init.md`. The 8 phases below correspond 1:1 to TRD §11.2's migration order. Each phase ends with a checkpoint commit you can review before the next phase starts.

---

## Phases (Read-and-Execute Order)

Each file is self-contained: tasks, tests, code, commit commands, end-of-phase checkpoint.

| # | Phase | What lands |
|---|---|---|
| 0 | [Project Setup](2026-04-25-simai-sidecar-v1-phase-0-setup.md) | Real `pyproject.toml`, package skeleton, ruff/mypy/pytest scaffolding |
| 1 | [Sidecar Shell, Config, Auth, CLI](2026-04-25-simai-sidecar-v1-phase-1-shell.md) | FastAPI app, `/v1/health`, config loader, token auth, port fallback, `simai-sidecar init/run` |
| 2 | [LLM Provider Chain](2026-04-25-simai-sidecar-v1-phase-2-llm.md) | `LLMProvider` Protocol, Ollama + Anthropic adapters, fallback chain with circuit breaker, `/v1/chat`, `/v1/status` |
| 3 | [`.ts4script` Port to Sidecar](2026-04-25-simai-sidecar-v1-phase-3-ts4script.md) | `http_client.py` (urllib/Py3.7), JSON `sim_context`, `cmd_chat` posts to sidecar, `llm_client.py` deleted |
| 4 | [Memory Provider Layer](2026-04-25-simai-sidecar-v1-phase-4-memory.md) | `MemoryProvider` Protocol, `none` + `simplemem` adapters, recall/consolidate, `/v1/reset` |
| 5 | [LangGraph State Machine](2026-04-25-simai-sidecar-v1-phase-5-graph.md) | `AgentState`, prompts, `recall→plan→model→consolidate` graph |
| 6 | [Tool Surface & Autonomy Gating](2026-04-25-simai-sidecar-v1-phase-6-tools.md) | Tool schemas, autonomy-gated registry, tool round-trip with park/resume, in-game `tool_executor.py` |
| 7 | [Safety Rails & Audit](2026-04-25-simai-sidecar-v1-phase-7-safety.md) | Rate limiter, player-priority lock, blocked-tools enforcement, JSONL audit log, `/v1/events/player_action` |
| 8 | [Polish](2026-04-25-simai-sidecar-v1-phase-8-polish.md) | `ai.forget`, `ai.autonomy`, `simai-sidecar doctor`, friendly error rendering, top-level README |

**Recommended cadence:** finish a phase, run its checkpoint commands, review the diff, then proceed. Each phase is independently shippable — the mod stays usable end-to-end at every checkpoint.

---

## File Structure (final, after Phase 8)

```
/home/ubuntu/simsai/
├── pyproject.toml                          (root project = simai-sidecar package)
├── README.md
├── docs/init.md                            (TRD; do not modify)
├── sims4_ai_mod/                           (in-game, Python 3.7)
│   ├── build.py                            (KEEP, minor edit in Phase 8)
│   └── ai_sim_mod/
│       ├── __init__.py                     (KEEP)
│       ├── config.py                       (REWRITE in Phase 3)
│       ├── main.py                         (REWRITE in Phase 3, EXTEND in Phase 8)
│       ├── sim_context.py                  (REWRITE in Phase 3 — JSON output)
│       ├── chat_ui.py                      (KEEP, minor cleanup in Phase 3)
│       ├── http_client.py                  (NEW in Phase 3)
│       └── tool_executor.py                (NEW in Phase 6)
│       (DELETE: llm_client.py in Phase 3)
└── src/simai_sidecar/
    ├── __init__.py                         (Phase 0)
    ├── __main__.py                         (Phase 1)
    ├── cli.py                              (Phase 1; doctor in Phase 8)
    ├── server.py                           (Phase 1)
    ├── config.py                           (Phase 1)
    ├── auth.py                             (Phase 1)
    ├── errors.py                           (Phase 1)
    ├── agent/
    │   ├── __init__.py
    │   ├── state.py                        (Phase 5)
    │   ├── graph.py                        (Phase 5)
    │   ├── nodes.py                        (Phase 5; tools node in Phase 6)
    │   └── prompts.py                      (Phase 5)
    ├── llm/
    │   ├── __init__.py
    │   ├── base.py                         (Phase 2)
    │   ├── chain.py                        (Phase 2)
    │   ├── ollama.py                       (Phase 2)
    │   └── anthropic.py                    (Phase 2)
    ├── memory/
    │   ├── __init__.py
    │   ├── base.py                         (Phase 4)
    │   ├── none.py                         (Phase 4)
    │   └── simplemem.py                    (Phase 4)
    ├── tools/
    │   ├── __init__.py
    │   ├── schemas.py                      (Phase 6)
    │   └── registry.py                     (Phase 6; rate limit hooks in Phase 7)
    └── observability/
        ├── __init__.py
        ├── logging.py                      (Phase 1)
        └── audit.py                        (Phase 7)
└── tests/
    ├── conftest.py                         (Phase 0)
    ├── sidecar/                            (Phase 1+ tests)
    └── ts4script/                          (Phase 3+ tests)
```

---

## Conventions Used in This Plan

- **File path syntax:** `file:line` for ranged edits; absolute paths from repo root.
- **Pytest invocation:** `uv run pytest <path> -v` from `/home/ubuntu/simsai`.
- **Commit messages:** Conventional commits (`feat:`, `chore:`, `test:`, `refactor:`).
- **Always TDD:** failing test first, then implementation, then verify pass, then commit.
- **No `git add -A`:** stage specific files. The repo currently has untracked `.gitignore`, `README.md`, `docs/`, `main.py`, `pyproject.toml`, `sims4_ai_mod/`. Phase 0 commits these intentionally; later phases add new paths.
- **Python version split:** sidecar code under `src/simai_sidecar/` is Python 3.12. Code under `sims4_ai_mod/ai_sim_mod/` MUST stay Python 3.7-compatible (stdlib only — no `requests`, no f-string `=`, no `match`, no PEP 604 `X | Y` types).

---

## Self-Review Checklist (run after writing this plan)

This is a quick sanity sweep — fix issues inline, then proceed.

### Spec coverage

| TRD section | Covered by phase |
|---|---|
| §1 Overview / goals | (no code; documented in plan) |
| §3 System architecture | Phases 1, 3 |
| §4 Sidecar (FastAPI + LangGraph) | Phases 1, 5, 6 |
| §5 LLM provider chain | Phase 2 |
| §6 Memory provider layer | Phase 4 |
| §7 Tool surface + autonomy | Phases 6, 7 |
| §8 Wire protocol | Phases 1 (auth), 2 (/v1/chat), 4 (/v1/reset), 6 (/v1/tools/result), 8 (/v1/config/autonomy) |
| §9 .ts4script integration | Phases 3, 6, 8 |
| §10 Configuration reference | Phase 1 |
| §11 Migration from v0.1 | Spine of all 8 phases |
| §12 Operations | Phases 1 (logging), 7 (audit), 8 (doctor) |
| §13 Security & privacy | Phases 1 (token, localhost), 6/7 (gating, rate limit, never-tools), 8 (forget cheat) |
| §14 Install guide | Phase 8 (README + build.py refresh) |
| §15 Roadmap | Out of scope for v1 plan |

### Type & method consistency

- `MemKey = tuple[str, str, str]` — used the same way in `memory/base.py`, `agent/state.py` (via `Scope.as_key()`), `server.py`, and tests. ✓
- `bound_tools(autonomy, blocked_tools) -> list[Tool]` — same signature in `registry.py` and all callers. ✓
- `ChatRequest`/`ChatResponse`/`ToolsResultRequest`/`PlayerActionEvent`/`AutonomyRequest` — all defined once in `server.py`, validated server-side. ✓
- Audit log shape: `{ts, request_id, scope, autonomy, tool, args, result}` — matches between `audit.py`, the gate in `tools_result`, and the test. ✓
- Error codes used by `.ts4script` rendering — `SIDECAR_UNREACHABLE`, `AUTH_TOKEN_MISMATCH`, `PROVIDER_CHAIN_EXHAUSTED`, `RATE_LIMITED`, `TIMEOUT`, `TOOL_BLOCKED`, `PLAYER_PRIORITY_LOCK`. Each code is *raised* somewhere (`ProviderError`, `AuthError`, `ChainExhaustedError`, the gate in `tools_result`) and *rendered* in `_FRIENDLY_ERRORS`. ✓

### Known v1 limitations to flag at handoff

All four resolved in post-v1 commits — see [v1.5 cleanup plan](2026-04-26-v1-limitations-cleanup.md) for the last two.

- ~~**Player-action lock is manual** (`ai.iacted`).~~ Resolved: auto-fires via `Sim.push_super_affordance` hook (commit 954839f).
- ~~**Ollama tool-use disabled by default.**~~ Resolved: `OllamaProvider` probes `/api/show` for capabilities and unlocks tools when the model advertises them (commit 85726df).
- ~~**Memory cross-save isolation** uses string-equality on `(player_id, save_id, sim_id)`.~~ Resolved: opaque UUID `player_id` persisted at `~/.simai/player_id`, with `SIMAI_PLAYER_ID` env-var override for cohabiting players sharing one OS account.
- ~~**Pending registry is in-process.**~~ Resolved: `SqlitePendingRegistry` persists parked state across restarts (commit 6795728).

---

*Index for an 8-phase implementation plan. Start at [Phase 0](2026-04-25-simai-sidecar-v1-phase-0-setup.md).*
