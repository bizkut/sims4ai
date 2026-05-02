# Decompiled with unpyc3
from __future__ import annotations
from dynasty.dynasty_enums import RemoveMemberReason
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from event_testing.resolver import Resolver
    from dynasty.dynasty_service import DynastyService
    from objects.game_object import GameObject
    from sims.sim_info import SimInfo
    from typing import *
from interactions import ParticipantTypeSingle
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, Tunable, TunablePackSafeReference, OptionalTunable, TunableReference
import sims4
import services
logger = sims4.log.Logger('DynastyLootOps', default_owner='bahar.shefket')

class DynastyLootOpBase(HasTunableSingletonFactory, AutoFactoryInit):

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'GameObject', resolver:'Resolver') -> 'None':
        raise NotImplementedError

class AddMemberSim(DynastyLootOpBase):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target sim or object of this loot operation.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor)}

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if target is None or not target.is_sim:
            logger.error('Target of Dynasty loot is None or not a sim.')
            return False
        dynasty_target = dynasty_service.get_sim_dynasty(target.id)
        if dynasty_target is None:
            logger.error('Target {} of  AddMemberSim to Dynasty loot does not have a dynasty.', target)
            return
        dynasty_source = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty_source is not None:
            dynasty_source.remove_member(subject.id, update_client=True)
        dynasty_target.add_member(subject, update_client=True)

class RemoveMemberSim(DynastyLootOpBase):
    FACTORY_TUNABLES = {'removed_forcefully': Tunable(description="""
            Whether or not the sim left by itself or removed by head or something else.
            """, tunable_type=bool, default=False)}

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            logger.error('Target {} of  RemoveMemberSim from Dynasty loot does not have a dynasty.', target)
            return
        remove_reason = RemoveMemberReason.KICKED_OUT if self.removed_forcefully else RemoveMemberReason.LEFT_DYNASTY
        dynasty.remove_member(subject.id, remove_reason=remove_reason, update_client=True)
        interaction = resolver.interaction
        if interaction is not None:
            interaction.set_saved_participant(0, subject)

class SetDynastyHead(DynastyLootOpBase):

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            logger.error('Subject {} of  SetDynastyHead Loot does not have a dynasty.', subject)
            return
        dynasty.set_head(subject.id, update_client=True, reason_step_down=True)

class SetDynastyHeir(DynastyLootOpBase):

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            logger.error('Subject {} of  SetDynastyHeir Loot does not have a dynasty.', subject)
            return
        dynasty.set_heir(subject.id, update_client=True)

class SetDynastyBlackSheep(DynastyLootOpBase):
    FACTORY_TUNABLES = {'negate': Tunable(description="""
            If checked, will remove the black sheep status on the subject
            """, tunable_type=bool, default=False)}

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            logger.error('Subject {} of  SetDynastyBlackSheep Loot does not have a dynasty.', subject)
            return
        dynasty.set_black_sheep(subject, negate=self.negate, update_client=True)

class RemoveDynastyHeir(DynastyLootOpBase):

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            logger.error('Subject {} of  SetDynastyHeir Loot does not have a dynasty.', subject)
            return
        dynasty.set_heir(0, update_client=True)

class UpdateMemberPrestige(DynastyLootOpBase):
    FACTORY_TUNABLES = {'amount': Tunable(description="""
            The amount of individual prestige change of the subject.
            """, tunable_type=float, default=1), 'dynasty_value': OptionalTunable(description="""
            If enabled, a dynasty value can be tuned as source of prestige.
            """, tunable=TunablePackSafeReference(description="""
                The Dynasty Value to check.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',)))}

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            return
        if self.dynasty_value is not None and not dynasty.has_value(self.dynasty_value):
            return
        dynasty.update_individual_prestige(subject, self.amount, dynasty_value=self.dynasty_value, update_total_prestige=True)

class UpdateMemberCareerPrestige(DynastyLootOpBase):

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            return
        dynasty.apply_daily_career_prestige(subject, update_total_prestige=True, update_rankings=True)

class UpdateMemberUnity(DynastyLootOpBase):
    FACTORY_TUNABLES = {'amount': Tunable(description="""
            The amount of individual prestige change of the subject.
            """, tunable_type=float, default=1), 'dynasty_value': OptionalTunable(description="""
            If enabled, a dynasty value can be tuned as source of unity.
            """, tunable=TunablePackSafeReference(description="""
                The Dynasty Value to check.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('DynastyValue',)))}

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty is None:
            logger.error('Subject {} of  UpdateUnity Loot does not have a dynasty.', subject)
            return
        elif self.dynasty_value is not None and not dynasty.has_value(self.dynasty_value):
            logger.debug('Dynasty:{} of subject:{} of UpdateUnity Loot does not have the dynasty value: {}.', dynasty, subject, self.dynasty_value)
            return

