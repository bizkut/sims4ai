# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.script_object import ScriptObject
    from sims.sim import Sim
    from sims.sim_info import SimInfo
    from sims4.localization import TunableLocalizedStringFactory
    from travel_group.travel_group import TravelGroup
import sims4.math
from event_testing.test_base import BaseTest
from event_testing.results import TestResult
from caches import cached_test
from interactions import ParticipantType
from protocolbuffers.FileSerialization_pb2 import TravelGroupData
from sims4.tuning.tunable import HasTunableSingletonFactory, TunableEnumEntry, AutoFactoryInit, Tunable, TunableVariant, TunableThreshold, TunableRange, OptionalTunable, TunableReference
from singletons import EMPTY_SET
import services

class _TravelGroupTestVariantBase(HasTunableSingletonFactory, AutoFactoryInit):

    @property
    def additional_expected_args(self):
        return EMPTY_SET

    @property
    def requires_existing_travel_group(self):
        return True

    def _test_travel_group(self, participant, travel_group, tooltip, **kwargs):
        raise NotImplementedError

class _TravelGroupExists(_TravelGroupTestVariantBase):
    FACTORY_TUNABLES = {'exists': Tunable(description="""
            If checked, this test will fail if no travel group related to the participant as specified exists. 
            If unchecked, this test will fail if one does exist.
            """, tunable_type=bool, default=True)}

    @property
    def requires_existing_travel_group(self):
        return self.exists

    def _test_travel_group(self, participant, travel_group, tooltip, **kwargs):
        if travel_group is None and self.exists or not (travel_group is not None and not self.exists):
            return TestResult(False, 'Participant {} is not in a travel group as expected.', participant, tooltip=tooltip)
        return TestResult.TRUE

class _TravelGroupAddParticipant(_TravelGroupTestVariantBase):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant to be added.
            """, tunable_type=ParticipantType, default=ParticipantType.TargetSim)}

    @property
    def additional_expected_args(self):
        return {'targets': self.participant}

    def _test_travel_group(self, participant, travel_group, tooltip, targets=(), **kwargs):
        if not targets or any(not t.is_sim or not travel_group.can_add_to_travel_group(t) for t in targets):
            return TestResult(False, 'Target cannot be added to travel group {}', travel_group, tooltip=tooltip)
        return TestResult.TRUE

class _TravelGroupIncludesParticipant(_TravelGroupTestVariantBase):
    FACTORY_TUNABLES = {'in_group': Tunable(description="""
            If checked, this test will fail if the target participant is not in the
            travel group. If unchecked, this test will fail if the target
            is in the travel group.
            """, tunable_type=bool, default=True), 'target_participant': TunableEnumEntry(description="""
            The participant to be tested.
            """, tunable_type=ParticipantType, default=ParticipantType.TargetSim)}

    @property
    def requires_existing_travel_group(self):
        return self.in_group

    @property
    def additional_expected_args(self):
        return {'targets': self.target_participant}

    def _test_travel_group(self, participant:'ParticipantType', travel_group:'TravelGroup', tooltip:'TunableLocalizedStringFactory', targets:'Tuple[Union[SimInfo, ScriptObject]]'=(), **kwargs) -> 'TestResult':
        if travel_group is None:
            return TestResult.TRUE
        not_in_group = not targets or any(not t.is_sim or t not in travel_group for t in targets)
        if self.in_group == not_in_group:
            return TestResult(False, 'Participant {} existence in travel group not as desired.', targets, tooltip=tooltip)
        return TestResult.TRUE

class _TravelGroupFreeSlots(_TravelGroupTestVariantBase):
    FACTORY_TUNABLES = {'count': TunableThreshold(description="""
            The number of required free slots for the specified
            travel group.
            """, value=TunableRange(description="""
                The range of required free slots.
                """, tunable_type=int, minimum=0, default=1), default=sims4.math.Threshold(1, sims4.math.Operator.GREATER_OR_EQUAL.function))}

    def _test_travel_group(self, participant, travel_group, tooltip, **kwargs):
        free_slot_count = travel_group.free_slot_count
        if not self.count.compare(free_slot_count):
            return TestResult(False, "Travel Group doesn't meet free slot count requirement.", tooltip=tooltip)
        return TestResult.TRUE

class _TravelGroupRoomForStayover(_TravelGroupTestVariantBase):

    @property
    def requires_existing_travel_group(self):
        return False

    def _test_travel_group(self, participant, travel_group, tooltip, **kwargs):
        if services.travel_group_manager().get_stayover_capacity(participant.household) < 1:
            return TestResult(False, 'Too many household sims/roommates for a stayover', tooltip=tooltip)
        return TestResult.TRUE

class _TravelGroupCanExtendStay(_TravelGroupTestVariantBase):

    def _test_travel_group(self, participant, travel_group, tooltip, **kwargs):
        if travel_group.end_timestamp is None:
            return TestResult(False, 'Travel group {} has no end time set and cannot be extended', travel_group, tooltip=tooltip)
        return TestResult.TRUE

class _TravelGroupIsGetawaySchedule(_TravelGroupTestVariantBase):
    FACTORY_TUNABLES = {'custom_schedule_preset': TunableReference(description="""
            A reference to a CustomSchedulePreset (Premade Getaway).
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('CustomSchedulePreset',))}

    @property
    def requires_existing_travel_group(self):
        return True

    def _test_travel_group(self, participant:'Union[SimInfo, Sim]', travel_group:'TravelGroup', tooltip:'TunableLocalizedStringFactory', **kwargs) -> 'TestResult':
        if not travel_group.group_type == TravelGroupData.GROUPTYPE_GETAWAY:
            return TestResult(False, 'Not in a Getaway', tooltip=tooltip)
        custom_schedule = travel_group.get_getaway_schedule()
        if custom_schedule is None:
            return TestResult(False, 'Travel group has no schedule', tooltip=tooltip)
        if custom_schedule.is_schedule_preset(self.custom_schedule_preset):
            return TestResult.TRUE
        return TestResult(False, "Travel group doesn't have a schedule based off the specified preset", tooltip=tooltip)

