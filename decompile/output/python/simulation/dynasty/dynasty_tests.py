# Decompiled with unpyc3
import enum
import event_testing
import services
import sims4
from caches import cached_test
from event_testing import test_base
from event_testing.results import TestResult
from event_testing.test_events import TestEvent
from interactions import ParticipantType, ParticipantTypeSingleSim
from sims4.math import Operator
from sims4.tuning.tunable import TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, OptionalTunable, TunableEnumEntry, Tunable, TunableOperator, TunablePackSafeReference, TunableThreshold, TunableTuple, TunableReference, TunableSet, TunablePercent

class CompareDynastyValuesTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target of this test. The dynasty of the given sim.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'value_threshold': TunableThreshold(description="""
            Number required to pass.
            """)}

    def get_expected_args(self):
        return {'targets': self.target}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        target_sim = next(iter(targets), None)
        if target_sim is None:
            return TestResult(False, 'No target sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_source = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty_source is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        dynasty_target = dynasty_service.get_sim_dynasty(target_sim.id)
        if dynasty_target is None:
            return TestResult(False, '{} is not a member of a dynasty', target_sim, tooltip=self.tooltip)
        source_dynasty_values = dynasty_source.get_values()
        target_dynasty_values = dynasty_target.get_values()
        values_count = 0
        for (dynasty_value_id, dynasty_value) in source_dynasty_values.items():
            values_count += len(set(dynasty_value.values_matching) & set(target_dynasty_values))
            values_count -= len(set(dynasty_value.values_conflicting) & set(target_dynasty_values))
            if dynasty_value.guid64 in target_dynasty_values:
                values_count += 1
        if self.value_threshold.compare(values_count):
            return TestResult.TRUE
        else:
            return TestResult(False, 'Alligned/Misalligned values for dynasties {} and {} failed comparison test for number of dynasty values: Present ({}) {} Required ({}).', source_sim, target_sim, values_count, self.value_threshold.comparison, self.value_threshold.value, tooltip=self.tooltip)

class CompareSimTraitsToAValuesTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'dynasty_value': TunablePackSafeReference(description="""
            The Dynasty Value to check.
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',)), 'value_threshold': TunableThreshold(description="""
            Number required to pass.
            """)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        values_count = 0
        for (trait_tuple, value_tuple) in self.dynasty_value.trait_modifiers:
            if source_sim.has_trait(trait_tuple[1]):
                values_count += value_tuple[1]
        if self.value_threshold.compare(values_count):
            return TestResult.TRUE
        else:
            return TestResult(False, 'Aligned/misaligned Personality Traits of a Sim:{} has for Dynasty Value:{} failed comparison test: Present ({}) {} Required ({}).', source_sim, self.dynasty_value.name, values_count, self.value_threshold.comparison, self.value_threshold.value, tooltip=self.tooltip)

class CompareSimTraitsToAllValuesInDynastyTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target for this test. The dynasty of the given sim.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'value_threshold': TunableThreshold(description="""
            Number required to pass.
            """)}

    def get_expected_args(self):
        return {'targets': self.target}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        target_sim = next(iter(targets), None)
        if target_sim is None:
            return TestResult(False, 'No target sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_target = dynasty_service.get_sim_dynasty(target_sim.id)
        if dynasty_target is None:
            return TestResult(False, '{} is not a member of a dynasty', target_sim, tooltip=self.tooltip)
        target_dynasty_values = dynasty_target.get_values()
        values_count = 0
        for (dynasty_value_id, dynasty_value) in target_dynasty_values.items():
            for (trait_tuple, value_tuple) in dynasty_value.trait_modifiers:
                if source_sim.has_trait(trait_tuple[1]):
                    values_count += value_tuple[1]
        if self.value_threshold.compare(values_count):
            return TestResult.TRUE
        else:
            return TestResult(False, 'Aligned/Misaligned Personality Traits of a Sim:{} has for all the Dynasty Values in a specific Dynasty:{} failed comparison test: Present ({}) {} Required ({}).', source_sim, dynasty_target, values_count, self.value_threshold.comparison, self.value_threshold.value, tooltip=self.tooltip)

class HasDynastyValueTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'dynasty_value': TunablePackSafeReference(description="""
            The Dynasty Value to check.
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',))}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        dynasty_values = dynasty.get_values()
        if self.dynasty_value.guid64 not in dynasty_values:
            return TestResult(False, "{}'s dynasty has not value {}", source_sim, self.dynasty_value, tooltip=self.tooltip)
        return TestResult.TRUE

class SimInDynastyTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        if not subjects:
            return TestResult(False, 'No subject sim found.', tooltip=self.tooltip)
        for subject in subjects:
            dynasty_source = dynasty_service.get_sim_dynasty(subject.id)
            if dynasty_source is None:
                continue
            if not targets:
                return TestResult(False, 'No target sim found.', tooltip=self.tooltip)
            for target in targets:
                dynasty_target = dynasty_service.get_sim_dynasty(target.id)
                if dynasty_source is dynasty_target:
                    return TestResult.TRUE
        return TestResult(False, 'No subject of SimInDynastyTest are in same dynasty as any of the targets.', tooltip=self.tooltip)

class CompareDynastyMemberCountTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'value_threshold': TunableThreshold(description="""
            Number required to pass.
            """)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_source = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty_source is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        members_count = len(dynasty_source.get_members())
        if self.value_threshold.compare(members_count):
            return TestResult.TRUE
        else:
            return TestResult(False, 'Dynasty Member Count Test of a Sim:{} with Dynasty:{} failed comparison test: Present ({}) {} Required ({}).', source_sim, dynasty_source, members_count, self.value_threshold.comparison, self.value_threshold.value, tooltip=self.tooltip)

class SimInAllyDynastyTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_source = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty_source is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        target_sim = next(iter(targets), None)
        if target_sim is None:
            return TestResult(False, 'No target sim found.', tooltip=self.tooltip)
        dynasty_target = dynasty_service.get_sim_dynasty(target_sim.id)
        if dynasty_target is None:
            return TestResult(False, '{} is not a member of a dynasty', target_sim, tooltip=self.tooltip)
        if not dynasty_source.is_ally(dynasty_target):
            return TestResult(False, "Dynasty:{} is not ally of Dynasty:{}'", dynasty_source, dynasty_target, tooltip=self.tooltip)
        return TestResult.TRUE

class SimInRivalDynastyTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_source = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty_source is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        target_sim = next(iter(targets), None)
        if target_sim is None:
            return TestResult(False, 'No target sim found.', tooltip=self.tooltip)
        dynasty_target = dynasty_service.get_sim_dynasty(target_sim.id)
        if dynasty_target is None:
            return TestResult(False, '{} is not a member of a dynasty', target_sim, tooltip=self.tooltip)
        if not dynasty_source.is_rival(dynasty_target):
            return TestResult(False, "Dynasty:{} is not rival of Dynasty:{}'", dynasty_source, dynasty_target, tooltip=self.tooltip)
        return TestResult.TRUE

class SimRelationshipDynastyMembersTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'required_relationship_bits': TunableTuple(match_any=TunableSet(description="""
                Any of these relationship bits will pass the test.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True)), match_all=TunableSet(description="""
                All of these relationship bits must be present to pass the
                test.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True))), 'is_member': Tunable(description=""": If ticked, checks if we have a rel who is a member of the specific dynasty. 
            If unticked, we check if we have a rel who is not a member of the dynasty
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        target_sim = next(iter(targets), None)
        if target_sim is None:
            return TestResult(False, 'No target sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_target = dynasty_service.get_sim_dynasty(target_sim.id)
        if dynasty_target is None:
            return TestResult(False, '{} is not a member of a dynasty', target_sim, tooltip=self.tooltip)

        def check_relationship(rel_tracker, sim_a_info, sim_b_info):
            if self.required_relationship_bits.match_any:
                for bit in self.required_relationship_bits.match_any:
                    if rel_tracker.has_bit(sim_b_info.id, bit):
                        break
                else:
                    return False
            if self.required_relationship_bits.match_all:
                for bit in self.required_relationship_bits.match_all:
                    if not rel_tracker.has_bit(sim_b_info.id, bit):
                        return False
            return True

        rel_tracker = source_sim.relationship_tracker
        if self.is_member:
            for member_sim_id in dynasty_target.get_members():
                member_sim_info = services.sim_info_manager().get(member_sim_id)
                if not member_sim_info is None:
                    if member_sim_info is source_sim:
                        continue
                    if check_relationship(rel_tracker, source_sim, member_sim_info):
                        return TestResult.TRUE
        else:
            relationship_service = services.relationship_service()
            for relationship in relationship_service.get_all_sim_relationships(source_sim.id):
                sim_info_b = relationship.find_sim_info_b()
                if not sim_info_b is None:
                    if sim_info_b is source_sim:
                        continue
                    if dynasty_service.get_sim_dynasty(sim_info_b.id) is dynasty_target:
                        continue
                    rel_bits = relationship.get_bits(source_sim.id)
                    if self.required_relationship_bits.match_any:
                        for rel_bit in self.required_relationship_bits.match_any:
                            if rel_bit in rel_bits:
                                return TestResult.TRUE
                    if self.required_relationship_bits.match_all:
                        match_found = True
                        for rel_bit in self.required_relationship_bits.match_all:
                            if rel_bit not in rel_bits:
                                match_found = False
                        if match_found:
                            return TestResult.TRUE
        return TestResult(False, 'No sim with matching relationship found.', tooltip=self.tooltip)

class CompareDynastyRankTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target of this test. A dynasty member sim.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'comparison_operator': TunableOperator(description='\n            ', default=Operator.EQUAL)}

    def get_expected_args(self):
        return {'targets': self.target}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        target_sim = next(iter(targets), None)
        if target_sim is None:
            return TestResult(False, 'No target sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_source = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty_source is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        dynasty_target = dynasty_service.get_sim_dynasty(target_sim.id)
        if dynasty_target is None:
            return TestResult(False, '{} is not a member of a dynasty', target_sim, tooltip=self.tooltip)
        source_rank = dynasty_source.get_member_rank(source_sim.id)
        target_rank = dynasty_target.get_member_rank(target_sim.id)
        threshold = sims4.math.Threshold(source_rank, self.comparison_operator)
        if not threshold.compare(target_rank):
            operator_symbol = sims4.math.Operator.from_function(self.comparison_operator).symbol
            return TestResult(False, 'DynastyRankTest failed comparison test for {} with rank:{} {} and {} with rank {}.', source_sim, source_rank, operator_symbol, target_sim, target_rank, tooltip=tooltip)
        return TestResult.TRUE

class DynastyRankPercentageTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'min_percentage': TunablePercent(description="""
            If the max is 90 and min is 75, we check if the Sim is in the highest 25% of the ranking of their Dynasty, 
            but not in the top 10%.
            """, default=0), 'max_percentage': TunablePercent(description="""
            If the max is 90 and min is 75, we check if the Sim is in the highest 25% of the ranking of their Dynasty, 
            but not in the top 10%.
            """, default=100)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_source = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty_source is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        dynasty_rank = dynasty_source.get_member_rank(source_sim.id)
        total_member_num = len(dynasty_source.get_members())
        reverse_rank = total_member_num - dynasty_rank + 1
        if self.min_percentage*total_member_num <= reverse_rank <= self.max_percentage*total_member_num:
            return TestResult.TRUE
        return TestResult(False, '{} Dynasty Rank:{} not in the given percentage range min:{} max:{}.', source_sim, dynasty_rank, self.min_percentage, self.max_percentage, tooltip=self.tooltip)

class CompareDynastyMemberContributionTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'value_threshold': TunableThreshold(description="""
            Number required to pass.
            """)}

    def get_expected_args(self):
        return {}

    def __call__(self, subjects=(), targets=(), tooltip=None):
        source_sim = next(iter(subjects), None)
        if source_sim is None:
            return TestResult(False, 'No source sim found.', tooltip=self.tooltip)
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'Dynasty Service does not exist.')
        dynasty_source = dynasty_service.get_sim_dynasty(source_sim.id)
        if dynasty_source is None:
            return TestResult(False, '{} is not a member of a dynasty', source_sim, tooltip=self.tooltip)
        member_data = dynasty_source.get_members_data()[source_sim.id]
        contribution = member_data.get_total_prestige()
        if self.value_threshold.compare(contribution):
            return TestResult.TRUE
        else:
            return TestResult(False, 'Dynasty Member Contribution Test of a Sim:{} with Dynasty:{} failed comparison test: Present ({}) {} Required ({}).', source_sim, dynasty_source, contribution, self.value_threshold.comparison, self.value_threshold.value, tooltip=self.tooltip)

class TunableDynastyValueTestsVariant(TunableVariant):

    def __init__(self, **kwargs):
        tunables = {'compare_dynasty_values': CompareDynastyValuesTest.TunableFactory(), 'compare_sim_traits_to_dynasty': CompareSimTraitsToAllValuesInDynastyTest.TunableFactory(), 'compare_sim_traits_to_value': CompareSimTraitsToAValuesTest.TunableFactory(), 'has_dynasty_value': HasDynastyValueTest.TunableFactory()}
        kwargs.update(tunables)
        super().__init__(**kwargs)

class TunableDynastyValueTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    FACTORY_TUNABLES = {'subjects': TunableEnumEntry(description="""
            The participant to run the dynasty test on.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'test_type': TunableDynastyValueTestsVariant(), 'negate': Tunable(description="""
            If this is true then it will negate 
            the result of the test type. For instance if this is true and the test
            would return true for whether or not a dynasty has a value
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
                return TestResult(False, 'Dynasty test passed but the result was negated.', tooltip=self.tooltip)
        return result

class TunableDynastyMemberTestsVariant(TunableVariant):

    def __init__(self, **kwargs):
        tunables = {'same_dynasty_membership': SimInDynastyTest.TunableFactory(), 'dynatsy_member_count_test': CompareDynastyMemberCountTest.TunableFactory(), 'sim_in_allied_dynasty_test': SimInAllyDynastyTest.TunableFactory(), 'sim_in_rival_dynasty_test': SimInRivalDynastyTest.TunableFactory(), 'sim_relationship_dynasty_members': SimRelationshipDynastyMembersTest.TunableFactory()}
        kwargs.update(tunables)
        super().__init__(**kwargs)

class TunableDynastyMemberTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    FACTORY_TUNABLES = {'subjects': TunableEnumEntry(description="""
            The participant to run the dynasty test on.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'targets': TunableEnumEntry(description="""
            The target for this test. The dynasty of the given sim.
            """, tunable_type=ParticipantType, default=ParticipantTypeSingleSim.TargetSim), 'test_type': TunableDynastyMemberTestsVariant(), 'negate': Tunable(description="""If this is true then it will negate 
            the result of the test type. For instance if this is true and the test
            would return true for whether or not a sim is member of a dynasty
            False will be returned instead.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        expected_args = {'subjects': self.subjects, 'targets': self.targets}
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
                return TestResult(False, 'Dynasty test passed but the result was negated.', tooltip=self.tooltip)
        return result

class TunableDynastyRankTestsVariant(TunableVariant):

    def __init__(self, **kwargs):
        tunables = {'dynasty_rank_compare_test': CompareDynastyRankTest.TunableFactory(), 'dynasty_rank_percentages_test': DynastyRankPercentageTest.TunableFactory(), 'dynasty_contribution_test': CompareDynastyMemberContributionTest.TunableFactory()}
        kwargs.update(tunables)
        super().__init__(**kwargs)

class TunableDynastyRankTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    FACTORY_TUNABLES = {'subjects': TunableEnumEntry(description="""
            The participant to run the dynasty test on.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'test_type': TunableDynastyRankTestsVariant(), 'negate': Tunable(description="""If this is true then it will negate 
            the result of the test type. For instance if this is true and the test
            would return true for whether or not a dynasty has a value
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
                return TestResult(False, 'Dynasty test passed but the result was negated.', tooltip=self.tooltip)
        return result

class DynastyTestEvents(enum.Int):
    Joined = TestEvent.DynastyJoined
    Founded = TestEvent.DynastyFounded
    Left = TestEvent.DynastyLeft
    KickedOut = TestEvent.DynastyKickedOut
    BecomeBlackSheep = TestEvent.DynastyBecomeBlackSheep
    LostBlackSheepStatus = TestEvent.DynastyLostBlackSheepStatus
    BecomeHead = TestEvent.DynastyBecomeHead
    StoppedBeingHead = TestEvent.DynastyStoppedBeingHead
    BecomeHeir = TestEvent.DynastyBecomeHeir
    StoppedBeingHeir = TestEvent.DynastyStoppedBeingHeir

class DynastyMilestoneTest(HasTunableSingletonFactory, AutoFactoryInit, event_testing.test_base.BaseTest):
    USES_DATA_OBJECT = True
    USES_EVENT_DATA = True
    FACTORY_TUNABLES = {'description': 'Check to see if the dynasty triggered its milestone events', 'test_event': TunableEnumEntry(description="""
            The event that we want to trigger this instance of the tuned
            test on.
            Joined                  - When a sim joins a dynasty
            Founded                 - When a sim starts a dynasty
            Left                    - When a sim leaves a dynasty
            KickedOut               - When a sim is kicked out of a dynasty
            BecomeBlackSheep        - When a sim becomes black sheep in a dynasty
            LostBlackSheepStatus    - When a sim looses black sheep status a dynasty
            BecomeHead              - When a sim becomes head of a dynasty
            StoppedBeingHead        - When a dynasty looses its head
            BecomeHeir              - When a sim becomes heir to a dynasty
            StoppedBeingHeir        - When a sim stops being heir to a dynasty
            """, tunable_type=DynastyTestEvents, default=None)}

    def get_test_events_to_register(self):
        return (self.test_event,)

    def get_expected_args(self):
        return {'event_dynasty_id': event_testing.test_constants.FROM_EVENT_DATA}

    @cached_test
    def __call__(self, event_dynasty_id=None):
        if event_dynasty_id is None:
            return TestResult(False, 'DynastyTest: Dynasty event {} did not have the dynasty id', self.test_event)
        else:
            return TestResult.TRUE

class DynastyIsAffordanceEncouragedTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'consider_traits': Tunable(description="""
            Check how sims traits affect the autonomy.
            """, tunable_type=bool, default=True), 'aligned': OptionalTunable(description="""
            If disabled, don't check the value alignment. If true, check if interaction is encouraged by dynasty values,
            if false, check if it is in discouraged list.
            """, tunable=Tunable(tunable_type=bool, default=True))}

    def get_expected_args(self):
        return {'subjects': ParticipantType.Actor, 'affordance': ParticipantType.Affordance}

    def _test_dynasty_values(self, subject, affordance_data=None):
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return TestResult(False, 'No dynasty service.')
        dynasty = dynasty_service.get_sim_dynasty(subject.sim_id)
        if dynasty is None:
            return TestResult(False, 'Subject has no dynasty.')
        if dynasty.is_interaction_encouraged_by_dynasty_rules_for_sim(subject, affordance_data, self.aligned, self.consider_traits):
            return TestResult.TRUE
        return TestResult(False, 'Affordance is not encouraged by the dynasty')

    def __call__(self, subjects=(), affordance=None) -> TestResult:
        subject = next(iter(subjects), None)
        if subject is None:
            return TestResult(False, 'Subject not found for dynasty encouragement test', tooltip=self.tooltip)
        if affordance is None:
            return TestResult(False, 'No affordance to test', tooltip=self.tooltip)
        if not self._test_dynasty_values(subject, affordance_data=affordance):
            return TestResult(False, 'Affordance is not encouraged by the dynasty', tooltip=self.tooltip)
        return TestResult.TRUE

