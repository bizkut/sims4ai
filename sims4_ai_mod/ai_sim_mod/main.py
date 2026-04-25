"""
main.py — SimAI Entry Point

Registers cheat console commands so you can talk to your Sim.
This file is loaded automatically when The Sims 4 starts.

Commands:
    ai.chat <message>    — Send a message to your active Sim
    ai.hey               — Quick test to see if the mod is working
    ai.reset             — Clear conversation history
    ai.status            — Show the Sim's current context data
"""

import sims4.commands
import services

from . import config
from .sim_context import get_active_sim_info, build_context_string
from .llm_client import send_message_async, clear_history
from .chat_ui import show_sim_message, show_system_message, show_cheat_output


@sims4.commands.Command('ai.chat', command_type=sims4.commands.CommandType.Live)
def cmd_chat(*args, _connection=None):
    """
    Main chat command. Usage: ai.chat Hey how are you doing?
    Everything after 'ai.chat ' is sent as the player's message.
    """
    # Join all args into the message
    message = ' '.join(args)

    if not message.strip():
        show_cheat_output("[SimAI] Usage: ai.chat <your message>", _connection)
        show_cheat_output("[SimAI] Example: ai.chat Hey, how's it going?", _connection)
        return

    if config.API_KEY == "PASTE_YOUR_API_KEY_HERE":
        show_cheat_output(
            "[SimAI] ERROR: You need to set your API key in config.py first!",
            _connection,
        )
        return

    # Get the active Sim
    sim_info = get_active_sim_info()
    if sim_info is None:
        show_cheat_output("[SimAI] No active Sim found. Select a Sim first!", _connection)
        return

    sim_name = f"{sim_info.first_name} {sim_info.last_name}"
    show_cheat_output(f"[SimAI] You → {sim_name}: {message}", _connection)
    show_cheat_output(f"[SimAI] {sim_name} is thinking...", _connection)

    # Build the full system prompt with live game context
    context_string = build_context_string(sim_info)
    system_prompt = config.BASE_PERSONALITY + context_string

    # Callback that fires when the API responds
    def on_response(response_text):
        show_cheat_output(f"[SimAI] {sim_name}: {response_text}", _connection)
        show_sim_message(sim_info, response_text)

    # Fire off the API call in a background thread
    send_message_async(system_prompt, message, on_response)


@sims4.commands.Command('ai.hey', command_type=sims4.commands.CommandType.Live)
def cmd_hey(_connection=None):
    """Quick test — the Sim greets the player unprompted."""
    if config.API_KEY == "PASTE_YOUR_API_KEY_HERE":
        show_cheat_output(
            "[SimAI] Set your API key in config.py first!",
            _connection,
        )
        return

    sim_info = get_active_sim_info()
    if sim_info is None:
        show_cheat_output("[SimAI] No active Sim found.", _connection)
        return

    sim_name = f"{sim_info.first_name} {sim_info.last_name}"
    show_cheat_output(f"[SimAI] Poking {sim_name}...", _connection)

    context_string = build_context_string(sim_info)
    system_prompt = config.BASE_PERSONALITY + context_string

    greeting_prompt = (
        "The player just opened the chat with you for the first time. "
        "Greet them! React to whatever you're currently doing in the game "
        "and acknowledge that they're watching you play out your simulated life. "
        "Be natural and in-character."
    )

    def on_response(response_text):
        show_cheat_output(f"[SimAI] {sim_name}: {response_text}", _connection)
        show_sim_message(sim_info, response_text)

    send_message_async(system_prompt, greeting_prompt, on_response)


@sims4.commands.Command('ai.status', command_type=sims4.commands.CommandType.Live)
def cmd_status(_connection=None):
    """Show the Sim's current context (what the AI sees)."""
    sim_info = get_active_sim_info()
    if sim_info is None:
        show_cheat_output("[SimAI] No active Sim found.", _connection)
        return

    context = build_context_string(sim_info)
    show_cheat_output("=" * 50, _connection)
    show_cheat_output("[SimAI] Current Sim Context:", _connection)
    show_cheat_output("=" * 50, _connection)
    for line in context.split('\n'):
        show_cheat_output(line, _connection)
    show_cheat_output("=" * 50, _connection)


@sims4.commands.Command('ai.reset', command_type=sims4.commands.CommandType.Live)
def cmd_reset(_connection=None):
    """Clear the conversation history."""
    clear_history()
    show_cheat_output("[SimAI] Conversation history cleared! Fresh start.", _connection)


@sims4.commands.Command('ai.help', command_type=sims4.commands.CommandType.Live)
def cmd_help(_connection=None):
    """Show available commands."""
    show_cheat_output("=" * 40, _connection)
    show_cheat_output("  SimAI — Talk to your Sims!", _connection)
    show_cheat_output("=" * 40, _connection)
    show_cheat_output("  ai.chat <msg>  — Chat with active Sim", _connection)
    show_cheat_output("  ai.hey         — Sim greets you", _connection)
    show_cheat_output("  ai.status      — Show Sim's live data", _connection)
    show_cheat_output("  ai.reset       — Clear chat history", _connection)
    show_cheat_output("  ai.help        — Show this help", _connection)
    show_cheat_output("=" * 40, _connection)
