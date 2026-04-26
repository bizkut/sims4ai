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


# ────────────────────────────────────────────────────────────
#  Real affordance integration (best-effort; falls back to a
#  notification when the lookup misses, so the player always
#  sees what the agent wanted even if the game state changed
#  out from under us).
# ────────────────────────────────────────────────────────────

# Curated kind -> known affordance class names. The Sims 4 patch cadence
# moves these around; this table is intentionally short and conservative.
# Misses fall back to the notification path.
_AFFORDANCE_HINTS = {
    "eat":         ("interactions.base.super_interaction", "EatHereSuperInteraction"),
    "sleep":       ("interactions.base.super_interaction", "SleepSuperInteraction"),
    "shower":      ("interactions.base.super_interaction", "TakeShowerSuperInteraction"),
    "use_toilet":  ("interactions.base.super_interaction", "UseToiletSuperInteraction"),
    "watch_tv":    ("interactions.base.super_interaction", "WatchTVSuperInteraction"),
    "talk_to":     ("interactions.base.super_interaction", "ChatSuperInteraction"),
}


def _resolve_affordance(kind):
    """Return an affordance class object for a known kind, or None.

    Lookup order:
      1. services.affordance_manager().get(<key>) for kind-specific keys.
      2. Importing the curated module and grabbing the class by name.
    Both are wrapped in try/except so a Sims 4 patch that renames a class
    doesn't crash the mod — it just falls through to the notification path.
    """
    try:
        import services
        mgr = services.affordance_manager() if hasattr(services, "affordance_manager") else None
        if mgr is not None:
            for key in (kind, "siminfo_%s" % kind, "interaction_%s" % kind):
                aff = None
                try:
                    aff = mgr.get(key)
                except Exception:
                    aff = None
                if aff is not None:
                    return aff
    except Exception:
        pass

    hint = _AFFORDANCE_HINTS.get(kind)
    if hint is None:
        return None
    module_path, class_name = hint
    try:
        mod = __import__(module_path, fromlist=[class_name])
        return getattr(mod, class_name, None)
    except Exception:
        return None


def _find_target_object(sim_info, target_name):
    """Best-effort: search the active lot for an object whose class name contains target_name."""
    if not target_name:
        return None
    needle = target_name.lower()
    try:
        import services
        zone = services.current_zone()
        if zone is None or not hasattr(zone, "lot"):
            return None
        for obj in zone.lot.get_objects_with_definition_id():
            cls_name = obj.__class__.__name__.lower()
            if needle in cls_name:
                return obj
    except Exception:
        pass
    return None


def _push_affordance(sim_info, affordance_cls, target):
    """Push an affordance onto the Sim's interaction queue. Returns True on success."""
    try:
        sim = sim_info.get_sim_instance() if hasattr(sim_info, "get_sim_instance") else None
        if sim is None:
            return False
        # Sims 4's primary push path
        if hasattr(sim, "push_super_affordance"):
            sim.push_super_affordance(affordance_cls, target, None)
            return True
        # Fallback: queue.run_super
        if hasattr(sim, "queue") and hasattr(sim.queue, "run_super"):
            sim.queue.run_super(affordance_cls, target=target)
            return True
    except Exception:
        return False
    return False


def _queue_interaction(sim_info, args):
    kind = args.get("kind", "")
    target_name = args.get("target")
    affordance_cls = _resolve_affordance(kind) if kind else None
    target_obj = _find_target_object(sim_info, target_name)

    if affordance_cls is not None and _push_affordance(sim_info, affordance_cls, target_obj):
        return {
            "status": "queued",
            "kind": kind,
            "target": target_name,
            "real_affordance": affordance_cls.__name__,
        }

    # Lookup miss or push failed — render a thought-bubble so the player still
    # sees what the agent wanted to do.
    try:
        from .chat_ui import show_sim_message
        target_str = (" -> %s" % target_name) if target_name else ""
        show_sim_message(sim_info, "*queues %s%s*" % (kind, target_str))
        return {
            "status": "proposed_only",
            "kind": kind,
            "target": target_name,
            "warning": "could not resolve affordance; rendered as notification",
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _move_to(sim_info, args):
    """Best effort: try to walk the Sim toward a named object on the lot.
    If the lot doesn't expose such an object, fall back to a notification."""
    location_name = args.get("location", "")
    target_obj = _find_target_object(sim_info, location_name)
    if target_obj is not None:
        affordance_cls = _resolve_affordance("go_here") or _resolve_affordance("walk_here")
        if affordance_cls is not None and _push_affordance(sim_info, affordance_cls, target_obj):
            return {"status": "moving", "location": location_name,
                    "real_affordance": affordance_cls.__name__}

    try:
        from .chat_ui import show_sim_message
        show_sim_message(sim_info, "*walks to %s*" % location_name)
        return {"status": "proposed_only", "location": location_name,
                "warning": "no real walk-here affordance available"}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _say_to(sim_info, args):
    """Best effort: queue a chat affordance with a specific target Sim.
    Falls back to a thought-bubble showing the line the Sim wanted to say."""
    target_sim_name = args.get("target_sim", "")
    line = args.get("line", "")

    target_sim_info = None
    try:
        import services
        mgr = services.sim_info_manager() if hasattr(services, "sim_info_manager") else None
        if mgr is not None:
            for sinfo in mgr.values() if hasattr(mgr, "values") else []:
                full_name = ("%s %s" % (
                    getattr(sinfo, "first_name", ""),
                    getattr(sinfo, "last_name", ""),
                )).strip()
                if full_name.lower() == target_sim_name.lower():
                    target_sim_info = sinfo
                    break
    except Exception:
        pass

    affordance_cls = _resolve_affordance("talk_to")
    target_sim = None
    if target_sim_info is not None and hasattr(target_sim_info, "get_sim_instance"):
        try:
            target_sim = target_sim_info.get_sim_instance()
        except Exception:
            target_sim = None

    if affordance_cls is not None and target_sim is not None and _push_affordance(sim_info, affordance_cls, target_sim):
        return {"status": "spoken", "target_sim": target_sim_name, "line": line,
                "real_affordance": affordance_cls.__name__}

    try:
        from .chat_ui import show_sim_message
        show_sim_message(sim_info, '*to %s*: "%s"' % (target_sim_name, line))
        return {"status": "proposed_only", "target_sim": target_sim_name,
                "warning": "could not resolve chat affordance or target sim"}
    except Exception as e:
        return {"status": "failed", "error": str(e)[:120]}


def _cancel_current(sim_info, _args):
    try:
        sim = sim_info.get_sim_instance() if hasattr(sim_info, "get_sim_instance") else None
        if sim and getattr(sim, "queue", None) and getattr(sim.queue, "running", None):
            try:
                sim.queue.running.cancel(finishing_type=None, cancel_reason_msg="SimAI agent cancelled")
                return {"status": "cancelled"}
            except TypeError:
                # Older Sims 4 patches: cancel() signature varies. Try without kwargs.
                try:
                    sim.queue.running.cancel()
                    return {"status": "cancelled"}
                except Exception:
                    pass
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
