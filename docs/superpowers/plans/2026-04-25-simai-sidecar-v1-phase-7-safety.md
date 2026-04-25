# SimAI Sidecar v1 — Phase 7: Safety Rails & Audit

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 6 — Tool Surface & Autonomy Gating](2026-04-25-simai-sidecar-v1-phase-6-tools.md) · **Next:** [Phase 8 — Polish (forget, autonomy, doctor, error model, docs)](2026-04-25-simai-sidecar-v1-phase-8-polish.md)

## Phase 7 — Safety Rails & Audit

**Goal (TRD §11.2 step 7 + §7.3):** Rate limiter, player-priority lock, blocked-tools enforcement at execution time (defense in depth), audit log writer.

**Checkpoint:** With autonomy `semi`, the agent cannot exceed 6 tool calls/min for one Sim. After a player click, the next 10s of `cancel_current` calls are rejected. Every executed tool is in the audit log with timestamp, args, and result.

### Task 7.1: Rate limiter (token bucket per Sim)

**Files:**
- Create: `src/simai_sidecar/tools/rate_limit.py`
- Test: `tests/sidecar/test_rate_limit.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_rate_limit.py`:
```python
import time

import pytest

from simai_sidecar.tools.rate_limit import RateLimiter


def test_allows_under_limit():
    rl = RateLimiter(rate_per_min=6)
    key = ("p", "s", "1")
    for _ in range(6):
        assert rl.allow(key) is True


def test_rejects_over_limit():
    rl = RateLimiter(rate_per_min=3)
    key = ("p", "s", "1")
    for _ in range(3):
        assert rl.allow(key) is True
    assert rl.allow(key) is False


def test_window_resets_over_time(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    rl = RateLimiter(rate_per_min=2, window_s=1.0)
    k = ("p", "s", "1")
    assert rl.allow(k)
    assert rl.allow(k)
    assert rl.allow(k) is False
    now[0] += 1.5
    assert rl.allow(k) is True


def test_isolated_per_key():
    rl = RateLimiter(rate_per_min=1)
    rl.allow(("p", "s", "1"))
    assert rl.allow(("p", "s", "1")) is False
    assert rl.allow(("p", "s", "2")) is True


def test_zero_rate_disables():
    rl = RateLimiter(rate_per_min=0)
    assert rl.allow(("p", "s", "1")) is True   # 0 = unlimited (off / observe levels)
```

- [ ] **Step 2: Implement**

`src/simai_sidecar/tools/rate_limit.py`:
```python
"""Sliding-window rate limiter keyed by (player, save, sim)."""
from __future__ import annotations

import time
from collections import deque
from collections.abc import Hashable


class RateLimiter:
    def __init__(self, rate_per_min: int, window_s: float = 60.0) -> None:
        self.rate_per_min = rate_per_min
        self.window_s = window_s
        self._events: dict[Hashable, deque[float]] = {}

    def allow(self, key: Hashable) -> bool:
        if self.rate_per_min <= 0:
            return True
        now = time.monotonic()
        bucket = self._events.setdefault(key, deque())
        cutoff = now - self.window_s
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.rate_per_min:
            return False
        bucket.append(now)
        return True
```

- [ ] **Step 3: Run tests**

```bash
uv run pytest tests/sidecar/test_rate_limit.py -v
```
Expected: 5 passed.

- [ ] **Step 4: Commit**

```bash
git add src/simai_sidecar/tools/rate_limit.py tests/sidecar/test_rate_limit.py
git commit -m "feat(sidecar/tools): per-Sim rate limiter"
```

### Task 7.2: Player-priority lock

**Files:**
- Create: `src/simai_sidecar/tools/player_lock.py`
- Test: `tests/sidecar/test_player_lock.py`

The game side notifies the sidecar when the player issues an interaction; the sidecar refuses agent overrides for `lock_window_s` afterward. We add a tiny endpoint `/v1/events/player_action` so the `.ts4script` can post a heads-up; the lock is enforced when the agent tries to call `cancel_current` or the new tool that overrides queues.

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_player_lock.py`:
```python
import time

