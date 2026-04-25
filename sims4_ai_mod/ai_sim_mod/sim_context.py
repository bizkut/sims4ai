"""
sim_context.py — Pulls live data from the Sims 4 game engine.

Gathers the active Sim's name, traits, mood, needs, skills, career,
relationships, current location, queued interactions, and game state
to feed as context to the LLM.
"""

import services
import sims4.resources
from sims.sim_info import SimInfo
from statistics.commodity import Commodity


# Friendly names for the motive (need) stats
NEED_NAMES = {
    'motive_hunger':  'Hunger',
    'motive_energy':  'Energy',
    'motive_fun':     'Fun',
    'motive_social':  'Social',
    'motive_hygiene': 'Hygiene',
    'motive_bladder': 'Bladder',
}


def get_active_sim_info():
    """Return the SimInfo object for the currently active (selected) Sim."""
    client = services.client_manager().get_first_client()
    if client is None:
        return None
    return client.active_sim.sim_info


def _get_needs(sim_info):
    """Return a dict of need_name -> percentage (0-100)."""
    needs = {}
    tracker = sim_info.commodity_tracker
    if tracker is None:
        return needs
    for commodity in tracker:
        stat_name = commodity.stat_type.__name__.lower() if hasattr(commodity.stat_type, '__name__') else ''
        for key, friendly in NEED_NAMES.items():
            if key in stat_name:
                # Commodities range roughly -100 to 100; normalize to 0-100
                val = commodity.get_value()
                max_val = commodity.max_value if hasattr(commodity, 'max_value') else 100
                min_val = commodity.min_value if hasattr(commodity, 'min_value') else -100
                pct = ((val - min_val) / (max_val - min_val)) * 100
                needs[friendly] = round(max(0, min(100, pct)))
    return needs


def _get_traits(sim_info):
    """Return a list of trait display names."""
    traits = []
    try:
        for trait in sim_info.trait_tracker.equipped_traits:
            name = trait.__class__.__name__
            # Clean up the class name to be human-readable
            name = name.replace('trait_', '').replace('Trait_', '').replace('_', ' ').title()
            traits.append(name)
    except Exception:
        pass
    return traits


def _get_mood(sim_info):
    """Return the Sim's current mood as a string."""
    try:
        mood = sim_info.get_mood()
        if mood is not None:
            name = mood.__class__.__name__
            return name.replace('mood_', '').replace('Mood_', '').replace('_', ' ').title()
    except Exception:
        pass
    return "Neutral"


def _get_mood_intensity(sim_info):
    """Return the mood intensity (0-3 typically)."""
    try:
        return sim_info.get_mood_intensity()
    except Exception:
        return 0


def _get_skills(sim_info):
    """Return a dict of skill_name -> level."""
    skills = {}
    try:
        tracker = sim_info.skill_tracker if hasattr(sim_info, 'skill_tracker') else None
        if tracker:
            for skill in tracker:
                name = skill.stat_type.__name__ if hasattr(skill.stat_type, '__name__') else str(skill.stat_type)
                name = name.replace('skill_', '').replace('Skill_', '').replace('_', ' ').title()
                level = int(skill.get_user_value())
                if level > 0:
                    skills[name] = level
    except Exception:
        pass
    return skills


def _get_career(sim_info):
    """Return career name and level, or None."""
    try:
        career_tracker = sim_info.career_tracker
        if career_tracker:
            for career in career_tracker.careers.values():
                name = career.__class__.__name__.replace('_', ' ').title()
                level = career.level if hasattr(career, 'level') else 0
                return {'name': name, 'level': level}
    except Exception:
        pass
    return None


def _get_relationships(sim_info):
    """Return a list of relationship summaries."""
    relationships = []
    try:
        rel_tracker = sim_info.relationship_tracker
        if rel_tracker:
            for rel in rel_tracker:
                target_id = rel.target_sim_id if hasattr(rel, 'target_sim_id') else None
                if target_id:
                    target_info = services.sim_info_manager().get(target_id)
                    if target_info:
                        target_name = f"{target_info.first_name} {target_info.last_name}"
                        # Get friendship/romance values
                        friendship = 0
                        romance = 0
                        try:
                            friendship = round(rel_tracker.get_relationship_score(target_id, 0))  # 0 = friendship
                            romance = round(rel_tracker.get_relationship_score(target_id, 1))     # 1 = romance
                        except Exception:
                            pass
                        relationships.append({
                            'name': target_name,
                            'friendship': friendship,
                            'romance': romance,
                        })
    except Exception:
        pass
    return relationships[:5]  # Limit to top 5


