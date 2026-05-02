# Decompiled with unpyc3
from __future__ import annotations
import enum
from kingdom.kingdom_enums import TaxLevel
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from event_testing.resolver import Resolver
    from objects.game_object import GameObject
    from sims.sim_info import SimInfo
    from kingdom.kingdom_service import KingdomService
    from typing import *
from interactions import ParticipantTypeSingle
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableList
import sims4
import services
logger = sims4.log.Logger('KingdomLootOps', default_owner='javier.canon')

class _KingdomLootOpBase(HasTunableSingletonFactory, AutoFactoryInit):

    def __call__(self, kingdom_service:'KingdomService', subject:'SimInfo', target:'GameObject', resolver:'Resolver') -> 'None':
        raise NotImplementedError

class _SetInheritingSim(_KingdomLootOpBase):

    def __call__(self, kingdom_service:'KingdomService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if target is None or not target.is_sim:
            logger.error('Cannot add subject {} as Inheriting to target {}.', subject, target)
            return
        kingdom_service.set_inheriting_sim(target, subject)

class _SetTaxLevel(_KingdomLootOpBase):
    FACTORY_TUNABLES = {'tax_level': TunableEnumEntry(description="""
            The tax level to set.
            """, tunable_type=TaxLevel, default=TaxLevel.NONE)}

    def __call__(self, kingdom_service:'KingdomService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if subject is None or not subject.is_sim:
            logger.error('Cannot set tax level for invalid subject {}.', subject)
            return
        neighborhood_id = subject.get_neighborhood_id_of_home_zone()
        if neighborhood_id is None:
            logger.error('Cannot set tax level for subject {} with no neighborhood.', subject)
            return
        kingdom_service.set_tax_level(neighborhood_id, self.tax_level)

class _ClaimTitle(_KingdomLootOpBase):
    FACTORY_TUNABLES = {'on_claim_loots': TunableList(description="""
            Loots to run when the sim claims a title.
            Actor will be all the sims that can claim the title
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))}

    def __call__(self, kingdom_service:'KingdomService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if subject is None or not subject.is_sim:
            logger.error('Cannot claim title for invalid subject {}.', subject)
            return
        kingdom_service.claim_title(subject, self.on_claim_loots)

class KingdomSetVirtualNeighborhoodLocation(enum.Int):
    CURRENT_NEIGHBORHOOD = 0
    TARGET_SIM_NEIGHBORHOOD = 1

class _KingdomSetVirtualNeighborhood(_KingdomLootOpBase):
    FACTORY_TUNABLES = {'neighborhood': TunableEnumEntry(description="""
            The neighborhood to set the virtual neighborhood to.
            """, tunable_type=KingdomSetVirtualNeighborhoodLocation, default=KingdomSetVirtualNeighborhoodLocation.CURRENT_NEIGHBORHOOD)}

    def __call__(self, kingdom_service:'KingdomService', subject:'SimInfo', target:'SimInfo', resolver:'Resolver') -> 'None':
        if subject is None or not subject.is_sim:
            logger.error('Cannot set virtual neighborhood for invalid subject {}.', subject)
            return
        if self.neighborhood == KingdomSetVirtualNeighborhoodLocation.CURRENT_NEIGHBORHOOD:
            current_zone = services.current_zone()
            if current_zone is None:
                logger.error('Cannot set virtual neighborhood for subject {} with no current zone.', subject)
                return
            neighborhood_id = current_zone.neighborhood_id
        elif self.neighborhood == KingdomSetVirtualNeighborhoodLocation.TARGET_SIM_NEIGHBORHOOD:
            if target is None or not target.is_sim:
                logger.error('Cannot set virtual neighborhood for subject {} with invalid target {}.', subject, target)
                return
            neighborhood_id = target.get_neighborhood_id_of_home_zone()
        if neighborhood_id is None:
            logger.error('Cannot set virtual neighborhood for subject {} with no neighborhood.', subject)
            return
        kingdom_service.set_sim_virtual_neighborhood(subject.sim_id, neighborhood_id)

class KingdomLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'operation': TunableVariant(description="""
            Kingdom operation to perform.
            """, set_inheriting_sim=_SetInheritingSim.TunableFactory(), set_tax_level=_SetTaxLevel.TunableFactory(), claim_title=_ClaimTitle.TunableFactory(), set_virtual_neighborhood=_KingdomSetVirtualNeighborhood.TunableFactory(), default='set_inheriting_sim'), 'target': TunableEnumEntry(description="""
            The target sim or object of this loot operation.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Object)}

    def __init__(self, operation, target=None, **kwargs) -> 'None':
        super().__init__(target_participant_type=target, **kwargs)
        self.operation = operation

    def _apply_to_subject_and_target(self, subject:'SimInfo', target:'GameObject', resolver:'Resolver') -> 'None':
        kingdom_service = services.kingdom_service()
        if kingdom_service is None:
            return
        if subject is None or not subject.is_sim:
            logger.error('Cannot apply kingdom loot on invalid subject {}.', subject)
            return
        self.operation(kingdom_service, subject, target, resolver)

