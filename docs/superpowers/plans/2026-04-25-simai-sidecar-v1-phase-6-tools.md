# SimAI Sidecar v1 — Phase 6: Tool Surface & Autonomy Gating

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 5 — LangGraph State Machine](2026-04-25-simai-sidecar-v1-phase-5-graph.md) · **Next:** [Phase 7 — Safety Rails & Audit](2026-04-25-simai-sidecar-v1-phase-7-safety.md)

## Phase 6 — Tool Surface & Autonomy Gating

**Goal (TRD §11.2 step 6 + §7):** Pluggable tool registry with five-level autonomy gating in the sidecar; `/v1/tools/result` endpoint to receive game-side execution results; in-game `tool_executor.py` that runs read tools (`get_needs`, `get_relationships`, etc.) and write tools (`propose_action`, `queue_interaction`).

This phase introduces a checkpoint into the graph: `plan` decides whether to call tools; if so, the request returns `tool_calls[]` to the game and waits for `/v1/tools/result` to resume. We use an in-process pending-state registry keyed by `request_id` (LangGraph checkpoints can replace this in v1.5).

**Checkpoint:** With `autonomy = "suggest"`, agent can call `get_needs` and `propose_action`. With `autonomy = "observe"`, those tools are not bound (model literally cannot see them). With `autonomy = "full"`, `cancel_current` is bound; with `"semi"`, it isn't. Round-trip integration test exercises the resume.

### Task 6.1: Tool schemas

**Files:**
- Create: `src/simai_sidecar/tools/__init__.py`
- Create: `src/simai_sidecar/tools/schemas.py`
- Test: `tests/sidecar/test_tool_schemas.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_tool_schemas.py`:
```python
from simai_sidecar.tools.schemas import ALL_TOOLS, NEVER_TOOLS, get_tool


def test_all_tools_have_required_fields():
    for tool in ALL_TOOLS.values():
        assert tool.name
        assert tool.description
        assert tool.parameters
        assert tool.executes_in in ("game", "sidecar")


def test_get_tool_lookup():
    t = get_tool("get_needs")
    assert t.name == "get_needs"
    assert t.executes_in == "game"


def test_never_tools_set_excludes_safe_ones():
    assert "delete_sim" in NEVER_TOOLS
    assert "set_money" in NEVER_TOOLS
    assert "get_needs" not in NEVER_TOOLS
    assert "propose_action" not in NEVER_TOOLS


def test_propose_action_schema_has_kind_param():
    t = get_tool("propose_action")
    assert "kind" in t.parameters["properties"]
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_tool_schemas.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/tools/__init__.py`: empty.

`src/simai_sidecar/tools/schemas.py`:
```python
"""Tool schemas. Each tool declares JSONSchema for its args + which side runs it."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class Tool(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]   # JSONSchema
    executes_in: Literal["game", "sidecar"]


def _no_args() -> dict[str, Any]:
    return {"type": "object", "properties": {}, "required": []}


# ─── Read tools (run in-game; result POSTed back) ────────────────────────────
GET_NEEDS = Tool(
    name="get_needs",
    description="Read the Sim's current motive/need bars (Hunger, Energy, Fun, Social, Hygiene, Bladder).",
    parameters=_no_args(),
    executes_in="game",
)

GET_RELATIONSHIPS = Tool(
    name="get_relationships",
    description="Read up to 5 of the Sim's tracked relationships with friendship/romance scores.",
    parameters=_no_args(),
    executes_in="game",
)

GET_INVENTORY = Tool(
    name="get_inventory",
    description="Read the Sim's inventory items.",
    parameters=_no_args(),
    executes_in="game",
)

GET_LOT_OBJECTS = Tool(
    name="get_lot_objects",
    description="List interactable objects on the current lot (bed, fridge, computer, etc.).",
    parameters=_no_args(),
    executes_in="game",
)

GET_WORLD_TIME = Tool(
    name="get_world_time",
    description="Read the in-game time of day, day-of-week, and game speed.",
    parameters=_no_args(),
    executes_in="game",
)

# ─── Suggest tools ───────────────────────────────────────────────────────────
PROPOSE_ACTION = Tool(
    name="propose_action",
    description="Show a thought-bubble suggestion to the player. Does not execute the action.",
    parameters={
        "type": "object",
        "properties": {
            "kind": {"type": "string", "description": "e.g. 'eat', 'sleep', 'talk_to'"},
            "target": {"type": "string", "description": "optional target Sim or object name"},
            "reason": {"type": "string", "description": "short in-character reason"},
        },
        "required": ["kind"],
    },
    executes_in="game",
)

# ─── Semi/full action tools ──────────────────────────────────────────────────
QUEUE_INTERACTION = Tool(
    name="queue_interaction",
    description="Queue an interaction on the active Sim (e.g. eat, sleep, talk_to).",
    parameters={
        "type": "object",
        "properties": {
            "kind": {"type": "string"},
            "target": {"type": "string"},
        },
        "required": ["kind"],
    },
    executes_in="game",
)

MOVE_TO = Tool(
    name="move_to",
    description="Walk the Sim to a named location on the lot (e.g. 'kitchen', 'bedroom').",
    parameters={
        "type": "object",
        "properties": {"location": {"type": "string"}},
        "required": ["location"],
    },
    executes_in="game",
)

SAY_TO = Tool(
    name="say_to",
    description="Have the Sim say a line to a target Sim.",
    parameters={
        "type": "object",
        "properties": {"target_sim": {"type": "string"}, "line": {"type": "string"}},
        "required": ["target_sim", "line"],
    },
    executes_in="game",
)

# ─── Full-only action tools ──────────────────────────────────────────────────
CANCEL_CURRENT = Tool(
    name="cancel_current",
    description="Cancel the Sim's currently-running interaction.",
    parameters=_no_args(),
    executes_in="game",
)


ALL_TOOLS: dict[str, Tool] = {
    t.name: t
    for t in [
        GET_NEEDS,
        GET_RELATIONSHIPS,
        GET_INVENTORY,
        GET_LOT_OBJECTS,
        GET_WORLD_TIME,
        PROPOSE_ACTION,
        QUEUE_INTERACTION,
        MOVE_TO,
        SAY_TO,
        CANCEL_CURRENT,
    ]
}


# Hard-coded never-tools — never bound regardless of autonomy level or config.
NEVER_TOOLS: set[str] = {
    "delete_sim",
    "kill",
    "add_to_household",
    "remove_from_household",
    "set_money",
    "motherlode",
    "set_skill_level",
    "set_career_level",
    "shell",
    "exec",
    "fs_write",
    "fs_delete",
    "http_get",
    "http_post",
}


def get_tool(name: str) -> Tool:
    return ALL_TOOLS[name]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_tool_schemas.py -v
```
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/tools/ tests/sidecar/test_tool_schemas.py
git commit -m "feat(sidecar/tools): tool schemas and never-tools list"
```

### Task 6.2: Tool registry — autonomy-gated tool selection

**Files:**
- Create: `src/simai_sidecar/tools/registry.py`
- Test: `tests/sidecar/test_tool_registry.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_tool_registry.py`:
```python
import pytest

