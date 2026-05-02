"""SimpleMem adapter tests — uses an injected fake to avoid pinning the real
package's API in tests; an integration test (skipped when simplemem is missing)
exercises the real lib."""
from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from unittest.mock import MagicMock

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
        _ = query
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


@pytest.mark.asyncio
async def test_retention_days_drops_scope_when_all_writes_aged_out(monkeypatch):
    import time as _time
    fake = _FakeSimpleMem()
    factory_calls = {"n": 0}

    def _factory(_scope):
        factory_calls["n"] += 1
        # Always return the SAME fake instance so we can spot the rebuild
        return fake

    p = SimpleMemProvider(client_factory=_factory, retention_days=1)

    # First add at t=0
    monkeypatch.setattr(_time, "time", lambda: 0.0)
    await p.add(("p", "s", "1"), [Turn(role="user", content="old")])
    assert factory_calls["n"] == 1

    # Now jump forward 2 days, add another turn
    # Pruning runs *before* writing the new turn, sees only old timestamps,
    # and drops the in-memory client. The new write triggers a fresh factory call.
    monkeypatch.setattr(_time, "time", lambda: 2 * 86400.0)
    await p.add(("p", "s", "1"), [Turn(role="user", content="new")])
    assert factory_calls["n"] == 2   # the prune dropped the handle, factory rebuilt


def test_simplemem_provider_sets_embedding_model(monkeypatch, tmp_path):
    import simai_sidecar.memory.simplemem as simplemem_mod

    @dataclass
    class _Cfg:
        embedding_model: str = "old-embedding"

    cfg = _Cfg()
    fake_module = MagicMock()
    fake_module.get_config.return_value = cfg

    monkeypatch.setattr(simplemem_mod.importlib, "import_module", lambda _name: fake_module)

    SimpleMemProvider(
        storage_dir=tmp_path,
        embedding_model="Qwen/Qwen3-Embedding-0.6B",
    )

    updated = fake_module.set_config.call_args.args[0]
    assert updated.embedding_model == "Qwen/Qwen3-Embedding-0.6B"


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