import pytest

from simai_sidecar.tools.player_lock import PlayerActionLock


def test_lock_starts_inactive():
    lock = PlayerActionLock(window_s=10)
    assert lock.is_locked(("p", "s", "1")) is False


def test_record_engages_lock():
    lock = PlayerActionLock(window_s=10)
    key = ("p", "s", "1")
    lock.record_player_action(key)
    assert lock.is_locked(key) is True


def test_lock_expires(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    lock = PlayerActionLock(window_s=10)
    key = ("p", "s", "1")
    lock.record_player_action(key)
    assert lock.is_locked(key) is True
    now[0] += 11
    assert lock.is_locked(key) is False


def test_isolated_per_key():
    lock = PlayerActionLock(window_s=10)
    lock.record_player_action(("p", "s", "1"))
    assert lock.is_locked(("p", "s", "2")) is False
```

- [ ] **Step 2: Implement**

`src/simai_sidecar/tools/player_lock.py`:
```python
"""Tracks recent player actions to gate agent overrides for `lock_window_s`."""
from __future__ import annotations

import time
from collections.abc import Hashable


class PlayerActionLock:
    def __init__(self, window_s: float) -> None:
        self.window_s = window_s
        self._last: dict[Hashable, float] = {}

    def record_player_action(self, key: Hashable) -> None:
        self._last[key] = time.monotonic()

    def is_locked(self, key: Hashable) -> bool:
        ts = self._last.get(key)
        if ts is None:
            return False
        return (time.monotonic() - ts) < self.window_s
```

- [ ] **Step 3: Run tests**

```bash
uv run pytest tests/sidecar/test_player_lock.py -v
```
Expected: 4 passed.

- [ ] **Step 4: Commit**

```bash
git add src/simai_sidecar/tools/player_lock.py tests/sidecar/test_player_lock.py
git commit -m "feat(sidecar/tools): player-priority lock"
```

### Task 7.3: Audit log writer

**Files:**
- Create: `src/simai_sidecar/observability/audit.py`
- Test: `tests/sidecar/test_audit.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_audit.py`:
```python
from pathlib import Path

from simai_sidecar.observability.audit import AuditLogger


def test_audit_logger_writes_jsonl(tmp_path: Path):
    p = tmp_path / "audit.jsonl"
    a = AuditLogger(path=p, enabled=True)
    a.log(
        request_id="r1",
        scope=("p", "s", "1"),
        autonomy="suggest",
        tool="get_needs",
        args={},
        result={"Hunger": 30},
    )
    lines = p.read_text().splitlines()
    assert len(lines) == 1
    import json
    entry = json.loads(lines[0])
    assert entry["tool"] == "get_needs"
    assert entry["autonomy"] == "suggest"
    assert entry["scope"]["sim_id"] == "1"


def test_audit_logger_disabled_writes_nothing(tmp_path: Path):
    p = tmp_path / "audit.jsonl"
    a = AuditLogger(path=p, enabled=False)
    a.log(
        request_id="r1",
        scope=("p", "s", "1"),
        autonomy="suggest",
        tool="get_needs",
        args={},
        result={},
    )
    assert not p.exists()
```

- [ ] **Step 2: Implement**

`src/simai_sidecar/observability/audit.py`:
```python
"""Append-only JSONL audit log for tool executions."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class AuditLogger:
    def __init__(self, path: Path, enabled: bool = True) -> None:
        self.path = Path(path).expanduser()
        self.enabled = enabled
        if self.enabled:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        *,
        request_id: str,
        scope: tuple[str, str, str],
        autonomy: str,
        tool: str,
        args: dict[str, Any],
        result: Any,
    ) -> None:
        if not self.enabled:
            return
        entry = {
            "ts": time.time(),
            "request_id": request_id,
            "scope": {"player_id": scope[0], "save_id": scope[1], "sim_id": scope[2]},
            "autonomy": autonomy,
            "tool": tool,
            "args": args,
            "result": result,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")
```

- [ ] **Step 3: Run tests**

```bash
uv run pytest tests/sidecar/test_audit.py -v
```
Expected: 2 passed.

- [ ] **Step 4: Commit**

```bash
git add src/simai_sidecar/observability/audit.py tests/sidecar/test_audit.py
git commit -m "feat(sidecar/observability): JSONL audit logger"
```

### Task 7.4: Wire rate limit, player lock, audit into `/v1/tools/result`

The `tools_result` endpoint is the natural enforcement point because the `.ts4script` posts results back here, and we know `(scope, tool, args)` for each. Reject results for tools that exceeded the limit *before* feeding them back into the graph.

**Files:**
- Modify: `src/simai_sidecar/server.py` — instantiate guards on app.state, gate the resume
- Modify: `src/simai_sidecar/agent/state.py` — `AuditEntry` already exists from Phase 5
- Test: `tests/sidecar/test_safety_rails.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_safety_rails.py`:
```python
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from simai_sidecar.auth import generate_token
from simai_sidecar.config import AgentConfig, MemoryConfig, SidecarConfig
from simai_sidecar.llm.base import ProviderHealth, TextReply, ToolCallReply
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

    # Override autonomy to semi so we can trigger queue_interaction
    app.state.cfg = SidecarConfig(agent=AgentConfig(autonomy="semi"))

    return TestClient(app), token, fake_chain


def _ask_for_tool_then_text(fake_chain, tool_name="queue_interaction", args=None):
    args = args or {"kind": "eat"}
    calls = {"n": 0}

    async def _gen(system, messages, tools=None, max_tokens=512):
        calls["n"] += 1
        if calls["n"] == 1:
            return ToolCallReply(
                tool_calls=[{"id": "t1", "name": tool_name, "args": args}],
                provider="anthropic",
            )
        return TextReply(text="*ok*", provider="anthropic")

    fake_chain.generate.side_effect = _gen


def test_rate_limit_rejects_after_threshold(client):
    c, token, chain = client
    _ask_for_tool_then_text(chain)

    for i in range(7):
        rid = f"req-{i}"
        r1 = c.post(
            "/v1/chat",
            json={"request_id": rid, "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
                  "player_message": "go eat", "sim_context": {}},
            headers={"X-SimAI-Token": token},
        )
        body = r1.json()
        if not body["tool_calls"]:
            continue
        # Reset the chain so the resume call returns text
        chain.generate.side_effect = AsyncMock(return_value=TextReply(text="*ok*", provider="anthropic")).side_effect
        chain.generate = AsyncMock(return_value=TextReply(text="*ok*", provider="anthropic"))
        r2 = c.post(
            "/v1/tools/result",
            json={"request_id": rid, "results": {"t1": {"status": "queued"}}},
            headers={"X-SimAI-Token": token},
        )
        # 7th run-through exceeds 6/min for `semi`
        if i == 6:
            assert r2.status_code == 429, r2.text
            return
    pytest.fail("expected a 429 once the rate cap was hit")


def test_player_lock_blocks_cancel_current(client, monkeypatch):
    c, token, chain = client
    # Bump autonomy to full so cancel_current is even bound
    from simai_sidecar.config import AgentConfig, SidecarConfig
    c.app.state.cfg = SidecarConfig(agent=AgentConfig(autonomy="full"))

    _ask_for_tool_then_text(chain, tool_name="cancel_current", args={})

    # Player just clicked something — record the lock
    c.post(
        "/v1/events/player_action",
        json={"scope": {"player_id": "p", "save_id": "s", "sim_id": "1"}},
        headers={"X-SimAI-Token": token},
    )

    r1 = c.post(
        "/v1/chat",
        json={"request_id": "req-x", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
              "player_message": "stop that", "sim_context": {}},
        headers={"X-SimAI-Token": token},
    )
    body = r1.json()
    assert body["tool_calls"][0]["name"] == "cancel_current"

    r2 = c.post(
        "/v1/tools/result",
        json={"request_id": "req-x", "results": {"t1": {"status": "cancelled"}}},
        headers={"X-SimAI-Token": token},
    )
    # Sidecar should refuse the cancel_current result while the lock is engaged
    assert r2.status_code == 423, r2.text   # Locked


def test_blocked_tools_rejected_at_resume(client):
    c, token, chain = client
    c.app.state.cfg = SidecarConfig(agent=AgentConfig(autonomy="full", blocked_tools=["cancel_current"]))
    _ask_for_tool_then_text(chain, tool_name="cancel_current", args={})

    r1 = c.post(
        "/v1/chat",
        json={"request_id": "req-y", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
              "player_message": "stop", "sim_context": {}},
        headers={"X-SimAI-Token": token},
    )
    # Even if the model asks for it, the resume must reject
    r2 = c.post(
        "/v1/tools/result",
        json={"request_id": "req-y", "results": {"t1": {"status": "cancelled"}}},
        headers={"X-SimAI-Token": token},
    )
    assert r2.status_code == 403, r2.text
```

- [ ] **Step 2: Modify `src/simai_sidecar/server.py`**

Add the wiring at the top of `build_app`:
```python
    from .tools.rate_limit import RateLimiter
    from .tools.player_lock import PlayerActionLock
    from .observability.audit import AuditLogger
    from .config import get_simai_home

    app.state.rate_limiter = RateLimiter(rate_per_min=12)  # default for full; semi=6 enforced below
    app.state.player_lock = PlayerActionLock(window_s=10.0)
    app.state.audit = AuditLogger(
        path=get_simai_home() / "audit.jsonl",
        enabled=cfg.logging.audit_tools,
    )
```

Add a helper that maps autonomy → rate cap:
```python
def _rate_cap_for_level(level: str) -> int:
    return {"off": 0, "observe": 0, "suggest": 0, "semi": 6, "full": 12}.get(level, 0)
```

Add the player-action endpoint:
```python
class PlayerActionEvent(BaseModel):
    scope: Scope


@app.post("/v1/events/player_action")
async def player_action(
    body: PlayerActionEvent,
    x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
) -> dict:
    _require_token(x_simai_token)
    app.state.player_lock.record_player_action(
        (body.scope.player_id, body.scope.save_id, body.scope.sim_id)
    )
    return {"ok": True}
```

Replace `tools_result` body with the gated version:
```python
    @app.post("/v1/tools/result")
    async def tools_result(
        body: ToolsResultRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> JSONResponse:
        _require_token(x_simai_token)
        from .agent.graph import resume_graph
        from .tools.registry import is_tool_allowed

        pending = app.state.pending
        if not pending.is_pending(body.request_id):
            return _error_response(
                SimAIError("no pending state for request_id", code="UNKNOWN_REQUEST_ID"),
                status=404,
                request_id=body.request_id,
            )

        # Peek at the parked state without removing it (for gating decisions)
        parked = pending._by_id[body.request_id]   # noqa: SLF001 — internal lookup
        scope_key = parked.scope.as_key()
        cfg = app.state.cfg

        # ─── Gate every tool result ───
        for tc in parked.pending_tool_calls:
            tool_name = tc.name

            # Defense in depth: blocked / never tools
            if not is_tool_allowed(tool_name, cfg.agent.autonomy, cfg.agent.blocked_tools):
                return _error_response(
                    SimAIError(f"tool '{tool_name}' is blocked at autonomy={cfg.agent.autonomy}",
                               code="TOOL_BLOCKED"),
                    status=403,
                    request_id=body.request_id,
                )

            # Player-priority lock: refuse cancel_current and queue_interaction during lock window
            if tool_name in ("cancel_current", "queue_interaction") and app.state.player_lock.is_locked(scope_key):
                return _error_response(
                    SimAIError(f"tool '{tool_name}' rejected — player just acted",
                               code="PLAYER_PRIORITY_LOCK"),
                    status=423,
                    request_id=body.request_id,
                )

            # Rate limit
            cap = _rate_cap_for_level(cfg.agent.autonomy)
            if cap and tool_name in ("queue_interaction", "move_to", "say_to", "cancel_current"):
                rl = app.state.rate_limiter
                rl.rate_per_min = cap
                if not rl.allow(scope_key):
                    return _error_response(
                        SimAIError(f"tool rate limit exceeded ({cap}/min)", code="RATE_LIMITED"),
                        status=429,
                        request_id=body.request_id,
                    )

            # Audit
            app.state.audit.log(
                request_id=body.request_id,
                scope=scope_key,
                autonomy=cfg.agent.autonomy,
                tool=tool_name,
                args=tc.args,
                result=body.results.get(tc.id),
            )

        # All gates passed — resume the graph
        result = await resume_graph(
            body.request_id,
            body.results,
            chain=app.state.llm_chain,
            memory=app.state.memory,
            pending=pending,
            cfg=cfg,
        )
        provider = result.provider_used or "unknown"
        return JSONResponse(
            content=ChatResponse(
                request_id=body.request_id,
                reply=result.final_reply or "",
                provider=provider,
                tool_calls=[tc.model_dump() for tc in result.pending_tool_calls],
            ).model_dump(),
            headers={"X-SimAI-Provider": provider},
        )
```

- [ ] **Step 3: Run safety tests**

```bash
uv run pytest tests/sidecar/test_safety_rails.py -v
```
Expected: 3 passed.

- [ ] **Step 4: Run all sidecar tests**

```bash
uv run pytest tests/sidecar -v
```
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/server.py tests/sidecar/test_safety_rails.py
git commit -m "feat(sidecar): rate limit, player-priority lock, blocked-tools, audit log on tools/result"
```

### Task 7.5: `.ts4script` posts player-action events

When the player issues an interaction in-game (clicks a fridge, queues a Sim talk), the `.ts4script` should fire-and-forget a POST to `/v1/events/player_action`. Hooking the actual interaction system requires sims4-internal events; for v1 we wire it on every cheat command issued by the player (because we can't reliably hook the click pipeline from a script mod) and document the limitation in the README.

**Files:**
- Modify: `sims4_ai_mod/ai_sim_mod/main.py` — call `http_client.post_player_action_event` from a non-`ai.*` cheat hook (best-effort)
- Modify: `sims4_ai_mod/ai_sim_mod/http_client.py` — add `post_player_action(body)`

- [ ] **Step 1: Add `post_player_action` to http_client**

In `sims4_ai_mod/ai_sim_mod/http_client.py`, add:
```python
def post_player_action(body):
    return _request("POST", "/v1/events/player_action", body=body)
```

- [ ] **Step 2: Add a no-op cheat that the player (or a future hook) can invoke explicitly**

In `sims4_ai_mod/ai_sim_mod/main.py`, add:
```python
@sims4.commands.Command("ai.iacted", command_type=sims4.commands.CommandType.Live)
def cmd_iacted(_connection=None):
    """Hint the agent that the player just acted (will be auto-fired in v1.5)."""
    sim_info = get_active_sim_info()
    if sim_info is None:
        return
    body = {"scope": _scope(sim_info)}
    try:
        http_client.post_player_action(body)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)
```

- [ ] **Step 3: Document the known limitation in plan-only form**

Add a TODO comment at the top of `cmd_iacted`:
```python
# Known limitation (v1): Sims 4 doesn't expose a clean cross-mod interaction
# event. Players can call `ai.iacted` manually after issuing an interaction
# they don't want overridden. v1.5 will replace this with an interaction-system
# subscriber.
```

- [ ] **Step 4: Run all ts4script tests**

```bash
uv run pytest tests/ts4script -v
```
Expected: all green (no new tests needed; existing import-shape tests cover the new function).

- [ ] **Step 5: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/http_client.py sims4_ai_mod/ai_sim_mod/main.py
git commit -m "feat(ts4script): ai.iacted cheat hint for player-priority lock"
```

### Phase 7 Checkpoint

```bash
uv run pytest -v
```

Expected: all green.

**Reviewable artifact:** rate-limit, player-priority lock, blocked-tools enforcement, and audit log all active. The TRD's safety rails are honored at the right layer (sidecar, not game).

---


---

> **Next:** [Phase 8 — Polish (forget, autonomy, doctor, error model, docs)](2026-04-25-simai-sidecar-v1-phase-8-polish.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