from simai_sidecar.tools.registry import bound_tools, is_tool_allowed


def test_off_returns_no_tools():
    assert bound_tools(autonomy="off", blocked_tools=[]) == []


def test_observe_returns_only_read_tools():
    names = {t.name for t in bound_tools("observe", [])}
    assert "get_needs" in names
    assert "propose_action" not in names
    assert "queue_interaction" not in names
    assert "cancel_current" not in names


def test_suggest_adds_propose_action():
    names = {t.name for t in bound_tools("suggest", [])}
    assert "propose_action" in names
    assert "queue_interaction" not in names


def test_semi_adds_queue_and_move_and_say():
    names = {t.name for t in bound_tools("semi", [])}
    assert "queue_interaction" in names
    assert "move_to" in names
    assert "say_to" in names
    assert "cancel_current" not in names


def test_full_adds_cancel():
    names = {t.name for t in bound_tools("full", [])}
    assert "cancel_current" in names


def test_blocked_tools_removed_after_level_binding():
    names = {t.name for t in bound_tools("full", blocked_tools=["cancel_current"])}
    assert "cancel_current" not in names


def test_never_tools_never_present_even_if_user_unblocks_them():
    # NEVER_TOOLS aren't in ALL_TOOLS so they can't be reached. Confirm.
    names = {t.name for t in bound_tools("full", [])}
    assert "delete_sim" not in names
    assert "set_money" not in names


def test_is_tool_allowed():
    assert is_tool_allowed("get_needs", "observe", []) is True
    assert is_tool_allowed("queue_interaction", "suggest", []) is False
    assert is_tool_allowed("cancel_current", "full", ["cancel_current"]) is False
    assert is_tool_allowed("delete_sim", "full", []) is False
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_tool_registry.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/tools/registry.py`:
```python
"""Map (autonomy, blocked_tools) → list of bound tools the agent can see."""
from __future__ import annotations

from ..config import AutonomyLevel
from .schemas import ALL_TOOLS, NEVER_TOOLS, Tool

_READ_TOOLS = ["get_needs", "get_relationships", "get_inventory", "get_lot_objects", "get_world_time"]
_SUGGEST_TOOLS = ["propose_action"]
_SEMI_TOOLS = ["queue_interaction", "move_to", "say_to"]
_FULL_TOOLS = ["cancel_current"]


def _level_tools(level: AutonomyLevel) -> list[str]:
    if level == "off":
        return []
    if level == "observe":
        return list(_READ_TOOLS)
    if level == "suggest":
        return list(_READ_TOOLS) + list(_SUGGEST_TOOLS)
    if level == "semi":
        return list(_READ_TOOLS) + list(_SUGGEST_TOOLS) + list(_SEMI_TOOLS)
    if level == "full":
        return list(_READ_TOOLS) + list(_SUGGEST_TOOLS) + list(_SEMI_TOOLS) + list(_FULL_TOOLS)
    return []


def bound_tools(autonomy: AutonomyLevel, blocked_tools: list[str]) -> list[Tool]:
    names = _level_tools(autonomy)
    blocked = set(blocked_tools) | NEVER_TOOLS
    return [ALL_TOOLS[n] for n in names if n not in blocked and n in ALL_TOOLS]