def _get_current_interaction(sim_info):
    """Return what the Sim is currently doing."""
    try:
        sim = sim_info.get_sim_instance()
        if sim and sim.queue:
            running = sim.queue.running
            if running:
                return running.__class__.__name__.replace('_', ' ').title()
    except Exception:
        pass
    return "Idle"


def _get_queued_interactions(sim_info):
    """Return a list of queued player-directed actions."""
    actions = []
    try:
        sim = sim_info.get_sim_instance()
        if sim and sim.queue:
            for interaction in sim.queue:
                name = interaction.__class__.__name__.replace('_', ' ').title()
                actions.append(name)
    except Exception:
        pass
    return actions[:5]


def _get_location(sim_info):
    """Return the Sim's current lot/location."""
    try:
        sim = sim_info.get_sim_instance()
        if sim:
            zone = services.current_zone()
            lot = zone.lot if zone else None
            if lot:
                return f"Lot at zone {zone.id}"
        # Check if at home or away
        household = sim_info.household
        if household and household.home_zone_id == services.current_zone_id():
            return "Home lot"
        else:
            return "Away from home"
    except Exception:
        return "Unknown location"


def _get_game_state():
    """Return meta info about the game state the player is in."""
    state = {}
    try:
        # Game clock / speed
        clock = services.game_clock_service()
        if clock:
            state['game_speed'] = clock.clock_speed.value if hasattr(clock, 'clock_speed') else 1
            now = clock.now()
            if now:
                state['sim_time'] = f"{now.hour():02d}:{now.minute():02d}"
                state['day'] = str(now.day())
        
        # Check if in build/buy mode
        try:
            import build_buy
            state['build_mode'] = build_buy.is_build_buy_mode()
        except Exception:
            state['build_mode'] = False

        # Household funds
        client = services.client_manager().get_first_client()
        if client and client.household:
            state['household_funds'] = client.household.funds.money
    except Exception:
        pass
    return state


def build_context_string(sim_info):
    """
    Build a complete context string about the Sim for the LLM prompt.
    This is injected into the system prompt so the AI knows everything.
    """
    name = f"{sim_info.first_name} {sim_info.last_name}"
    age = str(sim_info.age) if hasattr(sim_info, 'age') else "Unknown"
    
    mood = _get_mood(sim_info)
    mood_intensity = _get_mood_intensity(sim_info)
    needs = _get_needs(sim_info)
    traits = _get_traits(sim_info)
    skills = _get_skills(sim_info)
    career = _get_career(sim_info)
    relationships = _get_relationships(sim_info)
    current_action = _get_current_interaction(sim_info)
    queued_actions = _get_queued_interactions(sim_info)
    location = _get_location(sim_info)
    game_state = _get_game_state()

    lines = [
        f"\n=== YOUR IDENTITY ===",
        f"Name: {name}",
        f"Age: {age}",
        f"Traits: {', '.join(traits) if traits else 'Unknown'}",
    ]

    if career:
        lines.append(f"Career: {career['name']} (Level {career['level']})")

    lines.append(f"\n=== YOUR CURRENT STATE ===")
    lines.append(f"Mood: {mood} (intensity {mood_intensity}/3)")
    lines.append(f"Currently doing: {current_action}")
    lines.append(f"Location: {location}")

    if needs:
        lines.append(f"\n=== YOUR NEEDS ===")
        for need, val in needs.items():
            bar = "█" * (val // 10) + "░" * (10 - val // 10)
            status = "critical!" if val < 20 else "low" if val < 40 else "okay" if val < 70 else "great"
            lines.append(f"  {need}: [{bar}] {val}% ({status})")

    if skills:
        lines.append(f"\n=== YOUR SKILLS ===")
        for skill, level in skills.items():
            lines.append(f"  {skill}: Level {level}")

    if relationships:
        lines.append(f"\n=== PEOPLE YOU KNOW ===")
        for rel in relationships:
            lines.append(f"  {rel['name']}: Friendship {rel['friendship']}, Romance {rel['romance']}")

    lines.append(f"\n=== WHAT THE PLAYER IS DOING ===")
    if queued_actions:
        lines.append(f"Player has queued these actions for you: {', '.join(queued_actions)}")
    else:
        lines.append(f"Player hasn't queued any actions — just watching you")

    if game_state:
        speed_names = {0: 'paused', 1: 'normal', 2: 'fast', 3: 'ultra fast'}
        speed = game_state.get('game_speed', 1)
        lines.append(f"Game speed: {speed_names.get(speed, speed)}")
        if game_state.get('sim_time'):
            lines.append(f"Sim world time: {game_state['sim_time']}")
        if game_state.get('build_mode'):
            lines.append(f"Player is in BUILD MODE (redecorating your house!)")
        if 'household_funds' in game_state:
            lines.append(f"Household funds: §{game_state['household_funds']}")

    return '\n'.join(lines)
