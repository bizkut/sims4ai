# SimAI Sidecar v1 — Phase 4: Memory Provider Layer

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 3 — ts4script Port to Sidecar](2026-04-25-simai-sidecar-v1-phase-3-ts4script.md) · **Next:** [Phase 5 — LangGraph State Machine](2026-04-25-simai-sidecar-v1-phase-5-graph.md)

## Phase 4 — Memory Provider Layer

**Goal (TRD §11.2 step 4):** `MemoryProvider` interface; `none` adapter (in-process, today's behavior); `simplemem` adapter (default). Recall + consolidate hooks wired into `/v1/chat`. Per-`(player, save, sim)` keying.

**Checkpoint:** Two consecutive `/v1/chat` calls with the same scope show recall happened — second call's reply references something stored from the first. Memory survives sidecar restart when provider is `simplemem`.

### Task 4.1: MemoryProvider Protocol + types

**Files:**
- Create: `src/simai_sidecar/memory/__init__.py`
- Create: `src/simai_sidecar/memory/base.py`
- Test: `tests/sidecar/test_memory_base.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_memory_base.py`:
```python
from simai_sidecar.memory.base import MemKey, Memory, Turn


def test_mem_key_is_a_tuple():
    k: MemKey = ("p1", "s1", "1234")
    assert k[0] == "p1"
    assert k[2] == "1234"


def test_turn_round_trip():
    t = Turn(role="user", content="hi")
    assert t.role == "user"
    assert t.content == "hi"


def test_memory_carries_text_and_score():
    m = Memory(text="player removed pool ladder", score=0.92)
    assert m.text.startswith("player")
    assert 0 <= m.score <= 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_memory_base.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/memory/__init__.py`: empty.

`src/simai_sidecar/memory/base.py`:
```python
"""Memory provider interface and types."""
from __future__ import annotations

from typing import Any, Literal, Protocol, runtime_checkable

from pydantic import BaseModel


MemKey = tuple[str, str, str]   # (player_id, save_id, sim_id)
ResetScope = Literal["session", "sim", "save", "all"]


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Memory(BaseModel):
    text: str
    score: float = 0.0
    metadata: dict[str, Any] = {}


@runtime_checkable
class MemoryProvider(Protocol):
    name: str

    async def add(self, key: MemKey, turns: list[Turn], metadata: dict[str, Any] | None = None) -> None: ...

    async def search(self, key: MemKey, query: str, k: int = 5) -> list[Memory]: ...

    async def reset(self, key: MemKey, scope: ResetScope = "session") -> None: ...
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_memory_base.py -v
```
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/memory/ tests/sidecar/test_memory_base.py
git commit -m "feat(sidecar/memory): provider protocol and Turn/Memory types"
```

### Task 4.2: `none` provider (in-process session-only)

**Files:**
- Create: `src/simai_sidecar/memory/none.py`
- Test: `tests/sidecar/test_memory_none.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_memory_none.py`:
```python
import pytest

from simai_sidecar.memory.base import Turn
from simai_sidecar.memory.none import NoneMemoryProvider


@pytest.mark.asyncio
async def test_add_then_search_returns_recent_text():
    p = NoneMemoryProvider()
    key = ("p", "s", "1")
    await p.add(key, [Turn(role="user", content="hi"), Turn(role="assistant", content="sul sul")])
    results = await p.search(key, query="sul", k=5)
    assert any("sul sul" in m.text for m in results)


@pytest.mark.asyncio
async def test_isolated_per_key():
    p = NoneMemoryProvider()
    await p.add(("p", "s", "1"), [Turn(role="user", content="alpha")])
    await p.add(("p", "s", "2"), [Turn(role="user", content="beta")])
    a = await p.search(("p", "s", "1"), "alpha")
    b = await p.search(("p", "s", "2"), "beta")
    assert any("alpha" in m.text for m in a)
    assert all("alpha" not in m.text for m in b)


@pytest.mark.asyncio
async def test_reset_clears_scope():
    p = NoneMemoryProvider()
    key = ("p", "s", "1")
    await p.add(key, [Turn(role="user", content="alpha")])
    await p.reset(key, "sim")
    results = await p.search(key, "alpha")
    assert results == []
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_memory_none.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/memory/none.py`:
```python
"""Session-only in-memory provider — equivalent to v0.1 behavior."""
from __future__ import annotations

from typing import Any

from .base import MemKey, Memory, ResetScope, Turn


class NoneMemoryProvider:
    name = "none"

    def __init__(self, max_per_key: int = 100) -> None:
        self._store: dict[MemKey, list[str]] = {}
        self._max = max_per_key

    async def add(self, key: MemKey, turns: list[Turn], metadata: dict[str, Any] | None = None) -> None:
        bucket = self._store.setdefault(key, [])
        for t in turns:
            bucket.append(f"{t.role}: {t.content}")
        # Trim FIFO
        if len(bucket) > self._max:
            del bucket[: len(bucket) - self._max]

    async def search(self, key: MemKey, query: str, k: int = 5) -> list[Memory]:
        bucket = self._store.get(key, [])
        # Naive substring match for the `none` provider — no embeddings.
        q = query.lower()
        matches = [Memory(text=item, score=1.0 if q in item.lower() else 0.1) for item in bucket]
        matches.sort(key=lambda m: m.score, reverse=True)
        return matches[:k]

    async def reset(self, key: MemKey, scope: ResetScope = "session") -> None:
        if scope == "all":
            self._store.clear()
        elif scope == "save":
            for k in list(self._store):
                if k[0] == key[0] and k[1] == key[1]:
                    del self._store[k]
        else:  # session or sim — both wipe this exact key
            self._store.pop(key, None)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_memory_none.py -v
```
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/memory/none.py tests/sidecar/test_memory_none.py
git commit -m "feat(sidecar/memory): in-process 'none' provider"
```

### Task 4.3: SimpleMem provider with thin in-process fallback

The `simplemem` PyPI package is a soft dependency (extras). When installed, use it; when missing, gracefully error on construction so the sidecar can still run with `provider = "none"`.

**Files:**
- Create: `src/simai_sidecar/memory/simplemem.py`
- Test: `tests/sidecar/test_memory_simplemem.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_memory_simplemem.py`:
```python
"""SimpleMem adapter tests — uses an injected fake to avoid pinning the real
package's API in tests; an integration test (skipped when simplemem is missing)
exercises the real lib."""
from __future__ import annotations

import importlib.util
import pytest

from simai_sidecar.memory.base import Turn
from simai_sidecar.memory.simplemem import SimpleMemProvider


class _FakeSimpleMem:
    """A stand-in matching the subset of SimpleMem we use."""

    def __init__(self):
        self.added: list[tuple[str, str, str]] = []

    def add_dialogue(self, speaker: str, text: str, timestamp: int) -> None:
        self.added.append((speaker, text, str(timestamp)))

    def finalize(self) -> None:
        pass

    def ask(self, query: str) -> str:
        # Return whatever was added; the adapter's job is to wrap, not to retrieve cleverly here.
        return "; ".join(t for _, t, _ in self.added)


@pytest.mark.asyncio
async def test_add_invokes_underlying_add_dialogue():
    fake = _FakeSimpleMem()
    p = SimpleMemProvider(client_factory=lambda _scope: fake)
    await p.add(("p", "s", "1"), [Turn(role="user", content="hi"), Turn(role="assistant", content="sul sul")])
    assert ("user", "hi") in [(s, t) for s, t, _ in fake.added]
    assert ("assistant", "sul sul") in [(s, t) for s, t, _ in fake.added]


@pytest.mark.asyncio
async def test_search_returns_memory_list():
    fake = _FakeSimpleMem()
    p = SimpleMemProvider(client_factory=lambda _scope: fake)
    await p.add(("p", "s", "1"), [Turn(role="user", content="player removed the ladder")])
    out = await p.search(("p", "s", "1"), "ladder", k=3)
    assert len(out) >= 1
    assert any("ladder" in m.text for m in out)


@pytest.mark.asyncio
async def test_isolated_per_scope_via_factory():
    factories = {}

    def _factory(scope):
        if scope not in factories:
            factories[scope] = _FakeSimpleMem()
        return factories[scope]

    p = SimpleMemProvider(client_factory=_factory)
    await p.add(("p", "s", "1"), [Turn(role="user", content="alpha")])
    await p.add(("p", "s", "2"), [Turn(role="user", content="beta")])
    a = await p.search(("p", "s", "1"), "alpha")
    b = await p.search(("p", "s", "2"), "alpha")
    assert any("alpha" in m.text for m in a)
    assert all("alpha" not in m.text for m in b)


@pytest.mark.skipif(
    importlib.util.find_spec("simplemem") is None,
    reason="simplemem extra not installed",
)
@pytest.mark.asyncio
async def test_real_simplemem_smoke(tmp_path):
    p = SimpleMemProvider(storage_dir=tmp_path)
    await p.add(("p", "s", "1"), [Turn(role="user", content="player removed the ladder day 14")])
    out = await p.search(("p", "s", "1"), "ladder", k=3)
    assert len(out) >= 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_memory_simplemem.py -v
```
Expected: ModuleNotFoundError on `simai_sidecar.memory.simplemem`.

- [ ] **Step 3: Implement**

`src/simai_sidecar/memory/simplemem.py`:
```python
"""SimpleMem adapter — wraps simplemem_router with a per-scope client.

Designed so the simplemem PyPI package is a soft dep; when missing, construction
raises ConfigError unless a client_factory is injected (used by tests).
"""
from __future__ import annotations

import asyncio
import importlib
import time
from pathlib import Path
from typing import Any, Callable

from ..errors import ConfigError
from .base import MemKey, Memory, ResetScope, Turn


def _default_client_factory(storage_dir: Path) -> Callable[[MemKey], Any]:
    try:
        simplemem = importlib.import_module("simplemem_router")
    except ImportError as e:
        raise ConfigError(
            "the 'simplemem' extra is not installed",
            hint="`pip install 'simai-sidecar[simplemem]'`, or set memory.provider = 'none'",
        ) from e

    storage_dir.mkdir(parents=True, exist_ok=True)

    def _factory(scope: MemKey) -> Any:
        scope_dir = storage_dir / "_".join(scope)
        scope_dir.mkdir(parents=True, exist_ok=True)
        return simplemem.create(storage_dir=str(scope_dir))

    return _factory


class SimpleMemProvider:
    name = "simplemem"

    def __init__(
        self,
        storage_dir: Path | str | None = None,
        client_factory: Callable[[MemKey], Any] | None = None,
    ) -> None:
        if client_factory is None:
            if storage_dir is None:
                raise ConfigError("SimpleMemProvider requires storage_dir or client_factory")
            self._factory = _default_client_factory(Path(storage_dir).expanduser())
        else:
            self._factory = client_factory
        self._clients: dict[MemKey, Any] = {}

    def _get(self, scope: MemKey) -> Any:
        if scope not in self._clients:
            self._clients[scope] = self._factory(scope)
        return self._clients[scope]

    async def add(self, key: MemKey, turns: list[Turn], metadata: dict[str, Any] | None = None) -> None:
        client = self._get(key)
        ts = int(time.time())
        # Run the (possibly blocking) library calls off the event loop.
        def _do() -> None:
            for t in turns:
                client.add_dialogue(t.role, t.content, ts)
            if hasattr(client, "finalize"):
                client.finalize()
        await asyncio.to_thread(_do)

    async def search(self, key: MemKey, query: str, k: int = 5) -> list[Memory]:
        client = self._get(key)

        def _do() -> str:
            return client.ask(query)

        text = await asyncio.to_thread(_do) or ""
        # SimpleMem returns a string; split into chunks scored by recency-as-1.0.
        chunks = [c.strip() for c in text.split(";") if c.strip()]
        return [Memory(text=c, score=1.0) for c in chunks[:k]]

    async def reset(self, key: MemKey, scope: ResetScope = "session") -> None:
        # SimpleMem doesn't expose a clean delete API in v0.x; drop the in-memory handle
        # and let the storage_dir purger handle disk cleanup at the registry layer.
        if scope == "all":
            self._clients.clear()
        elif scope == "save":
            for k in list(self._clients):
                if k[0] == key[0] and k[1] == key[1]:
                    self._clients.pop(k, None)
        else:
            self._clients.pop(key, None)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_memory_simplemem.py -v
```
Expected: 3 passed (real-lib smoke test skipped if extras not installed).

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/memory/simplemem.py tests/sidecar/test_memory_simplemem.py
git commit -m "feat(sidecar/memory): SimpleMem adapter with injectable client factory"
```

### Task 4.4: Memory builder + recall/consolidate helpers

**Files:**
- Create: `src/simai_sidecar/memory/builder.py`
- Create: `src/simai_sidecar/memory/hooks.py`
- Test: `tests/sidecar/test_memory_builder.py`
- Test: `tests/sidecar/test_memory_hooks.py`

- [ ] **Step 1: Write failing test for builder**

`tests/sidecar/test_memory_builder.py`:
```python
import pytest

from simai_sidecar.config import MemoryConfig, MemoryProvidersConfig, SimpleMemConfig
from simai_sidecar.memory.builder import build_memory_provider
from simai_sidecar.memory.none import NoneMemoryProvider


def test_build_none():
    cfg = MemoryConfig(provider="none")
    p = build_memory_provider(cfg)
    assert isinstance(p, NoneMemoryProvider)


def test_build_unknown_falls_back_to_none():
    # 'mem0' and 'supermemory' are accepted by the schema but not implemented in v1.
    cfg = MemoryConfig(provider="mem0")
    p = build_memory_provider(cfg)
    assert p.name == "none"   # graceful fallback w/ warning logged


def test_build_simplemem_returns_simplemem_or_falls_back(tmp_path):
    cfg = MemoryConfig(
        provider="simplemem",
        providers=MemoryProvidersConfig(simplemem=SimpleMemConfig(storage_dir=str(tmp_path))),
    )
    p = build_memory_provider(cfg)
    # Either the real adapter (if extras installed) or fallback to none.
    assert p.name in ("simplemem", "none")
```

- [ ] **Step 2: Implement builder**

`src/simai_sidecar/memory/builder.py`:
```python
"""Factory: map MemoryConfig → MemoryProvider."""
from __future__ import annotations

import logging
from pathlib import Path

from ..config import MemoryConfig
from .base import MemoryProvider
from .none import NoneMemoryProvider

log = logging.getLogger(__name__)


def build_memory_provider(cfg: MemoryConfig) -> MemoryProvider:
    if cfg.provider == "none":
        return NoneMemoryProvider()
    if cfg.provider == "simplemem":
        try:
            from .simplemem import SimpleMemProvider
            return SimpleMemProvider(storage_dir=Path(cfg.providers.simplemem.storage_dir).expanduser())
        except Exception as e:  # noqa: BLE001
            log.warning("simplemem unavailable (%s); falling back to NoneMemoryProvider", e)
            return NoneMemoryProvider()
    log.warning("memory provider '%s' not implemented in v1; falling back to none", cfg.provider)
    return NoneMemoryProvider()
```

- [ ] **Step 3: Run builder tests**

```bash
uv run pytest tests/sidecar/test_memory_builder.py -v
```
Expected: 3 passed.

- [ ] **Step 4: Write failing test for hooks**

`tests/sidecar/test_memory_hooks.py`:
```python
import pytest

from simai_sidecar.memory.base import Turn
from simai_sidecar.memory.hooks import consolidate, format_memories_for_prompt, recall
from simai_sidecar.memory.none import NoneMemoryProvider


@pytest.mark.asyncio
async def test_recall_returns_memories():
    p = NoneMemoryProvider()
    await p.add(("a", "b", "c"), [Turn(role="user", content="ladder removed")])
    mems = await recall(p, ("a", "b", "c"), query="ladder", k=3)
    assert any("ladder" in m.text for m in mems)


@pytest.mark.asyncio
async def test_consolidate_writes_pair():
    p = NoneMemoryProvider()
    await consolidate(p, ("a", "b", "c"), player_msg="hi", assistant_reply="*waves*")
    found = await p.search(("a", "b", "c"), "waves")
    assert any("waves" in m.text for m in found)


def test_format_memories_block_empty():
    assert format_memories_for_prompt([]) == ""


def test_format_memories_block_with_items():
    from simai_sidecar.memory.base import Memory
    block = format_memories_for_prompt([Memory(text="alpha", score=0.9), Memory(text="beta", score=0.5)])
    assert "=== YOUR MEMORIES ===" in block
    assert "alpha" in block
    assert "beta" in block
```

- [ ] **Step 5: Implement hooks**

`src/simai_sidecar/memory/hooks.py`:
```python
"""Recall + consolidate helpers used by the agent graph (and stub /v1/chat in Phase 4)."""
from __future__ import annotations

import logging

from .base import MemKey, Memory, MemoryProvider, Turn

log = logging.getLogger(__name__)


async def recall(
    provider: MemoryProvider,
    scope: MemKey,
    query: str,
    k: int = 5,
) -> list[Memory]:
    try:
        return await provider.search(scope, query=query, k=k)
    except Exception as e:  # noqa: BLE001
        log.warning("memory recall failed: %s", e)
        return []


async def consolidate(
    provider: MemoryProvider,
    scope: MemKey,
    player_msg: str | None,
    assistant_reply: str,
) -> None:
    turns: list[Turn] = []
    if player_msg:
        turns.append(Turn(role="user", content=player_msg))
    if assistant_reply:
        turns.append(Turn(role="assistant", content=assistant_reply))
    if not turns:
        return
    try:
        await provider.add(scope, turns)
    except Exception as e:  # noqa: BLE001
        log.warning("memory consolidate failed: %s", e)


def format_memories_for_prompt(memories: list[Memory]) -> str:
    if not memories:
        return ""
    lines = ["", "=== YOUR MEMORIES ==="]
    for m in memories:
        lines.append(f"- {m.text}")
    return "\n".join(lines)
```

- [ ] **Step 6: Run hook tests**

```bash
uv run pytest tests/sidecar/test_memory_hooks.py -v
```
Expected: 4 passed.

- [ ] **Step 7: Commit**

```bash
git add src/simai_sidecar/memory/builder.py src/simai_sidecar/memory/hooks.py tests/sidecar/test_memory_builder.py tests/sidecar/test_memory_hooks.py
git commit -m "feat(sidecar/memory): builder + recall/consolidate hooks"
```

### Task 4.5: Wire memory into `/v1/chat` and implement `/v1/reset`

**Files:**
- Modify: `src/simai_sidecar/server.py` — add memory provider to app state, run recall+consolidate around the chain call, implement /v1/reset
- Test: `tests/sidecar/test_chat_endpoint.py` — extend with memory recall test

- [ ] **Step 1: Extend the chat-endpoint test**

Append to `tests/sidecar/test_chat_endpoint.py`:
```python
def test_chat_persists_to_memory_and_recalls(client):
    c, token, fake_chain = client
    # First call: stash the player message into memory
    r1 = c.post(
        "/v1/chat",
        json={
            "request_id": "req-1",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "I removed your pool ladder",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r1.status_code == 200

    # Spy on the chain's `generate` calls
    captured_systems: list[str] = []

    async def spy_generate(system, messages, tools=None, max_tokens=512):
        captured_systems.append(system)
        from simai_sidecar.llm.base import TextReply
        return TextReply(text="*hides*", provider="ollama")

    fake_chain.generate.side_effect = spy_generate

    r2 = c.post(
        "/v1/chat",
        json={
            "request_id": "req-2",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "What did you say earlier?",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r2.status_code == 200
    # The recalled memory should appear in the system prompt of the second call
    assert any("ladder" in s for s in captured_systems)


def test_reset_clears_memory_for_scope(client):
    c, token, _ = client
    c.post(
        "/v1/chat",
        json={"request_id": "x", "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
              "player_message": "alpha", "sim_context": {}},
        headers={"X-SimAI-Token": token},
    )
    r = c.post(
        "/v1/reset",
        json={"sim_id": "1", "save_id": "s", "scope": "session"},
        headers={"X-SimAI-Token": token},
    )
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
```

Update the existing `client` fixture in the same file to also install a `NoneMemoryProvider`:
```python
@pytest.fixture
def client(tmp_simai_home: Path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    token = generate_token()
    app = build_app()
    fake_chain = AsyncMock()
    fake_chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="ollama"))
    fake_chain.health = AsyncMock(
        return_value=[ProviderHealth(name="ollama", healthy=True),
                      ProviderHealth(name="anthropic", healthy=False, last_error="no key")]
    )
    app.state.llm_chain = fake_chain
    from simai_sidecar.memory.none import NoneMemoryProvider
    app.state.memory = NoneMemoryProvider()
    return TestClient(app), token, fake_chain
```

- [ ] **Step 2: Modify `src/simai_sidecar/server.py`**

In `build_app`, after building the chain, add:
```python
    from .memory.builder import build_memory_provider
    app.state.memory = build_memory_provider(cfg.memory)
```

Replace the `chat` endpoint body with:
```python
    @app.post("/v1/chat")
    async def chat(
        body: ChatRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> JSONResponse:
        _require_token(x_simai_token)
        from .memory.hooks import consolidate, format_memories_for_prompt, recall

        chain = app.state.llm_chain
        memory = app.state.memory
        scope = (body.scope.player_id, body.scope.save_id, body.scope.sim_id)

        memories = await recall(
            memory,
            scope,
            query=body.player_message or "greet the player",
            k=5,
        )
        system = (
            "You are a Sim. Reply briefly in-character."
            + format_memories_for_prompt(memories)
            + _format_sim_context(body.sim_context)
        )
        messages = []
        if body.player_message:
            messages.append(Message(role="user", content=body.player_message))
        else:
            messages.append(Message(role="user", content="(player just opened the chat — greet them)"))
        reply = await chain.generate(system=system, messages=messages)
        text = getattr(reply, "text", "")
        provider = getattr(reply, "provider", "unknown")

        await consolidate(memory, scope, player_msg=body.player_message, assistant_reply=text)

        return JSONResponse(
            content=ChatResponse(
                request_id=body.request_id, reply=text, provider=provider
            ).model_dump(),
            headers={"X-SimAI-Provider": provider},
        )
```

Replace the `reset` endpoint body with:
```python
    @app.post("/v1/reset")
    async def reset(
        body: ResetRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> dict:
        _require_token(x_simai_token)
        # In v1 the player_id is sourced from .ts4script; treat it as opaque here.
        # The reset request only carries (sim_id, save_id, scope).
        # We delete across all player_ids that match the (save_id, sim_id) pair.
        memory = app.state.memory
        # Use a wildcard player_id — providers should ignore the player component when
        # the request says "all" or use the (save, sim) pair when scope=session/sim.
        wildcard_scope = ("*", body.save_id, body.sim_id)
        await memory.reset(wildcard_scope, scope=body.scope)
        return {"ok": True}
```

Update `NoneMemoryProvider.reset` to honor a `*` wildcard player component:
```python
# in src/simai_sidecar/memory/none.py — replace reset()
    async def reset(self, key: MemKey, scope: ResetScope = "session") -> None:
        if scope == "all":
            self._store.clear()
            return
        player, save, sim = key
        for k in list(self._store):
            kp, ks, ksm = k
            if scope == "save":
                if (player == "*" or kp == player) and ks == save:
                    self._store.pop(k, None)
            else:  # session or sim
                if (player == "*" or kp == player) and ks == save and ksm == sim:
                    self._store.pop(k, None)
```

- [ ] **Step 3: Run all sidecar tests**

```bash
uv run pytest tests/sidecar -v
```
Expected: all green; the new memory tests pass.

- [ ] **Step 4: Commit**

```bash
git add src/simai_sidecar/server.py src/simai_sidecar/memory/none.py tests/sidecar/test_chat_endpoint.py
git commit -m "feat(sidecar): wire recall+consolidate into /v1/chat; implement /v1/reset"
```

### Phase 4 Checkpoint

```bash
uv run pytest -v
```

Expected: all tests pass.

**Reviewable artifact:** memory works end-to-end in the `none` and `simplemem` adapters; `/v1/chat` recalls before model call and consolidates after; `/v1/reset` clears memory for the requested scope.

---


---

> **Next:** [Phase 5 — LangGraph State Machine](2026-04-25-simai-sidecar-v1-phase-5-graph.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
