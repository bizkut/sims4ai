# Decompiled with unpyc3
from sims4.tuning.tunable import TunableList, TunableReference
import services
import sims4.resources

class VisitingTuning:
    ALWAYS_WELCOME_TRAITS = TunableList(description="""
        Traits that will guarantee that after the Sim is welcomed into a 
        household, it will always be automatically welcomed if he/she comes
        back.
        i.e. Vampires are always welcomed after being welcomed once.
        """, tunable=TunableReference(description="""
            Trait reference to make the Sim always be welcomed after they 
            are welcomed once.
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True))

