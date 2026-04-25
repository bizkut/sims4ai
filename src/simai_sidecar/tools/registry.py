"""Map (autonomy, blocked_tools) → list of bound tools the agent can see."""
from __future__ import annotations

from ..config import AutonomyLevel
from .schemas import ALL_TOOLS, NEVER_TOOLS, Tool

_READ_TOOLS = ["get_needs", "get_relationships", "get_inventory", "get_lot_objects", "get_world_time"]
_SUGGEST_TOOLS = ["propose_action"]
_SEMI_TOOLS = ["queue_interaction", "move_to", "say_to"]
_FULL_TOOLS = ["cancel_current"]


def _level_tools(level: AutonomyLevel) -> list[str]:
    if level == "off":
        return []
    if level == "observe":
        return list(_READ_TOOLS)
    if level == "suggest":
        return list(_READ_TOOLS) + list(_SUGGEST_TOOLS)
    if level == "semi":
        return list(_READ_TOOLS) + list(_SUGGEST_TOOLS) + list(_SEMI_TOOLS)
    if level == "full":
        return list(_READ_TOOLS) + list(_SUGGEST_TOOLS) + list(_SEMI_TOOLS) + list(_FULL_TOOLS)
    return []


def bound_tools(autonomy: AutonomyLevel, blocked_tools: list[str]) -> list[Tool]:
    names = _level_tools(autonomy)
    blocked = set(blocked_tools) | NEVER_TOOLS
    return [ALL_TOOLS[n] for n in names if n not in blocked and n in ALL_TOOLS]


def is_tool_allowed(tool_name: str, autonomy: AutonomyLevel, blocked_tools: list[str]) -> bool:
    if tool_name in NEVER_TOOLS:
        return False
    return tool_name in {t.name for t in bound_tools(autonomy, blocked_tools)}