class _TravelGroupSupportsManualInvites(_TravelGroupTestVariantBase):

    @property
    def requires_existing_travel_group(self):
        return True

    def _test_travel_group(self, participant:'Union[SimInfo, Sim]', travel_group:'TravelGroup', tooltip:'TunableLocalizedStringFactory', **kwargs):
        if travel_group.supports_manually_inviting_sims:
            return TestResult.TRUE
        return TestResult(False, "TravelGroup doesn't support manually adding sims to the TravelGroup", tooltip=tooltip)

class TravelGroupTest(BaseTest, HasTunableSingletonFactory):
    test_events = ()
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The subject whose travel group is the object of this test.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'include_household_travel_group': Tunable(description="""
            If checked, the travel group that any sims in the participant's
            household will be used in the event that the participant is not
            actually on vacation.
            """, tunable_type=bool, default=False), 'hosted_travel_group': OptionalTunable(description="""
            If Enabled and Checked, only a travel group hosted at the participants home lot will be considered.
            If Enabled and Unchecked, we will consider a hosted travel group or a travel group the sim/household is part of.
            If Disabled we will only consider a travel group the sim/household is part of.
            
            Note: A household can only either be in a travel group or hosting a travel group, not both.
            """, tunable=Tunable(description="""
                If checked, only include any travel group staying at the participants home lot.
                """, tunable_type=bool, default=False)), 'test_type': TunableVariant(description="""
            The type of test to determine what about this travel group's size
            we care about.
            """, in_travel_group=_TravelGroupExists.TunableFactory(description="""
                Use this option when testing to see if a travel group exists as specified relative to the participant.
                """), participant=_TravelGroupAddParticipant.TunableFactory(description="""
                Use this option when you're testing a specific Sim being added
                to the travel group.
                """), count=_TravelGroupFreeSlots.TunableFactory(description="""
                Use this option when you're testing for a specific number of
                free slots in the travel group.
                """), can_extend=_TravelGroupCanExtendStay.TunableFactory(description="""
                Use this option to check whether or not a participant can
                extend their vacation. This test will fail if the participant is
                not in a travel group or their travel group does not have
                an end time specified.
                """), includes_target_participant=_TravelGroupIncludesParticipant.TunableFactory(description="""
                Use this option when testing to see whether or not a target sim is in a travel group related to the
                participant as specified.
                """), stayover_room=_TravelGroupRoomForStayover.TunableFactory(description="""
                Use this option to check whether there is enough room on the participant's lot
                to host a stayover.
                """), is_getaway_schedule=_TravelGroupIsGetawaySchedule.TunableFactory(description="""
                Use this option to check whether the participant is in a getaway based on the specified schedule.
                """), supports_manual_invites=_TravelGroupSupportsManualInvites.TunableFactory(description="""
                Use this option to check whether the participant is in a TravelGroup that supports inviting
                other sims into it outside of the creation flow.
                """), default='count')}

    def __init__(self, participant, test_type, include_household_travel_group, hosted_travel_group, **kwargs):
        super().__init__(**kwargs)
        self.participant = participant
        self.include_household_travel_group = include_household_travel_group
        self.hosted_travel_group = hosted_travel_group
        self.test_type = test_type
        self._expected_args = {'participants': self.participant}
        if test_type.additional_expected_args:
            self._expected_args.update(test_type.additional_expected_args)

    def get_expected_args(self):
        return self._expected_args

    @cached_test
    def __call__(self, participants=(), targets=()):
        for participant in participants:
            if not participant.is_sim:
                return TestResult(False, 'Participant {} is not a sim.', participant, tooltip=self.tooltip)
            if self.hosted_travel_group:
                travel_group = services.travel_group_manager().get_travel_group_by_zone_id(participant.household.home_zone_id)
            else:
                travel_group = participant.travel_group
                if travel_group is None and self.include_household_travel_group:
                    travel_group = participant.household.get_travel_group()
                if travel_group is None and self.hosted_travel_group is not None:
                    travel_group = services.travel_group_manager().get_travel_group_by_zone_id(participant.household.home_zone_id)
            if travel_group is None and self.test_type.requires_existing_travel_group:
                return TestResult(False, 'Participant {} is not in a travel group.', participant, tooltip=self.tooltip)
            test_result = self.test_type._test_travel_group(participant, travel_group, self.tooltip, targets=targets)
            if not test_result:
                return test_result
        return TestResult.TRUE

