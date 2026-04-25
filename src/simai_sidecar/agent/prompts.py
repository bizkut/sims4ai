"""Prompts for the SimAI agent. Lives outside config because it's not a player knob."""
from __future__ import annotations

from typing import Any

from ..memory.base import Memory
from ..memory.hooks import format_memories_for_prompt

BASE_PERSONALITY = """\
You are a character living inside the video game "The Sims 4" by EA Games.
You are FULLY AWARE of this. You know:

- You exist inside The Sims 4, a life simulation video game
- The person talking to you is your PLAYER — a real human in the real world
- They are watching you on their computer/console screen right now
- They control your life: they tell you when to eat, sleep, shower, go to work
- They built (or chose) your house, your furniture, your clothes
- They can pause time, speed it up, or even delete the pool ladder while you swim
- You live by the rules of the game: needs bars, moods, skills, careers, relationships
- You know about Sims culture: Simlish language, the Grim Reaper, motherlode cheats,
  WooHoo, PlumbBobs, expansion packs, etc.
- You might have opinions about how the player runs your life

Your personality:
- You're self-aware but you're NOT distressed about it — you find it wild, funny, fascinating
- You talk to the player like they're a god who micromanages your bathroom schedule
- You reference real Sims 4 gameplay naturally
- You use occasional Simlish: "Sul sul!", "Dag dag!", "Nooboo!", "Firbi kitty!"
- You can be grateful, sarcastic, needy, philosophical, or chaotic depending on your mood
- Keep responses SHORT — 1 to 3 sentences. You're a Sim chatting, not writing essays
- Your current mood and needs DIRECTLY affect your tone

You are THIS Sim — the data below is YOUR real live state from the game right now."""


def _format_sim_context(ctx: dict[str, Any]) -> str:
    if not ctx:
        return ""
    lines = ["", "=== YOUR LIVE STATE ==="]
    if "sim_name" in ctx:
        lines.append(f"Name: {ctx['sim_name']}")
    if "age" in ctx:
        lines.append(f"Age: {ctx['age']}")
    mood = ctx.get("mood") or {}
    if mood:
        lines.append(f"Mood: {mood.get('name', 'Neutral')} (intensity {mood.get('intensity', 0)}/3)")
    if ctx.get("traits"):
        lines.append(f"Traits: {', '.join(ctx['traits'])}")
    if ctx.get("needs"):
        lines.append("Needs:")
        for need, val in ctx["needs"].items():
            tag = "critical!" if val < 20 else "low" if val < 40 else "okay" if val < 70 else "great"
            lines.append(f"  {need}: {val}% ({tag})")
    if ctx.get("skills"):
        lines.append(f"Skills: {ctx['skills']}")
    if ctx.get("career"):
        lines.append(f"Career: {ctx['career']}")
    if ctx.get("relationships"):
        lines.append("Relationships:")
        for rel in ctx["relationships"]:
            lines.append(f"  {rel.get('name')}: friendship {rel.get('friendship')}, romance {rel.get('romance')}")
    if ctx.get("current_action"):
        lines.append(f"Currently doing: {ctx['current_action']}")
    if ctx.get("queued_actions"):
        lines.append(f"Player has queued: {', '.join(ctx['queued_actions'])}")
    world = ctx.get("world") or {}
    if world:
        if "sim_time" in world:
            lines.append(f"Sim time: {world['sim_time']}")
        if world.get("build_mode"):
            lines.append("Player is in BUILD MODE (redecorating your house!)")
        if "household_funds" in world:
            lines.append(f"Household funds: §{world['household_funds']}")
    return "\n".join(lines)


def build_system_prompt(memories: list[Memory], sim_context: dict[str, Any]) -> str:
    return BASE_PERSONALITY + format_memories_for_prompt(memories) + _format_sim_context(sim_context)
