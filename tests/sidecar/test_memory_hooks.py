import pytest

from simai_sidecar.memory.base import Memory, Turn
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
    block = format_memories_for_prompt([Memory(text="alpha", score=0.9), Memory(text="beta", score=0.5)])
    assert "=== YOUR MEMORIES ===" in block
    assert "alpha" in block
    assert "beta" in block


@pytest.mark.asyncio
async def test_recall_with_share_household_merges_private_and_household():
    p = NoneMemoryProvider()
    # Sim 1's private memory
    await p.add(("alice", "save1", "1"), [Turn(role="user", content="bella likes coffee")])
    # Household memory (shared by all sims in alice/save1)
    from simai_sidecar.memory.hooks import HOUSEHOLD_SIM_ID
    await p.add(("alice", "save1", HOUSEHOLD_SIM_ID), [Turn(role="user", content="player is named alice")])

    mems = await recall(
        p, ("alice", "save1", "1"), query="alice", k=5, share_household=True
    )
    texts = [m.text for m in mems]
    assert any("alice" in t for t in texts)


@pytest.mark.asyncio
async def test_consolidate_with_share_household_writes_both_scopes():
    p = NoneMemoryProvider()
    await consolidate(
        p, ("alice", "save1", "1"),
        player_msg="hi", assistant_reply="*waves*",
        share_household=True,
    )
    from simai_sidecar.memory.hooks import HOUSEHOLD_SIM_ID
    private = await p.search(("alice", "save1", "1"), "waves")
    household = await p.search(("alice", "save1", HOUSEHOLD_SIM_ID), "waves")
    assert any("waves" in m.text for m in private)
    assert any("waves" in m.text for m in household)
