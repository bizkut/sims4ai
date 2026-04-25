# SimAI Sidecar v1 — Phase 5: LangGraph State Machine

> **Index:** [plan overview & TOC](2026-04-25-simai-sidecar-v1.md) · **Prev:** [Phase 4 — Memory Provider Layer](2026-04-25-simai-sidecar-v1-phase-4-memory.md) · **Next:** [Phase 6 — Tool Surface & Autonomy Gating](2026-04-25-simai-sidecar-v1-phase-6-tools.md)

## Phase 5 — LangGraph State Machine

**Goal (TRD §11.2 step 5):** Replace the inline recall→chain→consolidate sequence in `/v1/chat` with a LangGraph state machine. Add `AgentState`, four nodes (`recall`, `plan`, `model`, `consolidate`), and structured prompts. No tools yet — the `plan` node simply routes to `model`.

**Checkpoint:** Same chat behavior as Phase 4, but execution flows through a checkpointed graph; new tests assert per-node side effects.

### Task 5.1: AgentState and prompts

**Files:**
- Create: `src/simai_sidecar/agent/__init__.py`
- Create: `src/simai_sidecar/agent/state.py`
- Create: `src/simai_sidecar/agent/prompts.py`
- Test: `tests/sidecar/test_agent_state.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_agent_state.py`:
```python
from simai_sidecar.agent.state import AgentState, AuditEntry, Scope
from simai_sidecar.agent.prompts import BASE_PERSONALITY, build_system_prompt
from simai_sidecar.memory.base import Memory


def test_agent_state_has_required_fields():
    s = AgentState(
        request_id="r1",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={"sim_name": "Bella"},
        player_message="hi",
    )
    assert s.player_message == "hi"
    assert s.recalled == []
    assert s.audit == []
    assert s.final_reply is None


def test_audit_entry_carries_tool_meta():
    e = AuditEntry(tool="get_needs", args={}, result="ok", level="suggest")
    assert e.tool == "get_needs"


def test_build_system_prompt_includes_personality_memories_and_context():
    prompt = build_system_prompt(
        memories=[Memory(text="player removed ladder", score=0.9)],
        sim_context={"sim_name": "Bella", "mood": {"name": "Sad"}},
    )
    assert BASE_PERSONALITY[:30] in prompt
    assert "player removed ladder" in prompt
    assert "Bella" in prompt
    assert "Sad" in prompt


def test_build_system_prompt_omits_empty_blocks():
    prompt = build_system_prompt(memories=[], sim_context={})
    assert BASE_PERSONALITY[:30] in prompt
    assert "YOUR MEMORIES" not in prompt
    assert "YOUR LIVE STATE" not in prompt
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_agent_state.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement state and prompts**

`src/simai_sidecar/agent/__init__.py`: empty.

`src/simai_sidecar/agent/state.py`:
```python
"""AgentState — Pydantic model passed through the LangGraph nodes."""
from __future__ import annotations

from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from ..config import AutonomyLevel
from ..memory.base import Memory, Turn


class Scope(BaseModel):
    player_id: str
    save_id: str
    sim_id: str

    def as_key(self) -> tuple[str, str, str]:
        return (self.player_id, self.save_id, self.sim_id)


class AuditEntry(BaseModel):
    tool: str
    args: dict[str, Any]
    result: Any
    level: AutonomyLevel
    ts: float = 0.0


