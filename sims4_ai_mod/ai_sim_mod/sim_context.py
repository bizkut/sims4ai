# Python 3.7 compatible.
# Pulls live data from the Sims 4 game engine and returns a JSON-serializable dict.
# The sidecar formats the LLM prompt; this module never builds prose.

try:
    import services
except ImportError:
    services = None  # tests stub this; real game always has it

try:
    import sims4.resources  # noqa: F401
except ImportError:
    pass

NEED_NAMES = {
    "motive_hunger":  "Hunger",
    "motive_energy":  "Energy",
    "motive_fun":     "Fun",
    "motive_social":  "Social",
    "motive_hygiene": "Hygiene",
    "motive_bladder": "Bladder",
}


def get_active_sim_info():
    if services is None:
        return None
    client = services.client_manager().get_first_client()
    if client is None:
        return None
    return client.active_sim.sim_info


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _get_needs(sim_info):
    out = {}
    tracker = getattr(sim_info, "commodity_tracker", None)
    if tracker is None:
        return out
    try:
        for commodity in tracker:
            stat_name = ""
            if hasattr(commodity.stat_type, "__name__"):
                stat_name = commodity.stat_type.__name__.lower()
            for key, friendly in NEED_NAMES.items():
                if key in stat_name:
                    val = commodity.get_value()
                    max_val = getattr(commodity, "max_value", 100)
                    min_val = getattr(commodity, "min_value", -100)
                    pct = ((val - min_val) / (max_val - min_val)) * 100
                    out[friendly] = round(max(0, min(100, pct)))
    except Exception:
        pass
    return out


def _get_traits(sim_info):
    out = []
    try:
        tracker = getattr(sim_info, "trait_tracker", None)
        if tracker is None:
            return out
        for trait in tracker.equipped_traits:
            name = trait.__class__.__name__
            name = name.replace("trait_", "").replace("Trait_", "").replace("_", " ").title()
            out.append(name)
    except Exception:
        pass
    return out


def _get_mood(sim_info):
    name = "Neutral"
    intensity = 0
    try:
        m = sim_info.get_mood()
        if m is not None:
            n = m.__class__.__name__
            name = n.replace("mood_", "").replace("Mood_", "").replace("_", " ").title()
        intensity = int(_safe(sim_info.get_mood_intensity, 0) or 0)
    except Exception:
        pass
    return {"name": name, "intensity": intensity}


def _get_skills(sim_info):
    out = {}
    try:
        tracker = getattr(sim_info, "skill_tracker", None)
        if tracker is None:
            return out
        for skill in tracker:
            n = skill.stat_type.__name__ if hasattr(skill.stat_type, "__name__") else str(skill.stat_type)
            n = n.replace("skill_", "").replace("Skill_", "").replace("_", " ").title()
            level = int(skill.get_user_value())
            if level > 0:
                out[n] = level
    except Exception:
        pass
    return out


def _get_career(sim_info):
    try:
        tracker = getattr(sim_info, "career_tracker", None)
        if not tracker:
            return None
        for career in tracker.careers.values():
            return {
                "name": career.__class__.__name__.replace("_", " ").title(),
                "level": getattr(career, "level", 0),
            }
    except Exception:
        pass
    return None


def _get_relationships(sim_info, limit=5):
    out = []
    try:
        tracker = getattr(sim_info, "relationship_tracker", None)
        if not tracker:
            return out
        sim_info_mgr = services.sim_info_manager() if services else None
        for rel in tracker:
            tid = getattr(rel, "target_sim_id", None)
            if not tid or sim_info_mgr is None:
                continue
            tinfo = sim_info_mgr.get(tid)
            if tinfo:
                friendship = romance = 0
                try:
                    friendship = round(tracker.get_relationship_score(tid, 0))
                    romance = round(tracker.get_relationship_score(tid, 1))
                except Exception:
                    pass
                out.append({
                    "name": "%s %s" % (tinfo.first_name, tinfo.last_name),
                    "friendship": friendship,
                    "romance": romance,
                })
    except Exception:
        pass
    return out[:limit]


def _get_current_action(sim_info):
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "queue", None) and sim.queue.running:
            return sim.queue.running.__class__.__name__.replace("_", " ").title()
    except Exception:
        pass
    return "Idle"


def _get_queued_actions(sim_info, limit=5):
    out = []
    try:
        sim = sim_info.get_sim_instance()
        if sim and getattr(sim, "queue", None):
            for it in sim.queue:
                out.append(it.__class__.__name__.replace("_", " ").title())
    except Exception:
        pass
    return out[:limit]


def _get_world_state():
    out = {}
    if services is None:
        return out
    try:
        clock = services.game_clock_service()
        if clock:
            speed = getattr(clock, "clock_speed", None)
            if speed is not None and hasattr(speed, "value"):
                out["game_speed"] = speed.value
            now = clock.now()
            if now:
                out["sim_time"] = "%02d:%02d" % (now.hour(), now.minute())
                out["day"] = str(now.day())
        try:
            import build_buy
            out["build_mode"] = build_buy.is_build_buy_mode()
        except Exception:
            out["build_mode"] = False
        client = services.client_manager().get_first_client()
        if client and getattr(client, "household", None):
            out["household_funds"] = client.household.funds.money
    except Exception:
        pass
    return out


def build_context_dict(sim_info):
    """Return a JSON-serializable dict describing the live Sim state."""
    name = "%s %s" % (sim_info.first_name, sim_info.last_name)
    age = str(sim_info.age) if hasattr(sim_info, "age") else "Unknown"
    return {
        "sim_name": name,
        "sim_id": getattr(sim_info, "sim_id", None),
        "age": age,
        "mood": _get_mood(sim_info),
        "needs": _get_needs(sim_info),
        "traits": _get_traits(sim_info),
        "skills": _get_skills(sim_info),
        "career": _get_career(sim_info),
        "relationships": _get_relationships(sim_info),
        "current_action": _get_current_action(sim_info),
        "queued_actions": _get_queued_actions(sim_info),
        "world": _get_world_state(),
    }