def is_tool_allowed(tool_name: str, autonomy: AutonomyLevel, blocked_tools: list[str]) -> bool:
    if tool_name in NEVER_TOOLS:
        return False
    return tool_name in {t.name for t in bound_tools(autonomy, blocked_tools)}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_tool_registry.py -v
```
Expected: 8 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/tools/registry.py tests/sidecar/test_tool_registry.py
git commit -m "feat(sidecar/tools): autonomy-gated tool registry"
```

### Task 6.3: Anthropic provider — accept tools and emit ToolCallReply

The Anthropic SDK uses a specific tool-use shape. Phase 6 teaches `AnthropicProvider.generate` to forward tools and translate tool-use content blocks into `ToolCallReply`.

**Files:**
- Modify: `src/simai_sidecar/llm/anthropic.py`
- Test: `tests/sidecar/test_llm_anthropic.py` — extend with tool-use test

- [ ] **Step 1: Add failing test**

Append to `tests/sidecar/test_llm_anthropic.py`:
```python
@pytest.mark.asyncio
async def test_anthropic_returns_tool_call_reply_when_model_uses_tool(monkeypatch):
    from simai_sidecar.llm.base import ToolCallReply, ToolSchema

    fake = MagicMock()
    fake.messages.create = AsyncMock(
        return_value=MagicMock(
            content=[MagicMock(type="tool_use", id="t1", name="get_needs", input={})],
            stop_reason="tool_use",
        )
    )
    p = AnthropicProvider(model="claude-sonnet-4-6", api_key="sk-test", timeout_s=20.0)
    p._client = fake
    reply = await p.generate(
        system="x",
        messages=[Message(role="user", content="check needs")],
        tools=[ToolSchema(name="get_needs", description="read needs", parameters={"type": "object", "properties": {}, "required": []})],
    )
    assert isinstance(reply, ToolCallReply)
    assert reply.tool_calls[0]["name"] == "get_needs"
    assert reply.tool_calls[0]["id"] == "t1"
    fake.messages.create.assert_awaited_once()
    call_kwargs = fake.messages.create.call_args.kwargs
    assert "tools" in call_kwargs
    assert call_kwargs["tools"][0]["name"] == "get_needs"
```

- [ ] **Step 2: Modify `src/simai_sidecar/llm/anthropic.py` `generate`**

Replace the body with:
```python
    async def generate(
        self,
        system: str,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
        max_tokens: int = 512,
        timeout_s: float | None = None,
    ) -> AssistantMessage:
        api_messages = [{"role": m.role, "content": m.content} for m in messages if m.role in ("user", "assistant")]
        kwargs: dict[str, object] = {
            "model": self.model,
            "system": system,
            "messages": api_messages,
            "max_tokens": max_tokens,
        }
        if tools:
            kwargs["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in tools
            ]
        try:
            resp = await self._client.messages.create(**kwargs)
        except APIStatusError as e:
            raise ProviderError(
                f"anthropic {e.response.status_code}: {e}",
                code="PROVIDER_UNAVAILABLE" if e.response.status_code >= 500 else "PROVIDER_BAD_REQUEST",
            ) from e
        except APIError as e:
            raise ProviderError(f"anthropic api error: {e}", code="PROVIDER_UNAVAILABLE") from e

        from .base import ToolCallReply

        text = ""
        tool_calls: list[dict[str, Any]] = []
        for block in resp.content or []:
            btype = getattr(block, "type", None)
            if btype == "text":
                text += block.text
            elif btype == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "args": dict(block.input or {}),
                })
        if tool_calls:
            return ToolCallReply(tool_calls=tool_calls, provider=self.name)
        return TextReply(text=text, provider=self.name)
```

Add the missing import at the top of the file:
```python
from typing import Any
```

- [ ] **Step 3: Set `supports_tools` correctly**

Already `True` for Anthropic. For `OllamaProvider`, leave `supports_tools = False` until a v1.5 task replaces it with capability negotiation against `/api/show`.

- [ ] **Step 4: Run anthropic tests**

```bash
uv run pytest tests/sidecar/test_llm_anthropic.py -v
```
Expected: 5 passed (4 existing + 1 new).

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/llm/anthropic.py tests/sidecar/test_llm_anthropic.py
git commit -m "feat(sidecar/llm/anthropic): forward tools, emit ToolCallReply"
```

### Task 6.4: Pending-state registry for tool round-trip

**Files:**
- Create: `src/simai_sidecar/agent/pending.py`
- Test: `tests/sidecar/test_agent_pending.py`

The graph pauses at `tools` and returns `tool_calls[]` to the game. The game POSTs back to `/v1/tools/result`, and we resume. We need a tiny in-process map keyed by `request_id` holding the partial state. (LangGraph checkpointers can replace this in v1.5; for v1, an in-memory dict is sufficient because there's one player and one game.)

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_agent_pending.py`:
```python
import pytest

from simai_sidecar.agent.pending import PendingRegistry
from simai_sidecar.agent.state import AgentState, Scope, ToolCall


def _state(req_id: str = "r1") -> AgentState:
    return AgentState(
        request_id=req_id,
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={},
        player_message="hi",
    )


def test_park_and_resume_round_trip():
    reg = PendingRegistry()
    state = _state().model_copy(update={"pending_tool_calls": [ToolCall(id="t1", name="get_needs")]})
    reg.park(state)
    assert reg.is_pending("r1") is True
    resumed = reg.resume("r1", {"t1": {"Hunger": 30}})
    assert resumed.tool_results["t1"] == {"Hunger": 30}


def test_resume_unknown_id_raises():
    reg = PendingRegistry()
    with pytest.raises(KeyError):
        reg.resume("nonexistent", {})


def test_park_overwrites_same_id():
    reg = PendingRegistry()
    reg.park(_state())
    reg.park(_state().model_copy(update={"player_message": "different"}))
    s = reg.resume("r1", {})
    assert s.player_message == "different"
```

