# Python 3.7 stdlib only.
# Best-effort hook into the Sims 4 interaction system to auto-fire
# `post_player_action` whenever a user-initiated affordance is queued.
#
# Strategy:
#   - Monkey-patch Sim.push_super_affordance with a wrapper that calls our
#     callback when context.source == InteractionSource.USER (or PIE_MENU).
#   - If we can't import the relevant Sims 4 modules, fail silently — the
#     manual `ai.iacted` cheat (Phase 7) is the fallback path.
#
# Limitation: this only catches affordances pushed via push_super_affordance.
# Some interaction sources (autonomy, scripted events) bypass this path; that's
# fine because we ONLY want to fire on player-initiated actions anyway.

import threading

_INSTALLED = False
_LOCK = threading.Lock()


def install(on_player_action):
    """Install the hook. `on_player_action` is called with (sim_info,) when
    we believe the player just acted. Idempotent — subsequent calls are no-ops.
    Returns True if the hook installed successfully, False otherwise."""
    global _INSTALLED
    with _LOCK:
        if _INSTALLED:
            return True

        try:
            from sims.sim import Sim
        except Exception:
            return False

        try:
            from interactions.context import InteractionSource
            user_sources = {
                getattr(InteractionSource, "USER", None),
                getattr(InteractionSource, "PIE_MENU", None),
                getattr(InteractionSource, "GET_TO_WORK", None),
            }
            user_sources.discard(None)
        except Exception:
            user_sources = set()

        original = getattr(Sim, "push_super_affordance", None)
        if original is None:
            return False

        def _wrapped(self_sim, affordance, target, context, **kwargs):
            try:
                source = getattr(context, "source", None) if context is not None else None
                is_user = (source in user_sources) if user_sources else True
                if is_user and self_sim.sim_info is not None:
                    on_player_action(self_sim.sim_info)
            except Exception:
                pass
            return original(self_sim, affordance, target, context, **kwargs)

        try:
            Sim.push_super_affordance = _wrapped
            _INSTALLED = True
            return True
        except Exception:
            return False


def is_installed():
    return _INSTALLED


def reset_for_test():
    """Test-only helper — wipes _INSTALLED so install() can run again."""
    global _INSTALLED
    with _LOCK:
        _INSTALLED = False
