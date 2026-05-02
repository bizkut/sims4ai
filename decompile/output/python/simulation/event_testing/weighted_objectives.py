# Decompiled with unpyc3
import services
from event_testing.tests import TunableTestSet
from sims4.resources import Types
from sims4.tuning.tunable import TunableList, TunableTuple, TunableReference, TunableRange

class WeightedObjectives(TunableList):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, tunable=TunableTuple(description="""
                A set of tests that are run against the Sim. If the tests pass,
                this objective and the weight are added to a list for randomization.
                """, objective=TunableReference(description="""
                    The objective that will be provided if the tests pass.
                    """, manager=services.get_instance_manager(Types.OBJECTIVE)), tests=TunableTestSet(description="""
                    The tests that must pass for this objective to be valid.
                    """), weight=TunableRange(description="""
                    The weight of this objective against the other passing objectives.
                    """, tunable_type=float, minimum=0, default=1)), **kwargs)

