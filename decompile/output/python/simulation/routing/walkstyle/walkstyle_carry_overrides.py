# Decompiled with unpyc3
from event_testing.tests import TunableTestSet
from routing.walkstyle.walkstyle_tuning import TunableWalkstyle
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableMapping, TunableList, TunableTuple
import sims4.math
logger = sims4.log.Logger('WalkstyleOverrides')

class WalkstyleCarryOverrides(HasTunableSingletonFactory, AutoFactoryInit):
    CARRY_COMPATIBLE_WALKSTYLE_OVERRIDE_MAP = TunableMapping(description="""
        Provides an override to a given walkstyle if this Sim is carrying
        another Sim. (ie. horse riding with a carried sim).
        """, key_type=TunableWalkstyle(description="""
            The walkstyle to override when carrying a Sim.
            """, pack_safe=True), value_type=TunableList(description="""
            A list of tested walkstyles which can be used
            to override the walkstyle from an incoming
            walkstyle request. The first passing walkstyle
            will be selected.

            If no tests pass, the walkstyle from the
            request will be used.
            """, tunable=TunableTuple(description="""
                A tuple containing a walkstyle and the tests
                they need to pass to be selected.
                """, walkstyle=TunableWalkstyle(description="""
                    A walkstyle that can be used as an override
                    if its tests pass.
                    """, pack_safe=True), tests=TunableTestSet(description="""
                    The tests used to determine if this walkstyle
                    should be selected as an override.
                    """))))