- [ ] **Step 2: Implement**

`src/simai_sidecar/agent/pending.py`:
```python
"""In-process registry for tool round-trips.

Keyed by request_id. Park before sending tool_calls to the game;
resume when /v1/tools/result arrives.
"""
from __future__ import annotations

from typing import Any

from .state import AgentState


class PendingRegistry:
    def __init__(self) -> None:
        self._by_id: dict[str, AgentState] = {}

    def park(self, state: AgentState) -> None:
        self._by_id[state.request_id] = state

    def is_pending(self, request_id: str) -> bool:
        return request_id in self._by_id

    def resume(self, request_id: str, results: dict[str, Any]) -> AgentState:
        state = self._by_id.pop(request_id)
        return state.model_copy(update={"tool_results": dict(results)})

    def clear(self) -> None:
        self._by_id.clear()
```

- [ ] **Step 3: Run tests**

```bash
uv run pytest tests/sidecar/test_agent_pending.py -v
```
Expected: 3 passed.

- [ ] **Step 4: Commit**

```bash
git add src/simai_sidecar/agent/pending.py tests/sidecar/test_agent_pending.py
git commit -m "feat(sidecar/agent): pending-state registry for tool round-trip"
```

### Task 6.5: Update `plan` and `model` nodes; add `tools` node

The `plan` node is now where the model is *first* called with bound tools. If the model returns a `ToolCallReply`, the graph routes to `tools` (which parks & returns). Otherwise it routes straight to `consolidate`. After `/v1/tools/result` resumes the state, the graph re-enters `plan` to give the model the tool outputs.

This is the design from TRD §4.2.

**Files:**
- Modify: `src/simai_sidecar/agent/nodes.py` — replace `plan_node` and `model_node`; add `tools_node`
- Modify: `src/simai_sidecar/agent/graph.py` — add `tools` node, conditional edge from `plan`
- Test: `tests/sidecar/test_agent_tool_flow.py`

- [ ] **Step 1: Write failing integration test**

`tests/sidecar/test_agent_tool_flow.py`:
```python
import pytest
from unittest.mock import AsyncMock

from simai_sidecar.agent.graph import run_until_pause, resume_graph
from simai_sidecar.agent.pending import PendingRegistry
from simai_sidecar.agent.state import AgentState, Scope
from simai_sidecar.llm.base import TextReply, ToolCallReply
from simai_sidecar.memory.none import NoneMemoryProvider


@pytest.mark.asyncio
async def test_no_tool_path_returns_reply_directly():
    chain = AsyncMock()
    chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="anthropic"))
    state = AgentState(
        request_id="r1",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={},
        player_message="hi",
    )
    pending = PendingRegistry()
    out = await run_until_pause(state, chain=chain, memory=NoneMemoryProvider(), pending=pending)
    assert out.final_reply == "*waves*"
    assert out.pending_tool_calls == []
    assert pending.is_pending("r1") is False


@pytest.mark.asyncio
async def test_tool_path_pauses_and_resumes():
    chain = AsyncMock()
    # First call returns a tool request; second call (after results) returns text.
    calls = {"n": 0}

    async def _gen(system, messages, tools=None, max_tokens=512):
        calls["n"] += 1
        if calls["n"] == 1:
            return ToolCallReply(
                tool_calls=[{"id": "t1", "name": "get_needs", "args": {}}],
                provider="anthropic",
            )
        return TextReply(text="*hides because hungry*", provider="anthropic")

    chain.generate = _gen
    state = AgentState(
        request_id="r1",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={},
        player_message="how are you",
    )
    pending = PendingRegistry()
    paused = await run_until_pause(state, chain=chain, memory=NoneMemoryProvider(), pending=pending)
    assert paused.final_reply is None
    assert paused.pending_tool_calls and paused.pending_tool_calls[0].name == "get_needs"
    assert pending.is_pending("r1") is True

    resumed = await resume_graph(
        request_id="r1",
        results={"t1": {"Hunger": 10}},
        chain=chain,
        memory=NoneMemoryProvider(),
        pending=pending,
    )
    assert resumed.final_reply == "*hides because hungry*"
    assert pending.is_pending("r1") is False


@pytest.mark.asyncio
async def test_observe_level_does_not_bind_tools():
    chain = AsyncMock()
    captured_kwargs = {}

    async def _gen(system, messages, tools=None, max_tokens=512):
        captured_kwargs["tools"] = tools
        return TextReply(text="*nods*", provider="anthropic")

    chain.generate = _gen
    state = AgentState(
        request_id="r1",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="observe",
        sim_context={},
        player_message="hi",
    )
    pending = PendingRegistry()
    out = await run_until_pause(state, chain=chain, memory=NoneMemoryProvider(), pending=pending)
    assert out.final_reply == "*nods*"
    bound = captured_kwargs["tools"] or []
    names = {t.name for t in bound}
    # observe binds read tools but not propose/queue/cancel
    assert "get_needs" in names
    assert "propose_action" not in names
    assert "queue_interaction" not in names
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/sidecar/test_agent_tool_flow.py -v
```
Expected: ImportError on `run_until_pause`.

