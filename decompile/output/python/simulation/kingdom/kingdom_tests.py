# Decompiled with unpyc3
import event_testing
import services
import enum
import sims4
from caches import cached_test
from event_testing import test_base
from event_testing.results import TestResult
from interactions import ParticipantType
from kingdom.kingdom_enums import DecreeType, TaxLevel
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableVariant, Tunable, TunableThreshold, TunableOperator, OptionalTunable, TunableReference
from typing import Optional

class KingdomCanPromoteTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'career_level_reference': OptionalTunable(description="""
            If set, the career level that the sim is trying to promote to.
            If not set, it will check if the sim can promote to the next level.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER_LEVEL), needs_tuning=True))}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects, tooltip=None):
        sim = next(iter(subjects), None)
        if sim is None:
            return TestResult(False, 'No sim found.')
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return TestResult(False, 'No kingdom service found.')
        if not kingdom_service.sim_can_promote(sim, self.career_level_reference):
            return TestResult(False, 'Sim cannot promote in the kingdom.', tooltip=self.tooltip)
        return TestResult.TRUE

class KingdomPriorityTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'threshold': TunableThreshold()}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects, tooltip=None):
        sim = next(iter(subjects), None)
        if sim is None:
            return TestResult(False, 'No sim found.')
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return TestResult(False, 'No kingdom service found.')
        sim_priority = kingdom_service.get_sim_priority(sim)
        if not sim_priority:
            return TestResult(False, 'Sim {} is not in a kingdom.', sim)
        if not self.threshold.compare(sim_priority):
            return TestResult(False, 'Sim {} priority does not meet the threshold {}.', sim, self.threshold, tooltip=tooltip)
        return TestResult.TRUE

class KingdomIsSimInheritingChild(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):

    def get_expected_args(self):
        return {}

    def __call__(self, subjects, tooltip=None):
        sim = next(iter(subjects), None)
        if sim is None:
            return TestResult(False, 'No sim found.')
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return TestResult(False, 'No kingdom service found.')
        is_inheriting_sim = kingdom_service.is_inheriting_sim(sim)
        if not is_inheriting_sim:
            return TestResult(False, 'Sim {} is not an inheriting sim.', sim)
        return TestResult.TRUE

class KingdomHasInheritingSim(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):

    def get_expected_args(self):
        return {}

    def __call__(self, subjects, tooltip=None):
        sim = next(iter(subjects), None)
        if sim is None:
            return TestResult(False, 'No sim found.')
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return TestResult(False, 'No kingdom service found.')
        has_inheriting_sim = kingdom_service.has_inheriting_sim(sim)
        if not has_inheriting_sim:
            return TestResult(False, 'Sim {} doesnt have an inheriting sim .', sim, tooltip=self.tooltip)
        return TestResult.TRUE

class KingdomIsDecreeEnactedWorld(enum.Int):
    CURRENT_NEIGHBORHOOD = 0
    ACTOR_NEIGHBORHOOD = 1

class KingdomIsDecreeEnacted(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'decree_type': TunableEnumEntry(description='The type of decree to check for.', tunable_type=DecreeType, default=DecreeType.NONE, invalid_enums=(DecreeType.NONE,)), 'world': TunableEnumEntry(description="""
            The world to check for the decree. If this is set to CURRENT_WORLD
            then it will check the current world, if it is set to ACTOR_WORLD
            then it will check the actor's world.
            """, tunable_type=KingdomIsDecreeEnactedWorld, default=KingdomIsDecreeEnactedWorld.CURRENT_NEIGHBORHOOD)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects, tooltip=None):
        neighborhood_id = None
        if self.world == KingdomIsDecreeEnactedWorld.CURRENT_NEIGHBORHOOD:
            neighborhood_id = services.current_zone().neighborhood_id
        elif self.world == KingdomIsDecreeEnactedWorld.ACTOR_NEIGHBORHOOD:
            sim = next(iter(subjects), None)
            if sim is None:
                return TestResult(False, 'No sim found.')
            neighborhood_id = sim.get_neighborhood_id_of_home_zone()
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return TestResult(False, 'No kingdom service found.')
        is_enacted = kingdom_service.is_decree_enacted(neighborhood_id, self.decree_type)
        if not is_enacted:
            return TestResult(False, 'Decree {} is not enacted', self.decree_type)
        return TestResult.TRUE

class KingdomTaxLevelTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'comparison': TunableOperator(default=sims4.math.Operator.EQUAL), 'value': TunableEnumEntry(description="""
            The tax level to compare against""", tunable_type=TaxLevel, default=TaxLevel.NONE, invalid_enums=(TaxLevel.NONE,)), 'world': TunableEnumEntry(description="""
            The world to check for the tax level. If this is set to CURRENT_NEIGHBORHOOD
            then it will check the current neighborhood, if it is set to ACTOR_NEIGHBORHOOD
            then it will check the actor's neighborhood.
            """, tunable_type=KingdomIsDecreeEnactedWorld, default=KingdomIsDecreeEnactedWorld.CURRENT_NEIGHBORHOOD)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects, tooltip=None):
        neighborhood_id = None
        if self.world == KingdomIsDecreeEnactedWorld.CURRENT_NEIGHBORHOOD:
            neighborhood_id = services.current_zone().neighborhood_id
        elif self.world == KingdomIsDecreeEnactedWorld.ACTOR_NEIGHBORHOOD:
            sim = next(iter(subjects), None)
            if sim is None:
                return TestResult(False, 'No sim found.')
            neighborhood_id = sim.get_neighborhood_id_of_home_zone()
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return TestResult(False, 'No kingdom service found.')
        if neighborhood_id is None:
            return TestResult(False, 'Sim {} has no neighborhood.', sim)
        tax_level = kingdom_service.get_tax_level(neighborhood_id)
        threshold = sims4.math.Threshold(self.value, self.comparison)
        if not threshold.compare(tax_level):
            return TestResult(False, 'Neighborhood {} tax level {} does not meet the threshold.', neighborhood_id, tax_level, tooltip=tooltip)
        return TestResult.TRUE

class KingdomCanClaimTitleTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'check_exclusive': Tunable(description="""
            If enabled, the test will check if the level to claim is exclusive
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects, tooltip=None):
        sim = next(iter(subjects), None)
        if sim is None:
            return TestResult(False, 'No sim found.')
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return TestResult(False, 'No kingdom service found.')
        if not kingdom_service.can_claim_title(sim, self.check_exclusive):
            return TestResult(False, 'Sim cannot claim a title in the kingdom.', tooltip=self.tooltip)
        return TestResult.TRUE

