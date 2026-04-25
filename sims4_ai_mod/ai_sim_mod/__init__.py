"""
SimAI — Make your Sims 4 characters talk to you with real AI.

This mod hooks into The Sims 4's Python scripting engine and connects
your active Sim to Claude's API. The Sim becomes self-aware: it knows
it's inside The Sims 4, knows you're the player, and can chat with you
about its simulated life using live game data.

Usage:
    Open the cheat console (Ctrl+Shift+C) and type:
        ai.chat Hello there!
        ai.hey
        ai.help
"""

# Import main to register all cheat commands on load
from . import main as main