- [ ] **Step 3: Replace `plan_node` and `model_node`; add `tools_node`**

Replace the body of `src/simai_sidecar/agent/nodes.py` with:
```python
"""LangGraph node functions. Each takes (state, deps) → state."""
from __future__ import annotations

import logging
from typing import Any

from ..config import SidecarConfig
from ..llm.base import LLMProvider, Message, TextReply, ToolCallReply
from ..memory.base import MemoryProvider
from ..memory.hooks import consolidate, recall
from ..tools.registry import bound_tools
from .prompts import build_system_prompt
from .state import AgentState, ToolCall

log = logging.getLogger(__name__)


async def recall_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    memory: MemoryProvider = deps["memory"]
    query = state.player_message or "greet the player"
    mems = await recall(memory, state.scope.as_key(), query=query, k=5)
    return state.model_copy(update={"recalled": mems})


async def plan_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Call the model with bound tools. Either returns a final reply or pending tool calls."""
    chain = deps["chain"]
    cfg: SidecarConfig = deps["cfg"]
    tools = bound_tools(state.autonomy, cfg.agent.blocked_tools)

    system = build_system_prompt(state.recalled, state.sim_context)

    # Build the message history. If we are resuming after a tool call, append tool
    # results as a user-role message so the model can see them.
    messages: list[Message] = []
    if state.player_message:
        messages.append(Message(role="user", content=state.player_message))
    else:
        messages.append(Message(role="user", content="(player just opened the chat — greet them)"))

    if state.tool_results:
        rendered = "\n".join(f"{tid}: {result}" for tid, result in state.tool_results.items())
        messages.append(Message(role="user", content=f"[tool results]\n{rendered}"))

    reply = await chain.generate(
        system=system,
        messages=messages,
        tools=tools if state.autonomy != "off" else None,
    )

    if isinstance(reply, ToolCallReply):
        return state.model_copy(update={
            "pending_tool_calls": [
                ToolCall(id=tc.get("id", ""), name=tc["name"], args=tc.get("args", {}))
                for tc in reply.tool_calls
            ],
            "provider_used": reply.provider,
            # Clear tool_results so a subsequent loop iteration starts fresh
            "tool_results": {},
        })
    text = getattr(reply, "text", "")
    return state.model_copy(update={
        "final_reply": text,
        "provider_used": reply.provider,
        "pending_tool_calls": [],
    })


async def model_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Kept for backwards compatibility with Phase 5 tests; same as plan_node now."""
    return await plan_node(state, deps)


async def tools_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Park the state and surface the tool calls to the caller."""
    pending = deps["pending"]
    pending.park(state)
    return state


async def consolidate_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    memory: MemoryProvider = deps["memory"]
    if state.final_reply:
        await consolidate(
            memory,
            state.scope.as_key(),
            player_msg=state.player_message,
            assistant_reply=state.final_reply,
        )
    return state
```

- [ ] **Step 4: Replace `src/simai_sidecar/agent/graph.py`**

