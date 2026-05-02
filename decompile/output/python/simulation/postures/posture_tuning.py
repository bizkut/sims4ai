# Decompiled with unpyc3
from sims4.tuning.tunable import TunableReference, TunableRange, TunableList
import services
import sims4.resources

class PostureTuning:
    SIM_CARRIED_POSTURE = TunableReference(description="""
        The default posture representing a Sim being carried by another Sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.POSTURE))
    CONSTRAINT_HEIGHT_TOLERANCE = TunableRange(description="""
        Maximum height tolerance the posture graph will allow for single point 
        constraints from the position of the target object vs the position of 
        the constraint goal.
        If the height is ever higher than this, a route fail will be generated.
        This value if modified should be verified with the Animation team since
        high values will generate pops on the animation.
        Height values will be in meters.
        """, tunable_type=float, default=0.1, minimum=0)
    MULTI_SIM_ENTRY_AND_EXIT_POSTURES = TunableList(description="""
        A list of multi-Sim postures that will always be entered from a multi-Sim
        posture and will always exit to the same multi-Sim posture, i.e. the
        multi-Sim romantic blanket woohoo, which is entered from the multi-Sim sit
        intimate posture and exits to the same multi-Sim sit intimate posture.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.POSTURE), pack_safe=True))

