# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from kingdom.kingdom import _kingdom
    from kingdom.kingdom_tuning import TunableKingdomDecree
from distributor.ops import Op
from distributor.rollback import ProtocolBufferRollback
from kingdom.kingdom_enums import DecreeType
from protocolbuffers import DistributorOps_pb2
try:
    from protocolbuffers import Kingdom_pb2
    KingdomProtoClass = Kingdom_pb2
except ImportError:
    from protocolbuffers import GameplaySaveData_pb2
    KingdomProtoClass = GameplaySaveData_pb2
from sims4.resources import get_protobuff_for_key
from kingdom.kingdom import _kingdom

class KingdomUpdateOp(Op):

    def __init__(self, kingdom_neighborhoods:'list[_kingdom.KingdomNeighborhood]', sims_career_levels:'dict[int, int]', enacted_decrees:'dict[int, dict[int, TunableKingdomDecree]]', tax_levels:'dict[int, int]', kingdom_titles:'dict[int, KingdomProtoClass.KingdomUpdatedTitles]', affected_sim_ids:'Optional[set[int]]'=None):
        super().__init__()
        try:
            op = KingdomProtoClass.KingdomUpdate()
            for kingdom_neighborhood in kingdom_neighborhoods:
                with ProtocolBufferRollback(op.neighborhoods) as kingdom_neighborhood_msg:
                    kingdom_neighborhood_msg.neighborhood_id = kingdom_neighborhood.neighborhood_id
                    for (sim_id, kingdom_sim) in kingdom_neighborhood.sims.items():
                        with ProtocolBufferRollback(kingdom_neighborhood_msg.sims) as sim_msg:
                            sim_msg.sim_id = sim_id
                            sim_msg.level = kingdom_sim.level
                            sim_msg.priority = kingdom_sim.priority
                    for (decree_type, decree) in enacted_decrees[kingdom_neighborhood.neighborhood_id].items():
                        if decree_type == DecreeType.NONE:
                            continue
                        with ProtocolBufferRollback(kingdom_neighborhood_msg.enacted_decrees) as decree_msg:
                            decree_msg.decree_type = decree_type
                            decree.set_protobuff_message(decree_msg)
                    if kingdom_neighborhood.neighborhood_id in kingdom_titles:
                        kingdom_neighborhood_msg.titles.extend(kingdom_titles[kingdom_neighborhood.neighborhood_id])
                    kingdom_neighborhood_msg.tax_level = tax_levels[kingdom_neighborhood.neighborhood_id].value
            for (sim_id, career_level) in sims_career_levels.items():
                with ProtocolBufferRollback(op.sim_career_levels) as sim_career_msg:
                    sim_career_msg.sim_id = sim_id
                    sim_career_msg.level = career_level
            if affected_sim_ids is not None and hasattr(op, 'affected_sim_ids'):
                op.affected_sim_ids.extend(affected_sim_ids)
            self.op = op
        except Exception as e:
            for kingdom_neighborhood in kingdom_neighborhoods:
                op = KingdomProtoClass.KingdomNeighborhoodData()
                op.neighborhood_id = kingdom_neighborhood.neighborhood_id
                for (sim_id, kingdom_sim) in kingdom_neighborhood.sims.items():
                    with ProtocolBufferRollback(op.sims) as sim_msg:
                        sim_msg.sim_id = sim_id
                        sim_msg.level = kingdom_sim.level
                        sim_msg.priority = kingdom_sim.priority
                for (decree_type, decree) in enacted_decrees[kingdom_neighborhood.neighborhood_id].items():
                    if decree_type == DecreeType.NONE:
                        continue
                    with ProtocolBufferRollback(op.enacted_decrees) as decree_msg:
                        decree_msg.decree_type = decree_type
                        decree.set_protobuff_message(decree_msg)
                op.tax_level = tax_levels[kingdom_neighborhood.neighborhood_id].value
                break
            self.op = op

    def write(self, msg):
        self.serialize_op(msg, self.op, DistributorOps_pb2.Operation.KINGDOM_UPDATE)

class KingdomRequestDefaultPronounsOp(Op):

    def __init__(self):
        super().__init__()
        self.op = KingdomProtoClass.KingdomRequestDefaultPronouns()

    def write(self, msg):
        self.serialize_op(msg, self.op, DistributorOps_pb2.Operation.KINGDOM_REQUEST_DEFAULT_PRONOUNS)

