# Decompiled with unpyc3
from __future__ import annotations
import services
import sims4.resources
from scheduler import WeeklySchedule
from sims4.tuning.tunable import TunableRange, TunablePackSafeReference, Tunable
from typing import TYPE_CHECKING
from vfx import PlayEffect
if TYPE_CHECKING:
    from typing import *

class WispTuning:
    IDLE_VFX_DURATION = TunableRange(description="""
        The target duration for the Idle VFX.
        """, tunable_type=float, default=10, minimum=0)
    IDLE_VFX_STATE = TunablePackSafeReference(description="""
        Idle VFX State.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    IDLE_VFX_STATE_VALUE_OFF = TunablePackSafeReference(description="""
        Idle VFX State Value for when the Wisp is not active on a Plant.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    IDLE_VFX_STATE_VALUE_ON = TunablePackSafeReference(description="""
        Idle VFX State Value for when the Wisp is active on a Plant.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    TRAVEL_VFX = PlayEffect.TunableFactory(description="""
        The VFX to play wisp is travel from one plant to another
        """)
    TRAVEL_VFX_DURATION = TunableRange(description="""
        The target duration for the Travel VFX.
        """, tunable_type=float, default=5, minimum=0)
    PLANT_SEARCH_RADIUS = Tunable(description="""
        The radius for searching for surrounding plants to travel to.
        """, tunable_type=float, default=10.0)
    WISP_SCHEDULE = WeeklySchedule.TunableFactory(description="""
        The schedule for when to start the wisp.
        """)
    MINIMUM_NUMBER_OF_ENCHANTED_PLANTS_ON_LOT = TunableRange(description="""
        The minimum number of enchanted plants on the lot to start the wisp.
        """, tunable_type=int, default=5, minimum=0)
    MINIMUM_NUMBER_OF_SURROUNDING_ENCHANTED_PLANTS = TunableRange(description="""
        The minimum number of surrounding enchanted plants to start the wisp on a selected plant.
        """, tunable_type=int, default=5, minimum=0)

