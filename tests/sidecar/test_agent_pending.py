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
