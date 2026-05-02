# Decompiled with unpyc3
from sims4.utils import constproperty
from traits.preference import Preference
from tunable_multiplier import TestedSum

class AttractionPreference(Preference):
    INSTANCE_TUNABLES = {'attraction_modifier': TestedSum.TunableFactory(description="""
            A tested sum that will be applied towards the actor sim's attraction
            towards the target sim.
            """)}

    @constproperty
    def is_attraction_trait():
        return True