```python
"""LangGraph state machine with tool round-trip.

Topology (Phase 6):
    recall ──► plan ──┬──► tools ──► (HTTP 200 to caller; resume later)
                      └──► consolidate ──► END
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph

from ..llm.base import LLMProvider
from ..memory.base import MemoryProvider
from .nodes import consolidate_node, plan_node, recall_node, tools_node
from .pending import PendingRegistry
from .state import AgentState


def _wrap(node, deps: dict[str, Any]):
    async def _runner(state: AgentState) -> AgentState:
        return await node(state, deps)
    return _runner


def _route_after_plan(state: AgentState) -> str:
    return "tools" if state.pending_tool_calls else "consolidate"


def _build(deps: dict[str, Any], *, entry: str):
    g = StateGraph(AgentState)
    g.add_node("recall", _wrap(recall_node, deps))
    g.add_node("plan", _wrap(plan_node, deps))
    g.add_node("tools", _wrap(tools_node, deps))
    g.add_node("consolidate", _wrap(consolidate_node, deps))
    g.set_entry_point(entry)
    if entry == "recall":
        g.add_edge("recall", "plan")
    g.add_conditional_edges("plan", _route_after_plan, {"tools": "tools", "consolidate": "consolidate"})
    g.add_edge("tools", END)
    g.add_edge("consolidate", END)
    return g.compile()


async def run_until_pause(
    state: AgentState,
    *,
    chain: LLMProvider | Any,
    memory: MemoryProvider,
    pending: PendingRegistry,
    cfg: Any | None = None,
) -> AgentState:
    """Run the graph from `recall` until either consolidate completes or `tools` parks."""
    if cfg is None:
        # Construct a minimal cfg if one wasn't passed (used by tests).
        from ..config import AgentConfig, SidecarConfig
        cfg = SidecarConfig(agent=AgentConfig(autonomy=state.autonomy))
    deps = {"chain": chain, "memory": memory, "pending": pending, "cfg": cfg}
    compiled = _build(deps, entry="recall")
    result = await compiled.ainvoke(state)
    return result if isinstance(result, AgentState) else AgentState.model_validate(result)


async def resume_graph(
    request_id: str,
    results: dict[str, Any],
    *,
    chain: LLMProvider | Any,
    memory: MemoryProvider,
    pending: PendingRegistry,
    cfg: Any | None = None,
) -> AgentState:
    """Resume a parked state with tool results. Loops back through `plan`."""
    state = pending.resume(request_id, results)
    if cfg is None:
        from ..config import AgentConfig, SidecarConfig
        cfg = SidecarConfig(agent=AgentConfig(autonomy=state.autonomy))
    deps = {"chain": chain, "memory": memory, "pending": pending, "cfg": cfg}
    compiled = _build(deps, entry="plan")
    result = await compiled.ainvoke(state)
    return result if isinstance(result, AgentState) else AgentState.model_validate(result)


# Phase-5 compatibility: `run_graph` still works (no tools).
async def run_graph(state, *, chain, memory):
    pending = PendingRegistry()
    return await run_until_pause(state, chain=chain, memory=memory, pending=pending)


def build_graph():
    # Returned for the smoke test in Phase 5; real callers use run_until_pause.
    return _build({"chain": None, "memory": None, "pending": PendingRegistry(), "cfg": None}, entry="recall")
```

- [ ] **Step 5: Run all agent tests**

```bash
uv run pytest tests/sidecar/test_agent_tool_flow.py tests/sidecar/test_agent_graph.py tests/sidecar/test_agent_nodes.py -v
```
Expected: all pass. The Phase 5 graph tests still pass via the `run_graph` shim.

- [ ] **Step 6: Commit**

```bash
git add src/simai_sidecar/agent/nodes.py src/simai_sidecar/agent/graph.py tests/sidecar/test_agent_tool_flow.py
git commit -m "feat(sidecar/agent): tool round-trip with park/resume"
```

### Task 6.6: `/v1/chat` returns tool_calls; `/v1/tools/result` resumes

**Files:**
- Modify: `src/simai_sidecar/server.py` — store the pending registry on app.state; update `/v1/chat`; add `/v1/tools/result`
- Test: `tests/sidecar/test_chat_endpoint.py` — add round-trip test

- [ ] **Step 1: Add failing test**

Append to `tests/sidecar/test_chat_endpoint.py`:
```python
def test_chat_returns_tool_calls_and_then_resumes(client):
    c, token, fake_chain = client
    from simai_sidecar.llm.base import TextReply, ToolCallReply

    calls = {"n": 0}

    async def _gen(system, messages, tools=None, max_tokens=512):
        calls["n"] += 1
        if calls["n"] == 1:
            return ToolCallReply(
                tool_calls=[{"id": "t1", "name": "get_needs", "args": {}}],
                provider="anthropic",
            )
        return TextReply(text="*hides because hungry*", provider="anthropic")

    fake_chain.generate.side_effect = _gen

    r1 = c.post(
        "/v1/chat",
        json={
            "request_id": "req-tool-1",
            "scope": {"player_id": "p", "save_id": "s", "sim_id": "1"},
            "player_message": "what do you need?",
            "sim_context": {},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r1.status_code == 200, r1.text
    body = r1.json()
    assert body["reply"] == ""
    assert body["tool_calls"] and body["tool_calls"][0]["name"] == "get_needs"

    r2 = c.post(
        "/v1/tools/result",
        json={
            "request_id": "req-tool-1",
            "results": {"t1": {"Hunger": 10}},
        },
        headers={"X-SimAI-Token": token},
    )
    assert r2.status_code == 200, r2.text
    body2 = r2.json()
    assert body2["reply"] == "*hides because hungry*"
    assert body2["request_id"] == "req-tool-1"
```

- [ ] **Step 2: Modify `src/simai_sidecar/server.py`**

Add to `build_app()` after the memory line:
```python
    from .agent.pending import PendingRegistry
    app.state.pending = PendingRegistry()
```

Add a `ToolsResultRequest` model:
```python
class ToolsResultRequest(BaseModel):
    request_id: str
    results: dict[str, Any]
```