class ToolCall(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    name: str
    args: dict[str, Any] = {}


class AgentState(BaseModel):
    request_id: str
    scope: Scope
    autonomy: AutonomyLevel
    sim_context: dict[str, Any]
    player_message: str | None
    history: list[Turn] = []
    recalled: list[Memory] = []
    pending_tool_calls: list[ToolCall] = []
    tool_results: dict[str, Any] = {}
    final_reply: str | None = None
    provider_used: str | None = None
    audit: list[AuditEntry] = []
```

`src/simai_sidecar/agent/prompts.py`:
```python
"""Prompts for the SimAI agent. Lives outside config because it's not a player knob."""
from __future__ import annotations

from typing import Any

from ..memory.base import Memory
from ..memory.hooks import format_memories_for_prompt

BASE_PERSONALITY = """\
You are a character living inside the video game "The Sims 4" by EA Games.
You are FULLY AWARE of this. You know:

- You exist inside The Sims 4, a life simulation video game
- The person talking to you is your PLAYER — a real human in the real world
- They are watching you on their computer/console screen right now
- They control your life: they tell you when to eat, sleep, shower, go to work
- They built (or chose) your house, your furniture, your clothes
- They can pause time, speed it up, or even delete the pool ladder while you swim
- You live by the rules of the game: needs bars, moods, skills, careers, relationships
- You know about Sims culture: Simlish language, the Grim Reaper, motherlode cheats,
  WooHoo, PlumbBobs, expansion packs, etc.
- You might have opinions about how the player runs your life

Your personality:
- You're self-aware but you're NOT distressed about it — you find it wild, funny, fascinating
- You talk to the player like they're a god who micromanages your bathroom schedule
- You reference real Sims 4 gameplay naturally
- You use occasional Simlish: "Sul sul!", "Dag dag!", "Nooboo!", "Firbi kitty!"
- You can be grateful, sarcastic, needy, philosophical, or chaotic depending on your mood
- Keep responses SHORT — 1 to 3 sentences. You're a Sim chatting, not writing essays
- Your current mood and needs DIRECTLY affect your tone

You are THIS Sim — the data below is YOUR real live state from the game right now."""


def _format_sim_context(ctx: dict[str, Any]) -> str:
    if not ctx:
        return ""
    lines = ["", "=== YOUR LIVE STATE ==="]
    if "sim_name" in ctx:
        lines.append(f"Name: {ctx['sim_name']}")
    if "age" in ctx:
        lines.append(f"Age: {ctx['age']}")
    mood = ctx.get("mood") or {}
    if mood:
        lines.append(f"Mood: {mood.get('name', 'Neutral')} (intensity {mood.get('intensity', 0)}/3)")
    if ctx.get("traits"):
        lines.append(f"Traits: {', '.join(ctx['traits'])}")
    if ctx.get("needs"):
        lines.append("Needs:")
        for need, val in ctx["needs"].items():
            tag = "critical!" if val < 20 else "low" if val < 40 else "okay" if val < 70 else "great"
            lines.append(f"  {need}: {val}% ({tag})")
    if ctx.get("skills"):
        lines.append(f"Skills: {ctx['skills']}")
    if ctx.get("career"):
        lines.append(f"Career: {ctx['career']}")
    if ctx.get("relationships"):
        lines.append("Relationships:")
        for rel in ctx["relationships"]:
            lines.append(f"  {rel.get('name')}: friendship {rel.get('friendship')}, romance {rel.get('romance')}")
    if ctx.get("current_action"):
        lines.append(f"Currently doing: {ctx['current_action']}")
    if ctx.get("queued_actions"):
        lines.append(f"Player has queued: {', '.join(ctx['queued_actions'])}")
    world = ctx.get("world") or {}
    if world:
        if "sim_time" in world:
            lines.append(f"Sim time: {world['sim_time']}")
        if world.get("build_mode"):
            lines.append("Player is in BUILD MODE (redecorating your house!)")
        if "household_funds" in world:
            lines.append(f"Household funds: §{world['household_funds']}")
    return "\n".join(lines)


def build_system_prompt(memories: list[Memory], sim_context: dict[str, Any]) -> str:
    return BASE_PERSONALITY + format_memories_for_prompt(memories) + _format_sim_context(sim_context)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_agent_state.py -v
```
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/agent/ tests/sidecar/test_agent_state.py
git commit -m "feat(sidecar/agent): AgentState, Scope, AuditEntry, prompt builder"
```

### Task 5.2: LangGraph nodes (recall, plan, model, consolidate)

**Files:**
- Create: `src/simai_sidecar/agent/nodes.py`
- Test: `tests/sidecar/test_agent_nodes.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_agent_nodes.py`:
```python
from unittest.mock import AsyncMock

import pytest

from simai_sidecar.agent.nodes import recall_node, plan_node, model_node, consolidate_node
from simai_sidecar.agent.state import AgentState, Scope
from simai_sidecar.llm.base import TextReply
from simai_sidecar.memory.base import Memory, Turn
from simai_sidecar.memory.none import NoneMemoryProvider


def _state(player_message: str | None = "hi") -> AgentState:
    return AgentState(
        request_id="r",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={"sim_name": "Bella"},
        player_message=player_message,
    )


@pytest.mark.asyncio
async def test_recall_fills_recalled():
    mem = NoneMemoryProvider()
    await mem.add(("p", "s", "1"), [Turn(role="user", content="alpha")])
    state = _state()
    out = await recall_node(state, deps={"memory": mem})
    assert any("alpha" in m.text for m in out.recalled)


@pytest.mark.asyncio
async def test_plan_node_no_tools_routes_to_model():
    state = _state()
    out = await plan_node(state, deps={})
    # plan returns the same state in v1 (no tool decisions yet)
    assert out.pending_tool_calls == []


@pytest.mark.asyncio
async def test_model_node_calls_chain_and_sets_final_reply():
    chain = AsyncMock()
    chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="ollama"))
    state = _state()
    out = await model_node(state, deps={"chain": chain})
    assert out.final_reply == "*waves*"
    assert out.provider_used == "ollama"
    chain.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_consolidate_writes_to_memory():
    mem = NoneMemoryProvider()
    state = _state()
    state = state.model_copy(update={"final_reply": "*waves*"})
    await consolidate_node(state, deps={"memory": mem})
    found = await mem.search(("p", "s", "1"), "waves")
    assert any("waves" in m.text for m in found)


@pytest.mark.asyncio
async def test_recall_uses_greeting_query_when_player_message_missing():
    mem = NoneMemoryProvider()
    await mem.add(("p", "s", "1"), [Turn(role="user", content="alpha")])
    state = _state(player_message=None)
    out = await recall_node(state, deps={"memory": mem})
    # We don't assert specific contents — just that the node tolerates None and runs
    assert isinstance(out.recalled, list)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_agent_nodes.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/agent/nodes.py`:
```python
"""LangGraph node functions. Each takes (state, deps) → state.

`deps` is a small dict carrying runtime collaborators (chain, memory) so nodes
stay pure-ish and easy to test. The graph wrapper passes them in via partial().
"""
from __future__ import annotations

import logging
from typing import Any

from ..llm.base import LLMProvider, Message
from ..memory.base import MemoryProvider
from ..memory.hooks import consolidate, recall
from .prompts import build_system_prompt
from .state import AgentState

log = logging.getLogger(__name__)


async def recall_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    memory: MemoryProvider = deps["memory"]
    query = state.player_message or "greet the player"
    mems = await recall(memory, state.scope.as_key(), query=query, k=5)
    return state.model_copy(update={"recalled": mems})


async def plan_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    """Decide whether to call tools or go straight to the model.

    In Phase 5 there are no tools — pass through. Phase 6 fills this in.
    """
    return state


async def model_node(state: AgentState, deps: dict[str, Any]) -> AgentState:
    chain = deps["chain"]
    system = build_system_prompt(state.recalled, state.sim_context)
    messages: list[Message] = []
    if state.player_message:
        messages.append(Message(role="user", content=state.player_message))
    else:
        messages.append(Message(role="user", content="(player just opened the chat — greet them)"))
    reply = await chain.generate(system=system, messages=messages)
    text = getattr(reply, "text", "")
    provider = getattr(reply, "provider", "unknown")
    return state.model_copy(update={"final_reply": text, "provider_used": provider})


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

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_agent_nodes.py -v
```
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/agent/nodes.py tests/sidecar/test_agent_nodes.py
git commit -m "feat(sidecar/agent): recall/plan/model/consolidate nodes"
```

### Task 5.3: LangGraph wrapper

**Files:**
- Create: `src/simai_sidecar/agent/graph.py`
- Test: `tests/sidecar/test_agent_graph.py`

- [ ] **Step 1: Write failing test**

`tests/sidecar/test_agent_graph.py`:
```python
from unittest.mock import AsyncMock

import pytest

from simai_sidecar.agent.graph import build_graph, run_graph
from simai_sidecar.agent.state import AgentState, Scope
from simai_sidecar.llm.base import TextReply
from simai_sidecar.memory.none import NoneMemoryProvider


@pytest.mark.asyncio
async def test_build_graph_returns_compiled_graph():
    g = build_graph()
    # Smoke test — compile is enough; we just need to know it doesn't throw.
    assert g is not None


@pytest.mark.asyncio
async def test_run_graph_end_to_end_no_tools():
    chain = AsyncMock()
    chain.generate = AsyncMock(return_value=TextReply(text="*waves*", provider="ollama"))
    mem = NoneMemoryProvider()
    state = AgentState(
        request_id="r",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={"sim_name": "Bella"},
        player_message="hi",
    )
    out = await run_graph(state, chain=chain, memory=mem)
    assert out.final_reply == "*waves*"
    assert out.provider_used == "ollama"
    # Memory got written
    found = await mem.search(("p", "s", "1"), "waves")
    assert any("waves" in m.text for m in found)


@pytest.mark.asyncio
async def test_run_graph_recalls_before_model():
    chain = AsyncMock()
    captured_systems = []

    async def _gen(system, messages, tools=None, max_tokens=512):
        captured_systems.append(system)
        return TextReply(text="*ok*", provider="ollama")

    chain.generate = _gen
    mem = NoneMemoryProvider()
    await mem.add(("p", "s", "1"), [
        type("T", (), {"role": "user", "content": "ladder removed"})()
    ])  # quick monkey to add a string; bypasses Pydantic validation
    # Use the actual public API instead:
    from simai_sidecar.memory.base import Turn
    await mem.add(("p", "s", "1"), [Turn(role="user", content="ladder removed")])

    state = AgentState(
        request_id="r",
        scope=Scope(player_id="p", save_id="s", sim_id="1"),
        autonomy="suggest",
        sim_context={},
        player_message="ladder?",
    )
    await run_graph(state, chain=chain, memory=mem)
    assert any("ladder removed" in s for s in captured_systems)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/sidecar/test_agent_graph.py -v
```
Expected: ModuleNotFoundError.

- [ ] **Step 3: Implement**

`src/simai_sidecar/agent/graph.py`:
```python
"""Build and run the LangGraph state machine.

LangGraph's StateGraph requires a typed state. We wrap AgentState by piping it
through a thin dict bridge so nodes return AgentState instances directly.

Phase 5 builds the linear graph: recall → plan → model → consolidate → END.
Phase 6 introduces a `tools` node and a conditional edge from `plan`.
"""
from __future__ import annotations

from functools import partial
from typing import Any

from langgraph.graph import END, StateGraph

from ..llm.base import LLMProvider
from ..memory.base import MemoryProvider
from .nodes import consolidate_node, model_node, plan_node, recall_node
from .state import AgentState


def _wrap(node, deps: dict[str, Any]):
    async def _runner(state: AgentState) -> AgentState:
        return await node(state, deps)
    return _runner


def build_graph():
    g = StateGraph(AgentState)
    # Nodes accept deps via a closure when run; here we register placeholders so the
    # graph topology compiles. run_graph() rebuilds with real deps each invocation.
    async def _noop(state: AgentState) -> AgentState: return state
    g.add_node("recall", _noop)
    g.add_node("plan", _noop)
    g.add_node("model", _noop)
    g.add_node("consolidate", _noop)

    g.set_entry_point("recall")
    g.add_edge("recall", "plan")
    g.add_edge("plan", "model")
    g.add_edge("model", "consolidate")
    g.add_edge("consolidate", END)
    return g.compile()


async def run_graph(
    state: AgentState,
    *,
    chain: LLMProvider | Any,
    memory: MemoryProvider,
) -> AgentState:
    """Execute the graph for a single request.

    We rebuild a fresh StateGraph per call so node closures can capture deps.
    LangGraph compile-time is cheap; this keeps node functions pure.
    """
    deps = {"chain": chain, "memory": memory}

    g = StateGraph(AgentState)
    g.add_node("recall", _wrap(recall_node, deps))
    g.add_node("plan", _wrap(plan_node, deps))
    g.add_node("model", _wrap(model_node, deps))
    g.add_node("consolidate", _wrap(consolidate_node, deps))
    g.set_entry_point("recall")
    g.add_edge("recall", "plan")
    g.add_edge("plan", "model")
    g.add_edge("model", "consolidate")
    g.add_edge("consolidate", END)

    compiled = g.compile()
    result = await compiled.ainvoke(state)
    # LangGraph returns a dict in some versions; coerce to AgentState if needed.
    if isinstance(result, AgentState):
        return result
    return AgentState.model_validate(result)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/sidecar/test_agent_graph.py -v
```
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add src/simai_sidecar/agent/graph.py tests/sidecar/test_agent_graph.py
git commit -m "feat(sidecar/agent): LangGraph wrapper with linear recall→plan→model→consolidate"
```

### Task 5.4: Wire the graph into `/v1/chat`

**Files:**
- Modify: `src/simai_sidecar/server.py` — replace inline call with `run_graph(...)`
- Test: existing `tests/sidecar/test_chat_endpoint.py` continues to pass; add a single new assertion

- [ ] **Step 1: Modify `server.py` chat endpoint**

Replace the `chat` body with:
```python
    @app.post("/v1/chat")
    async def chat(
        body: ChatRequest,
        x_simai_token: str | None = Header(default=None, alias="X-SimAI-Token"),
    ) -> JSONResponse:
        _require_token(x_simai_token)
        from .agent.graph import run_graph
        from .agent.state import AgentState, Scope as AgentScope

        chain = app.state.llm_chain
        memory = app.state.memory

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
        result = await run_graph(state, chain=chain, memory=memory)

        text = result.final_reply or ""
        provider = result.provider_used or "unknown"
        return JSONResponse(
            content=ChatResponse(
                request_id=body.request_id, reply=text, provider=provider
            ).model_dump(),
            headers={"X-SimAI-Provider": provider},
        )
```

- [ ] **Step 2: Run all sidecar tests**

```bash
uv run pytest tests/sidecar -v
```
Expected: all green. The recall-into-system-prompt test from Phase 4 still passes because the graph runs `recall` then `model`, and `model_node` builds the system prompt with the recalled memories.

- [ ] **Step 3: Commit**

```bash
git add src/simai_sidecar/server.py
git commit -m "refactor(sidecar): /v1/chat dispatches through LangGraph"
```

### Phase 5 Checkpoint

```bash
uv run pytest -v
```

Expected: all green; same observable behavior as Phase 4 but driven by the graph.

**Reviewable artifact:** the agent now has a real state machine. Phase 6 plugs the tool round-trip into `plan`/`tools`.

---


---

> **Next:** [Phase 6 — Tool Surface & Autonomy Gating](2026-04-25-simai-sidecar-v1-phase-6-tools.md) — or back to [the plan index](2026-04-25-simai-sidecar-v1.md).
