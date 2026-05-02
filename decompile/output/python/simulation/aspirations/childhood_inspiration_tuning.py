# Decompiled with unpyc3
import sims4
from sims4.tuning.tunable import TunableEnumSet

class ChildhoodInspirationTuning:
    REFRESH_TIME = sims4.tuning.tunable.Tunable(description="""
        Duration in sim hours to refresh the suggested challenge.
        """, tunable_type=int, default=90)
    MAX_NUM_OF_VISIBLE_SUGGESTED_INSPIRATION = sims4.tuning.tunable.Tunable(description="""
        Number of suggested inspirations displayed in the childhood inspiration panel.
        """, tunable_type=int, default=5)
    COOLDOWN_TIME = sims4.tuning.tunable.Tunable(description="""
        cool down time in sim hour for the active challenge that is removed by player, or removed from suggested list
        that can be suggested again.
        """, tunable_type=int, default=90)
    MAX_NUM_OF_ACTIVE_CHILDHOOD_INSPIRATION = sims4.tuning.tunable.Tunable(description="""
        Max number of active childhood inspirations displayed in the childhood inspiration panel.
        """, tunable_type=int, default=5)

