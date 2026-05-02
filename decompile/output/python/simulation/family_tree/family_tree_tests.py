# Decompiled with unpyc3
import services
from event_testing import test_base
from interactions import ParticipantTypeSingleSim
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, Tunable
from event_testing.results import TestResult

class AreSimsBloodRelatedTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'participant_a': TunableEnumEntry(description="""
                One of the sims we want whose family relationship with another we want to check.""", tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'participant_b': TunableEnumEntry(description="""
                The other sim whose family relationship with the other we want to check.""", tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.TargetSim), 'max_depth': Tunable(description="""
                Max depth of ancestry the test should check. The lower the value is, the most performant, but less accurate the test will be.
                """, tunable_type=int, default=10), 'negate': Tunable(description="""
                If true, negates the result of the test.
                """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'participant_a': self.participant_a, 'participant_b': self.participant_b}

    def __call__(self, participant_a=None, participant_b=None) -> TestResult:
        if participant_a is None or participant_a == () or participant_a[0] is None:
            return TestResult(False, 'Unable to find participant A', tooltip=self.tooltip)
        if participant_b is None or participant_b == () or participant_b[0] is None:
            return TestResult(False, 'Unable to find participant B', tooltip=self.tooltip)
        sim_info_a = participant_a[0]
        sim_info_b = participant_b[0]
        family_tree_service = services.family_tree_service()
        are_blood_related = family_tree_service.are_sims_blood_related(sim_info_a.id, sim_info_b.id, max_ancestor_depth=self.max_depth)
        if are_blood_related:
            if self.negate:
                return TestResult(False, 'Participant A and B are related, but the test is negated.', tooltip=self.tooltip)
            return TestResult.TRUE
        elif self.negate:
            return TestResult.TRUE
        else:
            return TestResult(False, 'Participant A and B are not related.', tooltip=self.tooltip)