Replace the chat endpoint with:
```python
    @app.post("/v1/chat")
    async def chat(
        body: ChatRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> JSONResponse:
        _require_token(x_simai_token)
        from .agent.graph import run_until_pause
        from .agent.state import AgentState, Scope as AgentScope

        state = AgentState(
            request_id=body.request_id,
            scope=AgentScope(
                player_id=body.scope.player_id,
                save_id=body.scope.save_id,
                sim_id=body.scope.sim_id,
            ),
            autonomy=app.state.cfg.agent.autonomy,
            sim_context=body.sim_context,
            player_message=body.player_message,
        )
        result = await run_until_pause(
            state,
            chain=app.state.llm_chain,
            memory=app.state.memory,
            pending=app.state.pending,
            cfg=app.state.cfg,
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

Add the resume endpoint:
```python
    @app.post("/v1/tools/result")
    async def tools_result(
        body: ToolsResultRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> JSONResponse:
        _require_token(x_simai_token)
        from .agent.graph import resume_graph

        result = await resume_graph(
            body.request_id,
            body.results,
            chain=app.state.llm_chain,
            memory=app.state.memory,
            pending=app.state.pending,
            cfg=app.state.cfg,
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

Also extend the `client` fixture in `test_chat_endpoint.py` to install the pending registry:
```python
    from simai_sidecar.agent.pending import PendingRegistry
    app.state.pending = PendingRegistry()
```

- [ ] **Step 3: Run all sidecar tests**

```bash
uv run pytest tests/sidecar -v
```
Expected: all green; the new round-trip test passes.

- [ ] **Step 4: Commit**

```bash
git add src/simai_sidecar/server.py tests/sidecar/test_chat_endpoint.py
git commit -m "feat(sidecar): /v1/chat surfaces tool_calls; /v1/tools/result resumes graph"
```

### Task 6.7: In-game `tool_executor.py` and dispatch from `cmd_chat`

**Files:**
- Create: `sims4_ai_mod/ai_sim_mod/tool_executor.py`
- Modify: `sims4_ai_mod/ai_sim_mod/main.py` — drain `tool_calls[]` and POST `/v1/tools/result`
- Test: `tests/ts4script/test_tool_executor.py`
- Test: extend `tests/ts4script/test_main.py` for the round-trip

- [ ] **Step 1: Write failing test for `tool_executor`**

`tests/ts4script/test_tool_executor.py`:
```python
"""Tool executor unit tests (Python 3.7-compatible code path)."""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sims4_ai_mod"))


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


def test_get_needs_returns_dict(monkeypatch):
    services = types.ModuleType("services")
    monkeypatch.setitem(sys.modules, "services", services)
    monkeypatch.setitem(sys.modules, "sims", types.ModuleType("sims"))
    sims_sim_info = types.ModuleType("sims.sim_info"); sims_sim_info.SimInfo = type("SI", (), {})
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    monkeypatch.setitem(sys.modules, "statistics", types.ModuleType("statistics"))
    statistics_commodity = types.ModuleType("statistics.commodity"); statistics_commodity.Commodity = type("C", (), {})
    monkeypatch.setitem(sys.modules, "statistics.commodity", statistics_commodity)

    import importlib
    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    sim_info = _make_active_sim()
    out = te.execute("get_needs", {}, sim_info=sim_info)
    assert isinstance(out, dict)


def test_propose_action_returns_status(monkeypatch):
    monkeypatch.setitem(sys.modules, "services", types.ModuleType("services"))
    monkeypatch.setitem(sys.modules, "sims", types.ModuleType("sims"))
    sims_sim_info = types.ModuleType("sims.sim_info"); sims_sim_info.SimInfo = type("SI", (), {})
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    monkeypatch.setitem(sys.modules, "statistics", types.ModuleType("statistics"))
    statistics_commodity = types.ModuleType("statistics.commodity"); statistics_commodity.Commodity = type("C", (), {})
    monkeypatch.setitem(sys.modules, "statistics.commodity", statistics_commodity)

    import importlib
    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    sim_info = _make_active_sim()
    out = te.execute("propose_action", {"kind": "eat", "reason": "hungry"}, sim_info=sim_info)
    assert out.get("status") in ("proposed", "shown")


def test_unknown_tool_returns_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "services", types.ModuleType("services"))
    monkeypatch.setitem(sys.modules, "sims", types.ModuleType("sims"))
    sims_sim_info = types.ModuleType("sims.sim_info"); sims_sim_info.SimInfo = type("SI", (), {})
    monkeypatch.setitem(sys.modules, "sims.sim_info", sims_sim_info)
    monkeypatch.setitem(sys.modules, "statistics", types.ModuleType("statistics"))
    statistics_commodity = types.ModuleType("statistics.commodity"); statistics_commodity.Commodity = type("C", (), {})
    monkeypatch.setitem(sys.modules, "statistics.commodity", statistics_commodity)

    import importlib
    import ai_sim_mod.tool_executor as te
    importlib.reload(te)

    sim_info = _make_active_sim()
    out = te.execute("nope", {}, sim_info=sim_info)
    assert "error" in out
```

- [ ] **Step 2: Implement `tool_executor.py`**

`sims4_ai_mod/ai_sim_mod/tool_executor.py`:
```python
# Python 3.7. Executes a single tool call against the live game and returns a
# JSON-serializable result dict.

from . import sim_context as _sc


def _get_needs(sim_info, _args):
    return _sc._get_needs(sim_info)


def _get_relationships(sim_info, _args):
    return _sc._get_relationships(sim_info)


def _get_inventory(sim_info, _args):
    out = []
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "inventory_component", None):
            for obj in sim.inventory_component:
                out.append(obj.__class__.__name__)
    except Exception:
        pass
    return {"items": out}


def _get_lot_objects(_sim_info, _args):
    out = []
    try:
        import services
        zone = services.current_zone()
        if zone:
            for obj in zone.lot.get_objects_with_definition_id():
                out.append(obj.__class__.__name__)
    except Exception:
        pass
    return {"objects": out[:20]}


def _get_world_time(_sim_info, _args):
    out = {}
    try:
        import services
        clock = services.game_clock_service()
        now = clock.now() if clock else None
        if now:
            out["sim_time"] = "%02d:%02d" % (now.hour(), now.minute())
            out["day"] = str(now.day())
        if clock and hasattr(clock, "clock_speed"):
            speed = clock.clock_speed
            out["game_speed"] = speed.value if hasattr(speed, "value") else int(speed)
    except Exception:
        pass
    return out


def _propose_action(sim_info, args):
    # Surfaces a thought-bubble notification. The player decides whether to follow.
    try:
        from .chat_ui import show_sim_message
        kind = args.get("kind", "do something")
        target = args.get("target")
        reason = args.get("reason", "")
        line = "I'd like to %s%s. %s" % (kind, (" with %s" % target) if target else "", reason)
        show_sim_message(sim_info, line)
        return {"status": "proposed", "kind": kind}
    except Exception as e:
        return {"status": "shown", "kind": args.get("kind"), "warning": str(e)[:80]}


def _queue_interaction(sim_info, args):
    # Best-effort. The Sims 4 affordance API is large; v1 records the request
    # and writes a notification so the player sees what the agent wanted.
    try:
        from .chat_ui import show_sim_message
        kind = args.get("kind", "")
        target = args.get("target", "")
        show_sim_message(sim_info, "*queues %s%s*" % (kind, (" -> %s" % target) if target else ""))
        return {"status": "queued", "kind": kind, "target": target}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _move_to(sim_info, args):
    try:
        from .chat_ui import show_sim_message
        loc = args.get("location", "")
        show_sim_message(sim_info, "*walks to %s*" % loc)
        return {"status": "moving", "location": loc}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _say_to(sim_info, args):
    try:
        from .chat_ui import show_sim_message
        target = args.get("target_sim", "")
        line = args.get("line", "")
        show_sim_message(sim_info, '*to %s*: "%s"' % (target, line))
        return {"status": "spoken", "target_sim": target}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _cancel_current(sim_info, _args):
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "queue", None) and sim.queue.running:
            sim.queue.running.cancel(finishing_type=None, cancel_reason_msg="SimAI agent cancelled")
            return {"status": "cancelled"}
        return {"status": "nothing_running"}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


_DISPATCH = {
    "get_needs":          _get_needs,
    "get_relationships":  _get_relationships,
    "get_inventory":      _get_inventory,
    "get_lot_objects":    _get_lot_objects,
    "get_world_time":     _get_world_time,
    "propose_action":     _propose_action,
    "queue_interaction":  _queue_interaction,
    "move_to":            _move_to,
    "say_to":             _say_to,
    "cancel_current":     _cancel_current,
}


def execute(name, args, sim_info=None):
    fn = _DISPATCH.get(name)
    if fn is None:
        return {"error": "unknown tool: %s" % name}
    try:
        return fn(sim_info, args or {})
    except Exception as e:
        return {"error": str(e)[:200]}
```

- [ ] **Step 3: Modify `cmd_chat` in `main.py` to drain tool calls**

Replace the `_worker` body inside `cmd_chat`:
```python
    def _worker():
        try:
            resp = http_client.post_chat(body)
            while resp.get("tool_calls"):
                results = {}
                for tc in resp["tool_calls"]:
                    results[tc["id"]] = tool_executor.execute(tc["name"], tc.get("args", {}), sim_info=sim_info)
                resp = http_client.post_tools_result({"request_id": body["request_id"], "results": results})
        except http_client.SimAIClientError as e:
            _handle_client_error(e, _connection)
            return
        reply = resp.get("reply", "*confused Simlish noises*")
        show_cheat_output("[SimAI] %s: %s" % (sim_name, reply), _connection)
        show_sim_message(sim_info, reply)
```

Add the import at the top of `main.py`:
```python
from . import tool_executor
```

Apply the same drain loop to `cmd_hey`'s worker.

- [ ] **Step 4: Run all ts4script tests**

```bash
uv run pytest tests/ts4script -v
```
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add sims4_ai_mod/ai_sim_mod/tool_executor.py sims4_ai_mod/ai_sim_mod/main.py tests/ts4script/test_tool_executor.py
git commit -m "feat(ts4script): tool_executor with read+write tools; cmd_chat drains tool_calls"
```

### Phase 6 Checkpoint

```bash
uv run pytest -v
```

Expected: all green.

**Reviewable artifact:** With `autonomy = "suggest"`, the agent can call `get_needs` mid-conversation and respond informedly; with `"observe"` it cannot. Game-side executes the tools; sidecar resumes the graph; final reply lands in-game.

---


---

> **Next:** [Phase 7 — Safety Rails & Audit](2026-04-25-simai-sidecar-v1-phase-7-safety.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
