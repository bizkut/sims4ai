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
