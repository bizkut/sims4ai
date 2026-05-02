# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from event_testing.resolver import Resolver
    from objects.game_object import GameObject
    from sims.sim_info import SimInfo
    from typing import *
from imaginary_friends.imaginary_friend_enums import ImaginaryFriendStatus
from imaginary_friends.imaginary_friend_service import ImaginaryFriendService
from interactions import ParticipantTypeSingle, ParticipantType
from interactions.utils.loot_basic_op import BaseLootOperation
from objects.client_object_mixin import ClientObjectMixin
from sims4.tuning.tunable import TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, OptionalTunable, TunableSimMinute
import services
import sims4
logger = sims4.log.Logger('ImaginaryFriendLootOps', default_owner='madang')

class _ImaginaryFriendLootOpBase(HasTunableSingletonFactory, AutoFactoryInit):

    def __call__(self, imaginary_friend_service:'ImaginaryFriendService', subject:'SimInfo', target:'GameObject', resolver:'Resolver') -> 'None':
        raise NotImplementedError

class _AddImaginaryFriend(_ImaginaryFriendLootOpBase):

    def __call__(self, imaginary_friend_service:'ImaginaryFriendService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if target is None or not target.is_sim:
            logger.error('Cannot add subject {} as Imaginary Friend to target {}.', subject, target)
            return
        imaginary_friend_service.add_imaginary_friend(subject.sim_id, target.sim_id)

class _UpdateStatus(_ImaginaryFriendLootOpBase):
    FACTORY_TUNABLES = {'status': TunableEnumEntry(description="""
            The ImaginaryFriendStatus enum to set on the (Imaginary Friend) target.
            """, tunable_type=ImaginaryFriendStatus, default=ImaginaryFriendStatus.ACTIVE)}

    def __call__(self, imaginary_friend_service:'ImaginaryFriendService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if target is None or not target.is_sim:
            logger.error('Cannot update status of Imaginary Friend target {}.', target)
            return
        imaginary_friend_service.set_imaginary_friend_status(target.sim_id, self.status)

class _TransferName(_ImaginaryFriendLootOpBase):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The Sim participant whose name will be updated.  This can either be a newly
            created Imaginary Friend Sim, or an Imaginary Friend Sim turned real.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.ActorImaginaryFriend)}

    def __call__(self, imaginary_friend_service:'ImaginaryFriendService', subject:'SimInfo', target:'GameObject', resolver:'Resolver') -> 'None':
        if target is None:
            logger.error('Cannot transfer Imaginary Friend name from target {} to participant {}.', target, subject)
            return
        if target.has_custom_name():
            created_sim = resolver.get_participant(self.participant)
            if created_sim is not None and created_sim.is_sim:
                created_sim.full_name_key = 0
                created_sim.last_name = ''
                created_sim.first_name = target.custom_name

class _DismissImaginaryFriend(_ImaginaryFriendLootOpBase):
    FACTORY_TUNABLES = {'fade_duration': OptionalTunable(tunable=TunableSimMinute(description="""
                The number of sim minutes it should take for the Imaginary Friend Sim to
                fade out when getting destroyed.
                """, default=1.2), disabled_name='use_default_fade_duration', enabled_name='use_custom_fade_duration')}

    def __call__(self, imaginary_friend_service:'ImaginaryFriendService', subject:'SimInfo', target:'GameObject', resolver:'Resolver') -> 'None':
        fade_duration = self.fade_duration if self.fade_duration is not None else ClientObjectMixin.FADE_DURATION
        imaginary_friend_service.dismiss_imaginary_friend(subject.sim_id, fade_duration=fade_duration)

class ImaginaryFriendLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'operation': TunableVariant(description="""
            Imaginary Friend operation to perform.
            """, add_imaginary_friend=_AddImaginaryFriend.TunableFactory(), update_status=_UpdateStatus.TunableFactory(), transfer_name=_TransferName.TunableFactory(), dismiss_imaginary_friend=_DismissImaginaryFriend.TunableFactory(), default='add_imaginary_friend'), 'target': TunableEnumEntry(description="""
            The target sim or object of this loot operation.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Object)}

    def __init__(self, operation, target=None, **kwargs) -> 'None':
        super().__init__(target_participant_type=target, **kwargs)
        self.operation = operation

    def _apply_to_subject_and_target(self, subject:'SimInfo', target:'GameObject', resolver:'Resolver') -> 'None':
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is None:
            return
        if subject is None or not subject.is_sim:
            logger.error('Cannot apply Imaginary Friend loot on invalid subject {}.', subject)
            return
        self.operation(imaginary_friend_service, subject, target, resolver)