class DynastyAllianceLoot(DynastyLootOpBase):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target sim or object of this loot operation.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'toggle_alliance': Tunable(description="""
            If checked it will start alliance if not it will end it.
            """, tunable_type=bool, default=True)}

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if target is None or not target.is_sim:
            logger.error('Target of Dynasty loot is None or not a sim.')
            return False
        dynasty_target = dynasty_service.get_sim_dynasty(target.id)
        if dynasty_target is None:
            logger.error('Target {} of  DynastyAllianceLoot does not have a dynasty.', target)
            return
        dynasty_source = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty_source is None:
            logger.error('Subject {} of  DynastyAllianceLoot does not have a dynasty.', target)
            return
        if self.toggle_alliance:
            dynasty_service.add_alliance(dynasty_source, dynasty_target)
        else:
            dynasty_service.end_alliance(dynasty_source, dynasty_target)

class DynastyRivalryLoot(DynastyLootOpBase):
    FACTORY_TUNABLES = {'target': TunableEnumEntry(description="""
            The target sim or object of this loot operation.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'toggle_rivalry': Tunable(description="""
            If checked it will start rivalry if not it will end it.
            """, tunable_type=bool, default=True)}

    def __call__(self, dynasty_service:'DynastyService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if target is None or not target.is_sim:
            logger.error('Target of Dynasty loot is None or not a sim.')
            return False
        dynasty_target = dynasty_service.get_sim_dynasty(target.id)
        if dynasty_target is None:
            logger.error('Target {} of  DynastyRivalryLoot does not have a dynasty.', target)
            return
        dynasty_source = dynasty_service.get_sim_dynasty(subject.id)
        if dynasty_source is None:
            logger.error('Subject {} of  DynastyRivalryLoot does not have a dynasty.', target)
            return
        if self.toggle_rivalry:
            dynasty_service.add_rivalry(dynasty_source, dynasty_target)
        else:
            dynasty_service.end_rivalry(dynasty_source, dynasty_target)

class DynastyLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'operation': TunableVariant(description="""
            Dynasty operation to perform.
            """, add_member=AddMemberSim.TunableFactory(), remove_member=RemoveMemberSim.TunableFactory(), set_head=SetDynastyHead.TunableFactory(), set_heir=SetDynastyHeir.TunableFactory(), set_black_sheep_status=SetDynastyBlackSheep.TunableFactory(), remove_heir=RemoveDynastyHeir.TunableFactory(), prestige_loot=UpdateMemberPrestige.TunableFactory(), prestige_career_loot=UpdateMemberCareerPrestige.TunableFactory(), unity_loot=UpdateMemberUnity.TunableFactory(), alliance=DynastyAllianceLoot.TunableFactory(), rivalry=DynastyRivalryLoot.TunableFactory(), default='add_member')}

    def __init__(self, operation, **kwargs) -> 'None':
        if hasattr(operation, 'target'):
            super().__init__(target_participant_type=operation.target, **kwargs)
        else:
            super().__init__(**kwargs)
        self.operation = operation

    def _apply_to_subject_and_target(self, subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return
        if subject is None or not subject.is_sim:
            logger.error('Cannot apply dynasty loot on invalid subject {}.', subject)
            return
        self.operation(dynasty_service, subject, target, resolver)

