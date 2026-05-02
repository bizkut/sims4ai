# Decompiled with unpyc3
from _weakrefset import WeakSet
import itertools
import random
from event_testing.resolver import SingleSimResolver
from objects import ALL_HIDDEN_REASONS
from sims.sim_info_lod import SimInfoLODLevel
from sims4 import math
from sims4.random import weighted_random_index
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, OptionalTunable, TunableInterval
from story_progression.story_progression_action import _StoryProgressionFilterAction
from tunable_multiplier import TunableMultiplier
import gsi_handlers
import services

class CareerStoryProgressionParameters(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'joining': OptionalTunable(description="""
            If enabled, Sims will be able to join this career via Story
            Progression.
            """, tunable=TunableMultiplier.TunableFactory(description="""
                The weight of a particular Sim joining this career versus all
                other eligible Sims doing the same. A weight of zero prevents
                the Sim from joining the career.
                """)), 'retiring': OptionalTunable(description="""
            If enabled, Sims will be able to retire from this career via Story
            Progression. This does not override the 'can_quit' flag on the
            career tuning.
            
            Story Progression will attempt to have Sims retire before having
            Sims quit.
            """, tunable=TunableMultiplier.TunableFactory(description="""
                The weight of a particular Sim retiring from this career versus
                all other eligible Sims doing the same. A weight of zero
                prevents the Sim from retiring from the career.
                """)), 'quitting': OptionalTunable(description="""
            If enabled, Sims will be able to quit this career via Story
            Progression. This does not override the 'can_quit' flag on the
            career tuning.
            """, tunable=TunableMultiplier.TunableFactory(description="""
                The weight of a particular Sim quitting this career versus all
                other eligible Sims doing the same. A weight of zero prevents
                the Sim from quitting the career.
                """)), 'promoting': OptionalTunable(description="""
            If enabled, Sims will be able to promote in career via Story
            Progression.
            """, tunable=TunableMultiplier.TunableFactory(description="""
                The weight of a particular Sim promoting in career versus all
                other eligible Sims doing the same. A weight of zero prevents
                the Sim from promoting the career.
                """))}

