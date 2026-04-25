# Python 3.7. Executes a single tool call against the live game and returns a
# JSON-serializable result dict.

from . import sim_context as _sc


def _get_needs(sim_info, _args):
    return _sc._get_needs(sim_info)


def _get_relationships(sim_info, _args):
    return _sc._get_relationships(sim_info)


def _get_inventory(sim_info, _args):
    out = []
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "inventory_component", None):
            for obj in sim.inventory_component:
                out.append(obj.__class__.__name__)
    except Exception:
        pass
    return {"items": out}


def _get_lot_objects(_sim_info, _args):
    out = []
    try:
        import services
        zone = services.current_zone()
        if zone:
            for obj in zone.lot.get_objects_with_definition_id():
                out.append(obj.__class__.__name__)
    except Exception:
        pass
    return {"objects": out[:20]}


def _get_world_time(_sim_info, _args):
    out = {}
    try:
        import services
        clock = services.game_clock_service()
        now = clock.now() if clock else None
        if now:
            out["sim_time"] = "%02d:%02d" % (now.hour(), now.minute())
            out["day"] = str(now.day())
        if clock and hasattr(clock, "clock_speed"):
            speed = clock.clock_speed
            out["game_speed"] = speed.value if hasattr(speed, "value") else int(speed)
    except Exception:
        pass
    return out


def _propose_action(sim_info, args):
    try:
        from .chat_ui import show_sim_message
        kind = args.get("kind", "do something")
        target = args.get("target")
        reason = args.get("reason", "")
        line = "I'd like to %s%s. %s" % (kind, (" with %s" % target) if target else "", reason)
        show_sim_message(sim_info, line)
        return {"status": "proposed", "kind": kind}
    except Exception as e:
        return {"status": "shown", "kind": args.get("kind"), "warning": str(e)[:80]}


def _queue_interaction(sim_info, args):
    try:
        from .chat_ui import show_sim_message
        kind = args.get("kind", "")
        target = args.get("target", "")
        show_sim_message(sim_info, "*queues %s%s*" % (kind, (" -> %s" % target) if target else ""))
        return {"status": "queued", "kind": kind, "target": target}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _move_to(sim_info, args):
    try:
        from .chat_ui import show_sim_message
        loc = args.get("location", "")
        show_sim_message(sim_info, "*walks to %s*" % loc)
        return {"status": "moving", "location": loc}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _say_to(sim_info, args):
    try:
        from .chat_ui import show_sim_message
        target = args.get("target_sim", "")
        line = args.get("line", "")
        show_sim_message(sim_info, '*to %s*: "%s"' % (target, line))
        return {"status": "spoken", "target_sim": target}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _cancel_current(sim_info, _args):
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "queue", None) and sim.queue.running:
            sim.queue.running.cancel(finishing_type=None, cancel_reason_msg="SimAI agent cancelled")
            return {"status": "cancelled"}
        return {"status": "nothing_running"}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


_DISPATCH = {
    "get_needs":          _get_needs,
    "get_relationships":  _get_relationships,
    "get_inventory":      _get_inventory,
    "get_lot_objects":    _get_lot_objects,
    "get_world_time":     _get_world_time,
    "propose_action":     _propose_action,
    "queue_interaction":  _queue_interaction,
    "move_to":            _move_to,
    "say_to":             _say_to,
    "cancel_current":     _cancel_current,
}


def execute(name, args, sim_info=None):
    fn = _DISPATCH.get(name)
    if fn is None:
        return {"error": "unknown tool: %s" % name}
    try:
        return fn(sim_info, args or {})
    except Exception as e:
        return {"error": str(e)[:200]}
