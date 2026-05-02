# Decompiled with unpyc3
import services
import sims4
from sims4.tuning.tunable import TunableReference

class OccultTuning:
    NO_OCCULT_TRAIT = TunableReference(description="""
        The trait that indicates a sim has no occult type.
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',))

