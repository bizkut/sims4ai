# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from sims4.localization import TunableLocalizedStringFactory
    from typing import *
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from imaginary_friends.imaginary_friend_enums import ImaginaryFriendStatus
from interactions import ParticipantType, ParticipantTypeSingle, ParticipantTypeActorTargetSim
from objects.components import types
from sims4.tuning.tunable import TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, Tunable
import services
import sims4
logger = sims4.log.Logger('ImaginaryFriendTests', default_owner='madang')

class _ImaginaryFriendExistsTest(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'include_inactive': Tunable(description="""
            If checked, also check if they have an inactive Imaginary Friend.
            """, tunable_type=bool, default=False)}

    def _get_expected_args(self) -> 'Dict[str, ParticipantType]':
        return {}

    def _evaluate(self, negate:'bool', tooltip:'TunableLocalizedStringFactory', subject:'Tuple'=()) -> 'TestResult':
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is not None:
            subject = next(iter(subject))
            if subject is None:
                return TestResult(False, 'The subject is None, fix in tuning.', tooltip=tooltip)
            if imaginary_friend_service.get_active_imaginary_friend(subject.id) is not None:
                if negate:
                    return TestResult(False, 'Subject {} already has an active Imaginary Friend.', subject, tooltip=tooltip)
                return TestResult.TRUE
            if self.include_inactive and imaginary_friend_service.get_inactive_imaginary_friend(subject.id) is not None:
                if negate:
                    return TestResult(False, 'Subject {} already has an inactive Imaginary Friend.', subject, tooltip=tooltip)
                return TestResult.TRUE
        if negate:
            return TestResult.TRUE
        return TestResult(False, 'Subject {} does not have an active/inactive Imaginary Friend.', subject, tooltip=tooltip)

class _ImaginaryFriendInstantiatedTest(HasTunableSingletonFactory):

    def _get_expected_args(self) -> 'Dict[str, ParticipantType]':
        return {}

    def _evaluate(self, negate:'bool', tooltip:'TunableLocalizedStringFactory', subject:'Tuple'=()) -> 'TestResult':
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is not None:
            subject = next(iter(subject))
            if subject is None:
                return TestResult(False, 'The subject is None, fix in tuning.', tooltip=tooltip)
            imaginary_friend_sim_id = imaginary_friend_service.get_active_imaginary_friend(subject.id)
            if imaginary_friend_sim_id is None:
                imaginary_friend_sim_id = imaginary_friend_service.get_inactive_imaginary_friend(subject.id)
            if imaginary_friend_sim_id is not None:
                imaginary_friend_sim_info = services.sim_info_manager().get(imaginary_friend_sim_id)
                if imaginary_friend_sim_info is not None and imaginary_friend_sim_info.is_instanced():
                    if negate:
                        return TestResult(False, 'Subject {} already has an instanced Imaginary Friend.', subject, tooltip=tooltip)
                    return TestResult.TRUE
        if negate:
            return TestResult.TRUE
        return TestResult(False, 'Subject {} does not have a currently instantiated Imaginary Friend.', subject, tooltip=tooltip)

class _ImaginaryFriendStatusTest(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target of this Imaginary Friend test.  This should be an object participant.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Object), 'status': TunableEnumEntry(description="""
            The Imaginary Friend Status to test for.
            """, tunable_type=ImaginaryFriendStatus, default=ImaginaryFriendStatus.ACTIVE)}

    def _get_expected_args(self) -> 'Dict[str, ParticipantType]':
        return {'target': self.target}

    def _evaluate(self, negate:'bool', tooltip:'TunableLocalizedStringFactory', subject:'Tuple'=(), target:'Tuple'=()) -> 'TestResult':
        imaginary_friend_sim_info = None
        subject = next(iter(subject))
        target = next(iter(target))
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is not None:
            if subject is None or target is None:
                return TestResult(False, 'The subject / target is None, fix in tuning.', tooltip=tooltip)
            if target.has_component(types.STORED_SIM_INFO_COMPONENT):
                imaginary_friend_sim_info = target.get_stored_sim_info()
            if imaginary_friend_sim_info is None:
                return TestResult(False, 'Unable to get stored sim from target {}', target, tooltip=tooltip)
            if not imaginary_friend_service.is_imaginary_friend(imaginary_friend_sim_info.sim_id):
                return TestResult(False, 'Stored sim {} on target is not an Imaginary Friend', imaginary_friend_sim_info, tooltip=tooltip)
            if imaginary_friend_service.get_imaginary_friend_status(imaginary_friend_sim_info.sim_id) == self.status:
                if negate:
                    return TestResult(False, 'Imaginary Friend sim {} stored on target {} has status {}', imaginary_friend_sim_info, target, self.status, tooltip=tooltip)
                return TestResult.TRUE
        if negate:
            return TestResult.TRUE
        return TestResult(False, 'Imaginary Friend sim {} stored on target {} does not have status {}', imaginary_friend_sim_info, target, self.status, tooltip=tooltip)