class TunableKingdomTestsVariant(TunableVariant):

    def __init__(self, **kwargs):
        tunables = {'can_promote': KingdomCanPromoteTest.TunableFactory(), 'priority': KingdomPriorityTest.TunableFactory(), 'is_inheriting_child': KingdomIsSimInheritingChild.TunableFactory(), 'is_decree_enacted': KingdomIsDecreeEnacted.TunableFactory(), 'tax_level': KingdomTaxLevelTest.TunableFactory(), 'can_claim_title': KingdomCanClaimTitleTest.TunableFactory(), 'has_inheriting_sim': KingdomHasInheritingSim.TunableFactory()}
        kwargs.update(tunables)
        super().__init__(**kwargs)

class TunableKingdomTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    FACTORY_TUNABLES = {'subjects': TunableEnumEntry(description="""
            The participant to run the career test on.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'test_type': TunableKingdomTestsVariant(), 'negate': Tunable(description="""If this is true then it will negate 
            the result of the test type. For instance if this is true and the test
            would return true for whether or not a sim has a particular career
            False will be returned instead.
            """, tunable_type=bool, default=False)}
    __slots__ = ('test_type', 'subjects', 'negate')

    def get_expected_args(self):
        expected_args = {'subjects': self.subjects}
        if self.test_type:
            test_args = self.test_type.get_expected_args()
            expected_args.update(test_args)
        return expected_args

    @cached_test
    def __call__(self, *args, **kwargs):
        result = self.test_type(*args, tooltip=self.tooltip, **kwargs)
        if self.negate:
            if not result:
                return TestResult.TRUE
            else:
                return TestResult(False, 'Kingdom test passed but the result was negated.', tooltip=self.tooltip)
        return result

