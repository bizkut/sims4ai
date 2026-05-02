# Decompiled with unpyc3
from event_testing.resolver import RESOLVER_PARTICIPANT
from event_testing.results import TestResult
from caches import cached_test
from interactions import ParticipantType
from sims4.tuning.tunable import TunableEnumEntry, Tunable, HasTunableSingletonFactory, AutoFactoryInit
import event_testing.test_base

class LifestyleBrandTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The subject to check for an active Lifestyle Brand.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'negate': Tunable(description="""
            If checked then this test will return True when the subject does
            not have an active lifestyle brand.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'subjects': self.subject}

    @cached_test
    def __call__(self, subjects):
        for subject in subjects:
            lifestyle_brand_tracker = subject.lifestyle_brand_tracker
            if lifestyle_brand_tracker is None:
                return TestResult(False, "Subject ({}) doesn't have a lifestyle brand tracker.", subject, tooltip=self.tooltip)
            if lifestyle_brand_tracker.active == self.negate:
                return TestResult(False, "Subject ({}) doesn't have an active lifestyle brand", subject, tooltip=self.tooltip)
        return TestResult.TRUE

class FameMomentTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    FACTORY_TUNABLES = {'negate': Tunable(description="""
            If checked then this test will return True when the current
            interaction does not have a scheduled fame moment.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'resolver': RESOLVER_PARTICIPANT}

    def __call__(self, resolver):
        interaction = resolver.interaction
        if interaction is None:
            return False
        return interaction.fame_moment_active != self.negate