class _ImaginaryFriendOwnershipTest(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target of this Imaginary Friend test.  This should be an object participant.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Object)}

    def _get_expected_args(self) -> 'Dict[str, ParticipantType]':
        return {'target': self.target}

    def _evaluate(self, negate:'bool', tooltip:'TunableLocalizedStringFactory', subject:'Tuple'=(), target:'Tuple'=()) -> 'TestResult':
        imaginary_friend_sim_info = None
        subject = next(iter(subject))
        target = next(iter(target))
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is not None:
            if subject is None or target is None:
                return TestResult(False, 'The subject / target is None, fix in tuning.', tooltip=tooltip)
            if target.has_component(types.STORED_SIM_INFO_COMPONENT):
                imaginary_friend_sim_info = target.get_stored_sim_info()
            if imaginary_friend_sim_info is None:
                return TestResult(False, 'Unable to get stored sim from target {}', target, tooltip=tooltip)
            if not imaginary_friend_service.is_imaginary_friend(imaginary_friend_sim_info.sim_id):
                return TestResult(False, 'Stored sim {} on target is not an Imaginary Friend', imaginary_friend_sim_info, tooltip=tooltip)
            if imaginary_friend_service.get_child_sim(imaginary_friend_sim_info.sim_id) == subject.id:
                if negate:
                    return TestResult(False, 'Imaginary Friend sim {} stored on target {} was created by {}', imaginary_friend_sim_info, target, subject, tooltip=tooltip)
                return TestResult.TRUE
        if negate:
            return TestResult.TRUE
        return TestResult(False, 'Imaginary Friend sim {} stored on target {} was not created by {}', imaginary_friend_sim_info, target, subject, tooltip=tooltip)

class _ImaginaryFriendDollInstancedTest(HasTunableSingletonFactory):

    def _get_expected_args(self) -> 'Dict[str, ParticipantType]':
        return {}

    def _evaluate(self, negate:'bool', tooltip:'TunableLocalizedStringFactory', subject:'Tuple'=()) -> 'TestResult':
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is not None:
            subject = next(iter(subject))
            if subject is None:
                return TestResult(False, 'The subject is None, fix in tuning.', tooltip=tooltip)
            imaginary_friend_sim_id = imaginary_friend_service.get_active_imaginary_friend(subject.id)
            if imaginary_friend_sim_id is not None:
                doll_object_id = imaginary_friend_service.get_imaginary_friend_doll(imaginary_friend_sim_id)
                if doll_object_id is not None and services.object_manager().get(doll_object_id) is not None:
                    if negate:
                        return TestResult(False, 'Subject {} has an instanced Imaginary Friend Doll in the zone.', subject, tooltip=tooltip)
                    return TestResult.TRUE
        if negate:
            return TestResult.TRUE
        return TestResult(False, 'Subject {} does not have an active Imaginary Friend Doll in the zone.', subject, tooltip=tooltip)

class ImaginaryFriendTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'test_type': TunableVariant(description="""
            The type of Imaginary Friend test to run.
            """, imaginary_friend_exists=_ImaginaryFriendExistsTest.TunableFactory(), imaginary_friend_instantiated=_ImaginaryFriendInstantiatedTest.TunableFactory(), imaginary_friend_status=_ImaginaryFriendStatusTest.TunableFactory(), imaginary_friend_ownership=_ImaginaryFriendOwnershipTest.TunableFactory(), imaginary_friend_doll=_ImaginaryFriendDollInstancedTest.TunableFactory()), 'subject': TunableEnumEntry(description="""
            The sim on whom the Imaginary Friend test will apply to.
            """, tunable_type=ParticipantTypeActorTargetSim, default=ParticipantTypeActorTargetSim.Actor), 'negate': Tunable(description="""
            Returns the opposite of the test results.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self) -> 'Dict[str, ParticipantType]':
        args = self.test_type._get_expected_args()
        args['subject'] = self.subject
        return args

    def __call__(self, *args, **kwargs) -> 'TestResult':
        return self.test_type._evaluate(self.negate, self.tooltip, *args, **kwargs)

