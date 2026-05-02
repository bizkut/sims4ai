# Decompiled with unpyc3
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from interactions import ParticipantType
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableList, TunableReference
import services
import sims4.resources

class SituationGoalTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'who': TunableEnumEntry(description="""
            The person(s) to test.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'situation_goals': TunableList(description="""
            One of the goals must be active in a situation that the Sim is in.
            """, tunable=TunableReference(description="""
                A situation goal, that if active, will cause this test to return
                True.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL), pack_safe=True))}

    def get_expected_args(self):
        return {'test_targets': self.who}

    def __call__(self, test_targets=()):
        situation_manager = services.get_zone_situation_manager()
        for target in test_targets:
            sim = target.get_sim_instance()
            situations = situation_manager.get_situations_sim_is_in(sim)
            for situation in situations:
                for goal in situation.get_active_goals():
                    if goal.tuning_blueprint in self.situation_goals:
                        return TestResult.TRUE
        return TestResult(False, 'None of the situation goals were active. {}', self.situation_goals)

