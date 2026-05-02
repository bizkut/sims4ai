# Decompiled with unpyc3
import services
import sims4.resources
from lunar_cycle.lunar_cycle_enums import LunarPhaseType
from sims4.tuning.tunable import TunableEnumEntry, TunableRange, TunableMapping, TunableReference

class LunarCycleTuning:
    INITIAL_LUNAR_PHASE = TunableEnumEntry(description="""
        The lunar phase that the player begins in upon first activating the feature from new game or 
        game content installation.
        """, tunable_type=LunarPhaseType, default=LunarPhaseType.NEW_MOON)
    PHASE_CHANGE_TIME_OF_DAY = TunableRange(description="""
        Hour of the day during which the phase change occurs, at this time all lunar effects for the next 24 hours
        will be scheduled; any other changes such as objects needing to switch states during a phase change will also 
        occur at this time.
        """, tunable_type=int, default=7, minimum=0, maximum=23)
    LUNAR_PHASE_MAP = TunableMapping(description="""
        A mapping of enum to the content instance of a lunar phase.
        """, key_type=TunableEnumEntry(description="""
            The lunar phase.
            """, default=LunarPhaseType.NEW_MOON, tunable_type=LunarPhaseType), value_type=TunableReference(description="""
            Content of this lunar phase as specified by the given lunar phase instance tuning.
            """, manager=services.get_instance_manager(sims4.resources.Types.LUNAR_CYCLE), class_restrictions=('LunarPhase',)))

