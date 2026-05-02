# Decompiled with unpyc3
from __future__ import annotations
from distributor.rollback import ProtocolBufferRollback
from kingdom.kingdom_enums import TaxLevel
from sims.sim_info import SimInfo
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
import services
from distributor.ops import Op
from event_testing.resolver import SingleSimResolver
from kingdom.kingdom_tuning import KingdomTuning, DecreeType, TunableKingdomDecree
from sims4.resources import get_protobuff_for_key
from protocolbuffers import GameplaySaveData_pb2
from distributor.system import Distributor
from protocolbuffers import DistributorOps_pb2
protocol_constants = DistributorOps_pb2.Operation

class KingdomSendAvailableDecreesOp(Op):

    def __init__(self, op):
        super().__init__()
        self.op = op

    def write(self, msg):
        msg.type = protocol_constants.KINGDOM_SEND_AVAILABLE_DECREES
        msg.data = self.op.SerializeToString()

class KingdomDecreesController:

    def __init__(self, kingdom_service):
        self.kingdom_service = kingdom_service
        self._enacted_decrees = {}
        self._tax_levels = {}

    def save(self, kingdom_neighborhood_data:'GameplaySaveData_pb2.KingdomNeighborhoodData'):
        neighborhood_id = kingdom_neighborhood_data.neighborhood_id
        if neighborhood_id not in self._enacted_decrees:
            return
        enacted_decrees = self._enacted_decrees[neighborhood_id]
        for enacted_decrees_id in enacted_decrees:
            with ProtocolBufferRollback(kingdom_neighborhood_data.enacted_decrees) as decree_msg:
                tunable_decree = KingdomTuning.DECREES.get(enacted_decrees_id, None)
                decree_msg.decree_type = enacted_decrees_id
                if tunable_decree:
                    tunable_decree.set_protobuff_message(decree_msg)
        kingdom_neighborhood_data.tax_level = self._tax_levels.get(neighborhood_id, TaxLevel.NONE).value

    def load(self, kingdom_neighborhood_data:'GameplaySaveData_pb2.KingdomNeighborhoodData'):
        neighborhood_id = kingdom_neighborhood_data.neighborhood_id
        self._enacted_decrees[neighborhood_id] = []
        for decree in kingdom_neighborhood_data.enacted_decrees:
            self._enacted_decrees[neighborhood_id].append(DecreeType(decree.decree_type))
        self._tax_levels[neighborhood_id] = TaxLevel(kingdom_neighborhood_data.tax_level)

    def send_available_decrees_message(self, current_neighborhood:'int'):
        distributor_op = DistributorOps_pb2.KingdomSendAvailableDecrees()
        for (decree_type, decree) in KingdomTuning.DECREES.items():
            with ProtocolBufferRollback(distributor_op.decrees) as decree_msg:
                decree_msg.decree_type = decree_type
                decree.set_protobuff_message(decree_msg)
        if current_neighborhood in self._enacted_decrees and self._enacted_decrees[current_neighborhood]:
            distributor_op.enacted_decrees.extend(self._enacted_decrees[current_neighborhood])
        else:
            decrees = [DecreeType.NONE]*KingdomTuning.NUM_DECREES_PER_NEIGHBORHOOD
            distributor_op.enacted_decrees.extend(decrees)
        op = KingdomSendAvailableDecreesOp(distributor_op)
        distributor = Distributor.instance()
        distributor.add_op_with_no_owner(op)

    def set_enacted_decrees(self, sim:'SimInfo', neighborhood_id:'int', enacted_decrees:'str') -> 'None':
        new_decrees = list(map(DecreeType, enacted_decrees.split(',')))
        old_decrees = self._enacted_decrees.get(neighborhood_id, [])
        added_decrees = set(new_decrees) - set(old_decrees)
        removed_decrees = set(old_decrees) - set(new_decrees)
        buffs_to_add = []
        buffs_to_remove = []
        self._enacted_decrees[neighborhood_id] = new_decrees
        for decree_id in added_decrees:
            decree = KingdomTuning.DECREES.get(decree_id, None)
            if decree is not None:
                resolver = SingleSimResolver(sim)
                for loot in decree.on_enact_loots:
                    loot.apply_to_resolver(resolver)
                buffs_to_add.extend(decree.on_enact_region_buffs)
        for decree_id in removed_decrees:
            decree = KingdomTuning.DECREES.get(decree_id, None)
            if decree is not None:
                buffs_to_remove.extend(decree.on_enact_region_buffs)
        if buffs_to_add or buffs_to_remove:
            for sim in services.sim_info_manager().instanced_sims_no_imaginary_friends():
                for buff in buffs_to_add:
                    sim.add_buff(buff)
                for buff in buffs_to_remove:
                    sim.remove_buff_by_type(buff.buff_type)

    def is_decree_enacted(self, neighborhood_id:'int', decree_type:'int') -> 'bool':
        if neighborhood_id not in self._enacted_decrees:
            return False
        return decree_type in self._enacted_decrees[neighborhood_id]

    def set_tax_level(self, neighborhood_id:'int', tax_level:'TaxLevel') -> 'None':
        self._tax_levels[neighborhood_id] = tax_level

    def get_tax_level(self, neighborhood_id:'int') -> 'TaxLevel':
        return self._tax_levels.get(neighborhood_id, TaxLevel.NONE)

    def get_enacted_decrees(self, neighborhood_id:'int') -> 'dict[int, TunableKingdomDecree]':
        enacted_decrees = self._enacted_decrees.get(neighborhood_id, [])
        decrees = {}
        for decree_id in enacted_decrees:
            if decree_id == DecreeType.NONE:
                continue
            decree = KingdomTuning.DECREES.get(decree_id, None)
            decrees[decree_id] = decree
        return decrees

