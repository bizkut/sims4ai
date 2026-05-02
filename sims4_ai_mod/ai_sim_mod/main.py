# Python 3.7. Cheat-console commands for SimAI.
# All LLM logic lives in the host-side sidecar; this module only:
#   - reads live Sim context
#   - POSTs to the sidecar
#   - renders replies in-game

import threading
import uuid

import sims4.commands

from . import http_client, interaction_subscriber, player_id, tool_executor
from . import sim_context as _sim_context
from .chat_ui import show_cheat_output, show_sim_message


def build_context_dict(sim_info):
    return _sim_context.build_context_dict(sim_info)


def get_active_sim_info():
    return _sim_context.get_active_sim_info()


def _derive_player_id():
    return player_id.get_player_id()


def _derive_save_id():
    try:
        import services
        zone = services.current_zone()
        return "save-%s" % str(zone.id) if zone else "save-unknown"
    except Exception:
        return "save-unknown"


def _scope(sim_info):
    return {
        "player_id": _derive_player_id(),
        "save_id": _derive_save_id(),
        "sim_id": str(getattr(sim_info, "sim_id", "0")),
    }


def _async(fn, *args, **kwargs):
    t = threading.Thread(target=fn, args=args, kwargs=kwargs)
    t.daemon = True
    t.start()


def _on_player_action(sim_info):
    """Callback fired by interaction_subscriber on user-initiated affordances.
    Fire-and-forget POST to /v1/events/player_action so the lock window engages."""
    try:
        body = {"scope": _scope(sim_info)}
        # Run the POST in a thread so we never block the in-game caller.
        _async(lambda: http_client.post_player_action(body))
    except Exception:
        pass


# Best-effort install. Failures are silent — `ai.iacted` cheat is the fallback.
try:
    interaction_subscriber.install(_on_player_action)
except Exception:
    pass


_FRIENDLY_ERRORS = {
    "SIDECAR_UNREACHABLE": "[plug] SimAI sidecar isn't running. Start `simai-sidecar run` and try again.",
    "AUTH_TOKEN_MISMATCH": "[key] SimAI token mismatch. Run `simai-sidecar init` to regenerate.",
    "PROVIDER_CHAIN_EXHAUSTED": "*my brain feels foggy, Player - try in a second*",
    "RATE_LIMITED": "*Ugh, my brain is overloaded... try again in a sec.*",
    "TIMEOUT": "*...sorry, I spaced out. Ask again?*",
    "TOOL_BLOCKED": "*I'm not allowed to do that right now.*",
    "PLAYER_PRIORITY_LOCK": "*you just told me to do something - let me finish first.*",
}


def render_friendly_error(code, message, hint):
    _ = hint
    if code in _FRIENDLY_ERRORS:
        return _FRIENDLY_ERRORS[code]
    return message


def _handle_client_error(err, _connection):
    text = render_friendly_error(getattr(err, "code", "SIMAI_CLIENT_ERROR"), str(err), getattr(err, "hint", None))
    show_cheat_output("[SimAI] %s" % text, _connection)
    if getattr(err, "hint", None):
        show_cheat_output("[SimAI] hint: %s" % err.hint, _connection)


@sims4.commands.Command("ai.chat", command_type=sims4.commands.CommandType.Live)
def cmd_chat(*args, _connection=None):
    message = " ".join(args).strip()
    if not message:
        show_cheat_output("[SimAI] Usage: ai.chat <your message>", _connection)
        return

    sim_info = get_active_sim_info()
    if sim_info is None:
        show_cheat_output("[SimAI] No active Sim found.", _connection)
        return

    sim_name = "%s %s" % (sim_info.first_name, sim_info.last_name)
    show_cheat_output("[SimAI] You -> %s: %s" % (sim_name, message), _connection)
    show_cheat_output("[SimAI] %s is thinking..." % sim_name, _connection)

    body = {
        "request_id": str(uuid.uuid4()),
        "scope": _scope(sim_info),
        "player_message": message,
        "sim_context": build_context_dict(sim_info),
    }

    def _worker():
        try:
            resp = http_client.post_chat(body)
            while resp.get("tool_calls"):
                results = {}
                for tc in resp["tool_calls"]:
                    results[tc["id"]] = tool_executor.execute(tc["name"], tc.get("args", {}), sim_info=sim_info)
                resp = http_client.post_tools_result({"request_id": body["request_id"], "results": results})
        except http_client.SimAIClientError as e:
            _handle_client_error(e, _connection)
            return
        reply = resp.get("reply", "*confused Simlish noises*")
        show_cheat_output("[SimAI] %s: %s" % (sim_name, reply), _connection)
        show_sim_message(sim_info, reply)

    _async(_worker)


