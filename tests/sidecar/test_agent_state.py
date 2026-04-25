from simai_sidecar.agent.prompts import BASE_PERSONALITY, build_system_prompt
from simai_sidecar.agent.state import AgentState, AuditEntry, Scope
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
