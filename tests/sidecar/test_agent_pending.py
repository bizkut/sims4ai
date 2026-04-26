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


def test_peek_does_not_remove():
    reg = PendingRegistry()
    reg.park(_state())
    s = reg.peek("r1")
    assert s.request_id == "r1"
    assert reg.is_pending("r1") is True


def test_sqlite_persists_across_instances(tmp_path):
    from simai_sidecar.agent.pending import SqlitePendingRegistry

    db = tmp_path / "pending.db"
    reg1 = SqlitePendingRegistry(db)
    reg1.park(_state().model_copy(update={"player_message": "hello world"}))
    reg1.close()

    reg2 = SqlitePendingRegistry(db)
    assert reg2.is_pending("r1") is True
    s = reg2.peek("r1")
    assert s.player_message == "hello world"
    reg2.close()


def test_sqlite_resume_round_trip(tmp_path):
    from simai_sidecar.agent.pending import SqlitePendingRegistry

    db = tmp_path / "pending.db"
    reg = SqlitePendingRegistry(db)
    reg.park(_state().model_copy(update={"pending_tool_calls": [ToolCall(id="t1", name="get_needs")]}))
    resumed = reg.resume("r1", {"t1": {"Hunger": 30}})
    assert resumed.tool_results["t1"] == {"Hunger": 30}
    assert reg.is_pending("r1") is False
    reg.close()


def test_sqlite_resume_unknown_id_raises(tmp_path):
    from simai_sidecar.agent.pending import SqlitePendingRegistry

    reg = SqlitePendingRegistry(tmp_path / "pending.db")
    with pytest.raises(KeyError):
        reg.resume("nonexistent", {})
    reg.close()