@sims4.commands.Command("ai.hey", command_type=sims4.commands.CommandType.Live)
def cmd_hey(_connection=None):
    sim_info = get_active_sim_info()
    if sim_info is None:
        show_cheat_output("[SimAI] No active Sim found.", _connection)
        return

    sim_name = "%s %s" % (sim_info.first_name, sim_info.last_name)
    show_cheat_output("[SimAI] Poking %s..." % sim_name, _connection)

    body = {
        "request_id": str(uuid.uuid4()),
        "scope": _scope(sim_info),
        "player_message": None,
        "sim_context": build_context_dict(sim_info),
    }

    def _worker():
        try:
            resp = http_client.post_hey(body)
            while resp.get("tool_calls"):
                results = {}
                for tc in resp["tool_calls"]:
                    results[tc["id"]] = tool_executor.execute(tc["name"], tc.get("args", {}), sim_info=sim_info)
                resp = http_client.post_tools_result({"request_id": body["request_id"], "results": results})
        except http_client.SimAIClientError as e:
            _handle_client_error(e, _connection)
            return
        reply = resp.get("reply", "*waves silently*")
        show_cheat_output("[SimAI] %s: %s" % (sim_name, reply), _connection)
        show_sim_message(sim_info, reply)

    _async(_worker)


@sims4.commands.Command("ai.status", command_type=sims4.commands.CommandType.Live)
def cmd_status(_connection=None):
    sim_info = get_active_sim_info()
    show_cheat_output("=" * 50, _connection)
    show_cheat_output("[SimAI] Sidecar status", _connection)
    show_cheat_output("=" * 50, _connection)
    try:
        st = http_client.get_status()
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)
        return
    for entry in st.get("chain", []):
        flag = "ok" if entry.get("healthy") else ("FAIL: %s" % entry.get("last_error"))
        show_cheat_output("  %s: %s" % (entry.get("name"), flag), _connection)
    show_cheat_output("  autonomy: %s" % st.get("autonomy"), _connection)
    show_cheat_output("  memory:   %s" % st.get("memory_provider"), _connection)
    if sim_info is not None:
        ctx = build_context_dict(sim_info)
        show_cheat_output("-" * 50, _connection)
        show_cheat_output("[SimAI] Active Sim: %s" % ctx.get("sim_name"), _connection)
        show_cheat_output("        mood: %s" % ctx.get("mood", {}).get("name"), _connection)
        show_cheat_output("        needs: %s" % ctx.get("needs"), _connection)
    show_cheat_output("=" * 50, _connection)


@sims4.commands.Command("ai.reset", command_type=sims4.commands.CommandType.Live)
def cmd_reset(scope="session", _connection=None):
    if scope not in ("session", "sim", "save", "all"):
        show_cheat_output("[SimAI] usage: ai.reset [session|sim|save|all]", _connection)
        return
    sim_info = get_active_sim_info()
    sim_id = str(getattr(sim_info, "sim_id", "0")) if sim_info else "0"
    body = {"sim_id": sim_id, "save_id": _derive_save_id(), "scope": scope}
    try:
        http_client.post_reset(body)
        show_cheat_output("[SimAI] memory cleared (scope=%s)." % scope, _connection)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)


@sims4.commands.Command("ai.forget", command_type=sims4.commands.CommandType.Live)
def cmd_forget(scope="sim", _connection=None):
    if scope not in ("session", "sim", "save", "all"):
        show_cheat_output("[SimAI] usage: ai.forget [session|sim|save|all]", _connection)
        return
    sim_info = get_active_sim_info()
    sim_id = str(getattr(sim_info, "sim_id", "0")) if sim_info else "0"
    body = {"sim_id": sim_id, "save_id": _derive_save_id(), "scope": scope}
    try:
        http_client.post_reset(body)
        show_cheat_output("[SimAI] memory cleared (scope=%s)." % scope, _connection)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)


@sims4.commands.Command("ai.autonomy", command_type=sims4.commands.CommandType.Live)
def cmd_autonomy(level=None, _connection=None):
    if level is None or level not in ("off", "observe", "suggest", "semi", "full"):
        show_cheat_output("[SimAI] usage: ai.autonomy <off|observe|suggest|semi|full>", _connection)
        return
    try:
        resp = http_client.post_autonomy({"level": level})
        show_cheat_output("[SimAI] autonomy: %s" % resp.get("level", level), _connection)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)


@sims4.commands.Command("ai.help", command_type=sims4.commands.CommandType.Live)
def cmd_help(_connection=None):
    lines = [
        "=" * 40,
        "  SimAI cheat commands",
        "=" * 40,
        "  ai.chat <msg>          - Chat with active Sim",
        "  ai.hey                 - Sim greets you",
        "  ai.status              - Provider chain + Sim live data",
        "  ai.reset [scope]       - Clear memory (session|sim|save|all)",
        "  ai.forget [scope]      - Clear long-term memory (sim|save|all)",
        "  ai.autonomy <level>    - off|observe|suggest|semi|full",
        "  ai.iacted              - Hint that you just acted (priority lock)",
        "  ai.help                - Show this help",
        "=" * 40,
    ]
    for line in lines:
        show_cheat_output(line, _connection)


@sims4.commands.Command("ai.iacted", command_type=sims4.commands.CommandType.Live)
def cmd_iacted(_connection=None):
    """Hint the agent that the player just acted (will be auto-fired in v1.5).

    Known limitation (v1): Sims 4 doesn't expose a clean cross-mod interaction
    event. Players can call `ai.iacted` manually after issuing an interaction
    they don't want overridden. v1.5 will replace this with an interaction-system
    subscriber.
    """
    sim_info = get_active_sim_info()
    if sim_info is None:
        return
    body = {"scope": _scope(sim_info)}
    try:
        http_client.post_player_action(body)
    except http_client.SimAIClientError as e:
        _handle_client_error(e, _connection)
