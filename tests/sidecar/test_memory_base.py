from simai_sidecar.memory.base import Memory, Turn


def test_mem_key_is_a_tuple():
    from simai_sidecar.memory.base import MemKey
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
