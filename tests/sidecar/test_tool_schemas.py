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
