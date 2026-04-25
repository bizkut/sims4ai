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
