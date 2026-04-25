"""Tool schemas. Each tool declares JSONSchema for its args + which side runs it."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class Tool(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]   # JSONSchema
    executes_in: Literal["game", "sidecar"]


def _no_args() -> dict[str, Any]:
    return {"type": "object", "properties": {}, "required": []}


# ─── Read tools (run in-game; result POSTed back) ────────────────────────────
GET_NEEDS = Tool(
    name="get_needs",
    description="Read the Sim's current motive/need bars (Hunger, Energy, Fun, Social, Hygiene, Bladder).",
    parameters=_no_args(),
    executes_in="game",
)

GET_RELATIONSHIPS = Tool(
    name="get_relationships",
    description="Read up to 5 of the Sim's tracked relationships with friendship/romance scores.",
    parameters=_no_args(),
    executes_in="game",
)

GET_INVENTORY = Tool(
    name="get_inventory",
    description="Read the Sim's inventory items.",
    parameters=_no_args(),
    executes_in="game",
)

GET_LOT_OBJECTS = Tool(
    name="get_lot_objects",
    description="List interactable objects on the current lot (bed, fridge, computer, etc.).",
    parameters=_no_args(),
    executes_in="game",
)

GET_WORLD_TIME = Tool(
    name="get_world_time",
    description="Read the in-game time of day, day-of-week, and game speed.",
    parameters=_no_args(),
    executes_in="game",
)

# ─── Suggest tools ───────────────────────────────────────────────────────────
PROPOSE_ACTION = Tool(
    name="propose_action",
    description="Show a thought-bubble suggestion to the player. Does not execute the action.",
    parameters={
        "type": "object",
        "properties": {
            "kind": {"type": "string", "description": "e.g. 'eat', 'sleep', 'talk_to'"},
            "target": {"type": "string", "description": "optional target Sim or object name"},
            "reason": {"type": "string", "description": "short in-character reason"},
        },
        "required": ["kind"],
    },
    executes_in="game",
)

# ─── Semi/full action tools ──────────────────────────────────────────────────
QUEUE_INTERACTION = Tool(
    name="queue_interaction",
    description="Queue an interaction on the active Sim (e.g. eat, sleep, talk_to).",
    parameters={
        "type": "object",
        "properties": {
            "kind": {"type": "string"},
            "target": {"type": "string"},
        },
        "required": ["kind"],
    },
    executes_in="game",
)

MOVE_TO = Tool(
    name="move_to",
    description="Walk the Sim to a named location on the lot (e.g. 'kitchen', 'bedroom').",
    parameters={
        "type": "object",
        "properties": {"location": {"type": "string"}},
        "required": ["location"],
    },
    executes_in="game",
)

SAY_TO = Tool(
    name="say_to",
    description="Have the Sim say a line to a target Sim.",
    parameters={
        "type": "object",
        "properties": {"target_sim": {"type": "string"}, "line": {"type": "string"}},
        "required": ["target_sim", "line"],
    },
    executes_in="game",
)

# ─── Full-only action tools ──────────────────────────────────────────────────
CANCEL_CURRENT = Tool(
    name="cancel_current",
    description="Cancel the Sim's currently-running interaction.",
    parameters=_no_args(),
    executes_in="game",
)


ALL_TOOLS: dict[str, Tool] = {
    t.name: t
    for t in [
        GET_NEEDS,
        GET_RELATIONSHIPS,
        GET_INVENTORY,
        GET_LOT_OBJECTS,
        GET_WORLD_TIME,
        PROPOSE_ACTION,
        QUEUE_INTERACTION,
        MOVE_TO,
        SAY_TO,
        CANCEL_CURRENT,
    ]
}


# Hard-coded never-tools — never bound regardless of autonomy level or config.
NEVER_TOOLS: set[str] = {
    "delete_sim",
    "kill",
    "add_to_household",
    "remove_from_household",
    "set_money",
    "motherlode",
    "set_skill_level",
    "set_career_level",
    "shell",
    "exec",
    "fs_write",
    "fs_delete",
    "http_get",
    "http_post",
}


def get_tool(name: str) -> Tool:
    return ALL_TOOLS[name]
