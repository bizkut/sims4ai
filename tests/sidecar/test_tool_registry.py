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
    names = {t.name for t in bound_tools("full", [])}
    assert "delete_sim" not in names
    assert "set_money" not in names


def test_is_tool_allowed():
    assert is_tool_allowed("get_needs", "observe", []) is True
    assert is_tool_allowed("queue_interaction", "suggest", []) is False
    assert is_tool_allowed("cancel_current", "full", ["cancel_current"]) is False
    assert is_tool_allowed("delete_sim", "full", []) is False
