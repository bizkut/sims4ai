# Decompiled with unpyc3
from __future__ import annotations
import enum
import persistence_error_types
import services
import sims4.log
from dataclasses import dataclass
from distributor.ops import SendUIMessage
from distributor.rollback import ProtocolBufferRollback
from distributor.system import Distributor
from event_testing.resolver import SingleSimResolver, DoubleSimResolver
from family_tree.family_tree_data_structures import FamilyTreeNode, FamilyTreeEdge
from family_tree.family_tree_enums import FamilyRelationBitFlags
from family_tree.family_tree_forgery_tuning import FamilyTreeForgeryTunables
from family_tree.family_tree_service import FamilyTreeTypeMap
from interactions import ParticipantType
from protocolbuffers import GameplaySaveData_pb2
from relationships.global_relationship_tuning import RelationshipGlobalTuning
from relationships.relationship_bit import RelationshipBit
from relationships.relationship_enums import RelationshipType, FamilyMatrixType
from relationships.relationship_track import RelationshipTrack
from services import sim_info_manager
from sims.sim_info_types import Age
from sims4 import protocol_buffer_utils
from sims4.common import Pack
from sims4.service_manager import Service
from sims4.utils import classproperty
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from relationships.relationship_service import RelationshipService
    from sims.secrets.sim_secrets_service import SimSecretsService
    from sims.secrets.tunable_sim_secret import SimSecret
    from relationships.relationship_tracker import RelationshipTracker
    from family_tree.family_tree_service import FamilyTreeService
logger = sims4.log.Logger('Family TreeForgery Service', default_owner='rdiasrenno')

@dataclass
class FamilyTreeForgeryData:
    __annotations__['forger_sim_id'] = 'int'
    __annotations__['_forgery_aware_sim_ids'] = 'List[int]'

    @dataclass
    class FamilyTreeForgeryConnection:
        __annotations__['parent_sim_id'] = 'int'
        __annotations__['child_sim_id'] = 'int'

        def __init__(self, child_sim_id, parent_sim_id):
            self.parent_sim_id = parent_sim_id
            self.child_sim_id = child_sim_id

    __annotations__['forged_connections'] = 'List[FamilyTreeForgeryConnection]'
    __annotations__['secret_parent_id'] = 'Optional[int]'
    __annotations__['secret_children_ids'] = 'List[int]'

    def __init__(self):
        self.secret_parent_id = None
        self.forged_connections = []
        self._forgery_aware_sim_ids = []
        self.secret_children_ids = []

    def set_from_proto(self, proto_data:'GameplaySaveData_pb2.FamilyTreeForgery') -> 'FamilyTreeForgeryData':
        self.forger_sim_id = proto_data.forger_sim_id
        self.forged_connections = []
        self._forgery_aware_sim_ids = []
        if proto_data.forgery_aware_sim_ids is not None:
            for pb_secret_aware_sim_id in proto_data.forgery_aware_sim_ids:
                self._forgery_aware_sim_ids.append(pb_secret_aware_sim_id)
        if proto_data.forged_connections is not None:
            for pb_forged_connection in proto_data.forged_connections:
                forgery_connection = self.FamilyTreeForgeryConnection(pb_forged_connection.child_sim_id, pb_forged_connection.parent_sim_id)
                self.forged_connections.append(forgery_connection)
        if proto_data.HasField('secret_parent_id') and proto_data.secret_children_ids is not None:
            self.secret_parent_id = proto_data.secret_parent_id
            if proto_data.secret_children_ids is not None:
                self.secret_children_ids = []
                for pb_secret_child_id in proto_data.secret_children_ids:
                    self.secret_children_ids.append(pb_secret_child_id)
        return self

    def get_as_proto(self) -> 'GameplaySaveData_pb2.FamilyTreeForgery':
        pb_data = GameplaySaveData_pb2.FamilyTreeForgery()
        pb_data.forger_sim_id = self.forger_sim_id
        if self._forgery_aware_sim_ids is not None and self._forgery_aware_sim_ids:
            pb_data.forgery_aware_sim_ids.extend(self._forgery_aware_sim_ids)
        for forged_connection in self.forged_connections:
            with ProtocolBufferRollback(pb_data.forged_connections) as pb_forged_connection:
                pb_forged_connection.parent_sim_id = forged_connection.parent_sim_id
                pb_forged_connection.child_sim_id = forged_connection.child_sim_id
        if self.has_secret_child_data():
            pb_data.secret_parent_id = self.secret_parent_id
            pb_data.secret_children_ids.extend(self.secret_children_ids)
        return pb_data

    def add_forged_connection(self, sim_id, forged_parent_id):
        self.forged_connections.append(FamilyTreeForgeryData.FamilyTreeForgeryConnection(sim_id, forged_parent_id))

    def secret_child_forged_parent_id(self) -> 'Optional[int]':
        if not (self.has_secret_child_data() and self.forged_connections):
            return
        return self.forged_connections[0].parent_sim_id

    def sim_id_is_aware(self, sim_id) -> 'bool':
        return sim_id is not None and sim_id in [self.forger_sim_id, self.secret_parent_id] or sim_id in self._forgery_aware_sim_ids

    def add_sim_id_aware(self, sim_id):
        self._forgery_aware_sim_ids.append(sim_id)

    def has_secret_child_data(self) -> 'bool':
        return self.secret_children_ids is not None and self.secret_children_ids

    def has_secret_parent(self) -> 'bool':
        return self.secret_parent_id != self.forger_sim_id

@dataclass
class SecretChildPregnancyData:
    __annotations__['pregnancy_parent_id'] = 'int'
    __annotations__['pregnancy_partner_id'] = 'Optional[int]'
    __annotations__['partner_sim_id'] = 'Optional[int]'
    __annotations__['parent_partner_relbit_id'] = 'Optional[int]'

class FamilyTreeForgeryService(Service):

    def __init__(self) -> 'None':
        super().__init__()
        self._forgeries = []
        self._incest_ancestry_range = []

    @classproperty
    def save_error_code(cls):
        return persistence_error_types.ErrorCodes.SERVICE_SAVE_FAILED_FAMILY_TREE_SERVICE

    @classproperty
    def required_packs(cls):
        return (Pack.EP21,)

    def save(self, save_slot_data=None, **kwargs):
        if not hasattr(save_slot_data.gameplay_data, 'family_tree_forgery_service'):
            return
        pb_data = save_slot_data.gameplay_data.family_tree_forgery_service
        pb_data.Clear()
        pb_forgeries = []
        for forgery in self._forgeries:
            pb_forgeries.append(forgery.get_as_proto())
        pb_data.forgeries.extend(pb_forgeries)

    def load(self, **_):
        save_slot_data = services.get_persistence_service().get_save_slot_proto_buff()
        if not protocol_buffer_utils.has_field(save_slot_data.gameplay_data, 'family_tree_forgery_service'):
            return
        self._forgeries = []
        pb_data = save_slot_data.gameplay_data.family_tree_forgery_service
        for pb_forgery in pb_data.forgeries:
            new_forgery = FamilyTreeForgeryData()
            new_forgery.set_from_proto(pb_forgery)
            self._forgeries.append(new_forgery)

    def get_possible_forgery_paths(self, origin_sim_id:'int', relation:'RelationshipType', target_sim_id:'int') -> 'Optional[List[List[Tuple[int, bool]]]]':
        ft_service = services.family_tree_service()
        relation_ancestry = ft_service.type_map.get_by_relationship_type(relation).matrix_tuple
        is_relation_in_close_family = relation_ancestry[2] == True
        if relation_ancestry is None and is_relation_in_close_family:
            return
        ancestry_path = self.get_ancestry_type_path(relation_ancestry)
        out_paths_origin_to_target = []
        self._get_all_paths_for_ancestry(origin_sim_id, True, ancestry_path, out_paths_origin_to_target)
        out_paths_target_to_origin = []
        self._get_all_paths_for_ancestry(target_sim_id, False, ancestry_path, out_paths_target_to_origin)
        possible_paths = []
        for path_origin_to_target in out_paths_origin_to_target:
            for path_target_to_origin in out_paths_target_to_origin:
                possible_path = []
                was_prev_sim_from_origin = False
                path_item_i = 0
                while path_item_i < len(ancestry_path) and possible_path is not None:
                    from_origin_item = path_origin_to_target[path_item_i]
                    from_target_item = path_target_to_origin[path_item_i]
                    going_up_the_ancestry = ancestry_path[path_item_i][1] == 0
                    if from_origin_item is not None and from_target_item is not None or from_origin_item is None and from_target_item is None:
                        possible_path = None
                    else:
                        is_forged_connection = False
                        if from_origin_item is not None:
                            next_sim_id = from_origin_item
                            if path_item_i > 0:
                                is_forged_connection = not was_prev_sim_from_origin
                        else:
                            next_sim_id = from_target_item
                            if path_item_i > 0:
                                is_forged_connection = was_prev_sim_from_origin
                        age_compatible = True
                        if path_item_i > 0:
                            prev_sim_id = possible_path[path_item_i - 1][0]
                            if going_up_the_ancestry:
                                age_compatible = self.old_enough_to_be_parent(next_sim_id, prev_sim_id)
                            else:
                                age_compatible = self.old_enough_to_be_parent(prev_sim_id, next_sim_id)
                        if not age_compatible:
                            possible_path = None
                        else:
                            has_any_forgery = self.does_sim_have_forged_edges(next_sim_id)
                            if has_any_forgery:
                                possible_path = None
                            elif path_item_i > 0 and is_forged_connection and not self._test_potential_forged_incest(prev_sim_id, next_sim_id):
                                possible_path = None
                            else:
                                was_prev_sim_from_origin = from_origin_item is not None
                                possible_path.append((next_sim_id, is_forged_connection))
                                path_item_i += 1
                    path_item_i += 1
                if possible_path is not None:
                    possible_paths.append(possible_path)
        return possible_paths

    def does_sim_have_forged_edges(self, sim_id:'int') -> 'bool':
        ft_service = services.family_tree_service()
        for checked_edge in ft_service.family_tree_graph.get_neighbor_edges_gen(sim_id):
            if checked_edge.has_any_relation_of([FamilyRelationBitFlags.FORGED, FamilyRelationBitFlags.SECRET_CHILD, FamilyRelationBitFlags.SECRET_PARENT]):
                return True
        return False

    def get_ancestry_type_path(self, relation_ancestry:'Tuple[int, int, FamilyMatrixType]') -> 'List[Tuple[int, int]]':
        result = []
        ancestry_path_i = 0
        ancestry_path_j = 0
        while ancestry_path_i <= relation_ancestry[0] and ancestry_path_j <= relation_ancestry[1]:
            result.append((ancestry_path_i, ancestry_path_j))
            going_up = ancestry_path_i < relation_ancestry[0]
            if going_up:
                ancestry_path_i += 1
            else:
                ancestry_path_j += 1
        return result

    def _get_all_paths_for_ancestry(self, sim_id:'int', from_origin_to_target:'bool', ancestry_path:'List[Tuple[int, int]]', out_all_paths:'List[List[int]]', current_ancestry_path_step:'int'=None, current_path:'List[int]'=None, current_sim_id:'int'=None) -> 'List[List[int]]':
        ft_service = services.family_tree_service()
        if current_ancestry_path_step is None:
            current_sim_id = sim_id
            if from_origin_to_target:
                current_ancestry_path_step = 0
            else:
                current_ancestry_path_step = len(ancestry_path) - 1
            current_path = [current_sim_id]
        elif from_origin_to_target:
            current_path = current_path + [current_sim_id]
        else:
            current_path = [current_sim_id] + current_path
        if from_origin_to_target and current_ancestry_path_step == len(ancestry_path) - 1 or not from_origin_to_target and current_ancestry_path_step == 0:
            can_add_path = True
            if from_origin_to_target:
                if current_path[len(current_path) - 1] is not None:
                    can_add_path = False
            elif current_path[0] is not None:
                can_add_path = False
            if can_add_path:
                out_all_paths.append(current_path)
        else:
            current_ancestry = ancestry_path[current_ancestry_path_step]
            destination_ancestry = ancestry_path[len(ancestry_path) - 1 if from_origin_to_target else 0]
            if from_origin_to_target and current_ancestry[0] < destination_ancestry[0] or not from_origin_to_target and current_ancestry[1] > 0:
                parent_sim_ids = []
                if current_sim_id is not None:
                    for parent_sim_id in ft_service.get_relation_sim_ids_gen(current_sim_id, [RelationshipType.PARENT]):
                        parent_sim_ids.append(parent_sim_id)
                if len(parent_sim_ids) in (0, 1):
                    parent_sim_ids.append(None)
                for parent_sim_id in parent_sim_ids:
                    self._get_all_paths_for_ancestry(sim_id, from_origin_to_target, ancestry_path, out_all_paths, current_ancestry_path_step + (1 if from_origin_to_target else -1), current_path, parent_sim_id)
            elif from_origin_to_target and current_ancestry[1] < destination_ancestry[1] or not from_origin_to_target:
                if current_ancestry[0] > 0:
                    children_sim_ids = []
                    if current_sim_id is not None:
                        for child_sim_id in ft_service.get_relation_sim_ids_gen(current_sim_id, [RelationshipType.DESCENDANT]):
                            if child_sim_id not in current_path:
                                children_sim_ids.append(child_sim_id)
                    children_sim_ids.append(None)
                    for child_sim_id in children_sim_ids:
                        self._get_all_paths_for_ancestry(sim_id, from_origin_to_target, ancestry_path, out_all_paths, current_ancestry_path_step + (1 if from_origin_to_target else -1), current_path, child_sim_id)

    @property
    def incest_ancestry_range(self) -> 'List[RelationshipType]':
        if self._incest_ancestry_range is None or not self._incest_ancestry_range:
            ft_service = services.family_tree_service()
            self._incest_ancestry_range = []
            ancestry_range_i = 0
            incest_threshold = ft_service.COMMON_ANCESTRY_DISTANCE_INCEST_THRESHOLD
            while ancestry_range_i <= incest_threshold:
                ancestry_range_j = 0
                while ancestry_range_i + ancestry_range_j <= incest_threshold:
                    map_item = ft_service.type_map.get_by_matrix_tuple((ancestry_range_i, ancestry_range_j, FamilyMatrixType.CLOSE))
                    if map_item is not None:
                        self._incest_ancestry_range.append(map_item.relationship_type)
                    ancestry_range_j += 1
                ancestry_range_i += 1
        return self._incest_ancestry_range

    def _test_potential_forged_incest(self, sim_a_id:'int', sim_b_id:'int') -> 'bool':
        rel_service = services.relationship_service()
        for sim_a_family_member_id in self._get_incest_range_sims_gen(sim_a_id):
            for sim_b_family_member_id in self._get_incest_range_sims_gen(sim_b_id):
                romance = rel_service.get_relationship_score(sim_a_family_member_id, sim_b_family_member_id, RelationshipTrack.ROMANCE_TRACK)
                if romance > 0:
                    return False
        return True

    def _get_incest_range_sims_gen(self, sim_id:'int') -> 'Generator[int, None, None]':
        yield sim_id
        ft_service = services.family_tree_service()
        yield from ft_service.get_relation_sim_ids_gen(sim_id, self.incest_ancestry_range)

    def forge_connection(self, forger_sim:'SimInfo', relation_type:'RelationshipType', path_ids:'list[int]') -> 'None':
        ft_service = services.family_tree_service()
        map_item = ft_service.type_map.get_by_relationship_type(relation_type)
        ancestry_map = self.get_ancestry_type_path(map_item.matrix_tuple)
        forgery_data = FamilyTreeForgeryData()
        forgery_data.forger_sim_id = forger_sim.sim_id
        forgery_data.forged_connections = []
        i = -1
        involved_sim_infos = []
        for ancestry in ancestry_map:
            i += 1
            if i < len(ancestry_map) - 1:
                i_sim_id = path_ids[i]
                next_sim_id = path_ids[i + 1]
                next_ancestry = ancestry_map[i + 1]
                going_up = next_ancestry[1] == ancestry[1]
                if going_up:
                    relation_to_next = RelationshipType.PARENT
                    relation_flag_to_next = FamilyRelationBitFlags.PARENT
                else:
                    relation_to_next = RelationshipType.DESCENDANT
                    relation_flag_to_next = FamilyRelationBitFlags.CHILD
                involved_sim = sim_info_manager().get(i_sim_id)
                if involved_sim is not None:
                    involved_sim_infos.append(involved_sim)
                if next_sim_id not in ft_service.get_family_relation_sim_ids(i_sim_id, relation_to_next):
                    ui_focus_sim_id = i_sim_id
                    ft_service.set_family_relation(next_sim_id, i_sim_id, relation_flag_to_next, bidirectional=True)
                    self.add_or_remove_forged_relation(next_sim_id, i_sim_id, True)
                    if going_up:
                        forgery_data.add_forged_connection(i_sim_id, next_sim_id)
                    else:
                        forgery_data.add_forged_connection(next_sim_id, i_sim_id)
        ft_service.set_genealogy_bits(involved_sim_infos)
        self._forgeries.append(forgery_data)
        if FamilyTreeForgeryTunables.LOOT_ON_FORGERY_COMPLETE is not None:
            forger_loot_resolver = SingleSimResolver(forger_sim)
            for loot in FamilyTreeForgeryTunables.LOOT_ON_FORGERY_COMPLETE:
                loot.apply_to_resolver(forger_loot_resolver)
        op = SendUIMessage('HideFamilyTreeForgery')
        Distributor.instance().add_op_with_no_owner(op)
        ft_service.show_family_tree(ui_focus_sim_id, forger_sim.sim_id)

    @staticmethod
    def old_enough_to_be_parent(older_sim_id:'int', younger_sim_id:'int') -> 'bool':
        older_sim = sim_info_manager().get(older_sim_id)
        younger_sim = sim_info_manager().get(younger_sim_id)
        ft_service = services.family_tree_service()
        if older_sim is None:
            return ft_service.family_tree_graph.get_node(older_sim_id) is not None
        if older_sim.age in [Age.TEEN, Age.CHILD, Age.TODDLER, Age.BABY, Age.INFANT]:
            return False
        if younger_sim is None:
            return older_sim.age == Age.ELDER
        return older_sim.age == Age.ELDER and younger_sim.age == Age.ELDER or older_sim.age > younger_sim.age

    @staticmethod
    def get_secret_for_forgery(forgery:'FamilyTreeForgeryData') -> 'Optional[SimSecret]':
        secrets_service = services.sim_secrets_service()
        tuned_forgery_secret = FamilyTreeForgeryTunables.FORGERY_SECRET
        complicit_sims = {forgery.forger_sim_id}
        if forgery.has_secret_child_data():
            tuned_forgery_secret = FamilyTreeForgeryTunables.SECRET_CHILD_SECRET
            complicit_sims = {forgery.forger_sim_id, forgery.secret_parent_id}
        return secrets_service.get_sim_secret_by_type(complicit_sims, tuned_forgery_secret.guid64, use_original_complicit_sims=True)

    def get_forgery_for_secret(self, secret:'SimSecret') -> 'Optional[FamilyTreeForgeryData]':
        complicit_sims = list(secret.original_complicit_sims)
        forgery = self.get_forgery_for_forger(complicit_sims[0], complicit_sims[1])
        if forgery is None:
            forgery = self.get_forgery_for_forger(complicit_sims[1], complicit_sims[0])
        return forgery

    def get_forgery_for_forger(self, forger_sim_id:'int', secret_child_secret_parent_id:'Optional[int]'=None) -> 'Optional[FamilyTreeForgeryData]':
        for checked_forgery in self._forgeries:
            if checked_forgery.forger_sim_id == forger_sim_id:
                if secret_child_secret_parent_id is not None:
                    if checked_forgery.has_secret_child_data() and secret_child_secret_parent_id == checked_forgery.secret_parent_id:
                        return checked_forgery
                        return checked_forgery
                else:
                    return checked_forgery

    def forgeries_in_sims_edges_gen(self, target_sim_id:'int', include_standard_forgeries:'bool'=True, include_secret_child:'bool'=True) -> 'Generator[FamilyTreeForgeryData]':
        ft_service = services.family_tree_service()
        found_forgeries = []
        for family_node in ft_service.family_tree_graph.traverse_gen(target_sim_id):
            for checked_edge in ft_service.family_tree_graph.get_neighbor_edges_gen(family_node.sim_id):
                is_edge_secret_parent = checked_edge.has_relation(FamilyRelationBitFlags.SECRET_PARENT)
                is_edge_secret_child = checked_edge.has_relation(FamilyRelationBitFlags.SECRET_CHILD)
                is_edge_standard_forgery = checked_edge.has_relation(FamilyRelationBitFlags.FORGED)
                if not include_standard_forgeries or (is_edge_standard_forgery or is_edge_secret_parent) or include_secret_child and is_edge_secret_child:
                    checked_forgery = self._get_forgery_for_edge(checked_edge)
                    if checked_forgery not in found_forgeries:
                        found_forgeries.append(checked_forgery)
                        yield checked_forgery

    def _get_forgery_for_edge(self, edge:'FamilyTreeEdge', check_secret_children:'bool'=True) -> 'Optional[FamilyTreeForgeryData]':
        is_edge_secret_parent = edge.has_relation(FamilyRelationBitFlags.SECRET_PARENT)
        is_edge_secret_child = edge.has_relation(FamilyRelationBitFlags.SECRET_CHILD)
        is_edge_standard_forgery = edge.has_relation(FamilyRelationBitFlags.FORGED)
        for checked_forgery in self._forgeries:
            if is_edge_standard_forgery:
                for checked_connection in checked_forgery.forged_connections:
                    if edge.source_sim_id in [checked_connection.parent_sim_id, checked_connection.child_sim_id]:
                        return checked_forgery
            elif check_secret_children and checked_forgery.has_secret_child_data() and checked_forgery.has_secret_parent():
                secret_parent_id = checked_forgery.secret_parent_id
                for checked_children_id in checked_forgery.secret_children_ids:
                    if not (is_edge_secret_parent and edge.source_sim_id == checked_children_id) or edge.target_sim_id == secret_parent_id or is_edge_secret_child and edge.source_sim_id == secret_parent_id and edge.target_sim_id == checked_children_id:
                        return checked_forgery

    def forgeries_for_affected_sim_gen(self, affected_sim_id:'int', include_standard_forgeries:'bool'=True, include_secret_child:'bool'=True) -> 'Generator[FamilyTreeForgeryData]':
        for checked_forgery in self._forgeries:
            for checked_connection in checked_forgery.forged_connections:
                if affected_sim_id in [checked_connection.parent_sim_id, checked_connection.child_sim_id]:
                    yield checked_forgery
            if not include_standard_forgeries or include_secret_child and checked_forgery.has_secret_child_data():
                if checked_forgery.has_secret_parent() and checked_forgery.secret_parent_id == affected_sim_id:
                    yield checked_forgery
                for checked_children_id in checked_forgery.secret_children_ids:
                    if affected_sim_id == checked_children_id:
                        yield checked_forgery

    def get_adjacent_forged_sim_id(self, subject_sim_id:'int', affected_sim_id:'int') -> 'Tuple[Optional[int], bool]':
        if subject_sim_id is not None and affected_sim_id is not None:
            for forgery_data in self.forgeries_for_affected_sim_gen(affected_sim_id, include_secret_child=False):
                if forgery_data is not None and forgery_data.sim_id_is_aware(subject_sim_id):
                    connection = forgery_data.forged_connections[0]
                    if connection.child_sim_id == affected_sim_id:
                        return (connection.parent_sim_id, False)
                    return (connection.child_sim_id, True)
                break
        return (None, False)

    def is_forged_edge_known_by_sim(self, sim_id:'int', edge:'FamilyTreeEdge') -> 'bool':
        forgery_data = self._get_forgery_for_edge(edge, False)
        if forgery_data is not None:
            return forgery_data.sim_id_is_aware(sim_id)
        return False

    def get_known_secret_children_data_for_sim_id(self, subject_sim_id:'int', target_sim_id:'int') -> 'Tuple[Optional[Set[int]], Optional[Set[int]], Optional[Set[int]]]':
        if subject_sim_id is None or target_sim_id is None:
            return (None, None, None)
        secret_children_ids = []
        secret_parents_ids = []
        forged_connection_ids = []
        for forgery_data in self.forgeries_for_affected_sim_gen(target_sim_id, include_standard_forgeries=False):
            if not forgery_data.sim_id_is_aware(subject_sim_id):
                continue
            if target_sim_id in forgery_data.secret_children_ids:
                if forgery_data.has_secret_parent():
                    secret_parents_ids.append(forgery_data.secret_parent_id)
                forged_parent = forgery_data.secret_child_forged_parent_id()
                if forged_parent is not None:
                    forged_connection_ids.append(forged_parent)
                    if forgery_data.has_secret_parent() and target_sim_id == forgery_data.secret_parent_id:
                        secret_children_ids.extend(forgery_data.secret_children_ids)
                    else:
                        return (None, None, None)
            elif forgery_data.has_secret_parent() and target_sim_id == forgery_data.secret_parent_id:
                secret_children_ids.extend(forgery_data.secret_children_ids)
            else:
                return (None, None, None)
        return (set(secret_children_ids), set(secret_parents_ids), None if not forged_connection_ids else set(forged_connection_ids))

    def remove_forgery(self, forgery_to_remove:'FamilyTreeForgeryData') -> 'None':
        ft_service = services.family_tree_service()
        involved_sim_infos = []
        for forged_connection in forgery_to_remove.forged_connections:
            self.add_or_remove_forged_relation(forged_connection.child_sim_id, forged_connection.parent_sim_id, False)
            child_sim_info = sim_info_manager().get(forged_connection.child_sim_id)
            if child_sim_info is not None and child_sim_info not in involved_sim_infos:
                involved_sim_infos.append(child_sim_info)
            forged_parent_sim_info = sim_info_manager().get(forged_connection.parent_sim_id)
            if forged_parent_sim_info is not None and forged_parent_sim_info not in involved_sim_infos:
                involved_sim_infos.append(forged_parent_sim_info)
        if forgery_to_remove.has_secret_child_data():
            secret_parent_id = forgery_to_remove.secret_parent_id
            if forgery_to_remove.has_secret_parent():
                for secret_child_id in forgery_to_remove.secret_children_ids:
                    self.add_or_remove_secret_child_relation(secret_child_id, secret_parent_id, adding_relation=False)
                    parent_sim = sim_info_manager().get(secret_parent_id)
                    if parent_sim is not None and parent_sim not in involved_sim_infos:
                        involved_sim_infos.append(parent_sim)
                    child_sim = sim_info_manager().get(secret_child_id)
                    if child_sim is not None and child_sim not in involved_sim_infos:
                        involved_sim_infos.append(child_sim)
        ft_service.set_genealogy_bits(involved_sim_infos)
        self._forgeries.remove(forgery_to_remove)

    def get_pregnancy_secret_child_data(self, pregnant_sim:'SimInfo', pregnancy_partner_id:'Optional[int]'=None) -> 'Optional[SecretChildPregnancyData]':
        if pregnancy_partner_id is None:
            return
        for s in pregnant_sim.significant_other_sim_info_gen():
            pregnant_sim_so = s
            has_secret_child = True
            if pregnant_sim_so.sim_id == pregnancy_partner_id:
                has_secret_child = False
            else:
                resolver = SingleSimResolver(pregnant_sim)
                generation_test = FamilyTreeForgeryTunables.SECRET_CHILD_GENERATION_TEST
                if generation_test is not None and generation_test:
                    if not generation_test.run_tests(resolver):
                        has_secret_child = False
            rel_service = services.relationship_service()
            relbit = rel_service.get_significant_other_relbit(pregnant_sim.sim_id, pregnant_sim_so.id)
            return SecretChildPregnancyData(pregnant_sim.sim_id, pregnancy_partner_id if has_secret_child else None, pregnant_sim_so.sim_id, relbit.guid64)
        if pregnancy_partner_id is not None:
            pregnancy_partner_sim = sim_info_manager().get(pregnancy_partner_id)
            if pregnancy_partner_sim is None:
                return
            for s in pregnancy_partner_sim.significant_other_sim_info_gen():
                partner_sim_so = s
                has_secret_child = True
                if partner_sim_so.sim_id == pregnancy_partner_id:
                    continue
                resolver = SingleSimResolver(pregnant_sim)
                generation_test = FamilyTreeForgeryTunables.SECRET_CHILD_GENERATION_TEST
                if generation_test is not None and generation_test:
                    if not generation_test.run_tests(resolver):
                        has_secret_child = False
                return SecretChildPregnancyData(pregnant_sim.sim_id, pregnancy_partner_id if has_secret_child else None, 0, 0)

    def fixup_secret_child_birth(self, child:'SimInfo', pregnant_sim:'SimInfo', bio_partner_sim:'SimInfo', chosen_partner_parent:'SimInfo'):
        if chosen_partner_parent is None or chosen_partner_parent.sim_id != bio_partner_sim.sim_id:
            chosen_partner_parent_id = chosen_partner_parent.sim_id if chosen_partner_parent is not None else None
            self.apply_secret_child_forgery(child.sim_id, pregnant_sim.sim_id, bio_partner_sim.sim_id, chosen_partner_parent_id)
            forger_loot_resolver = DoubleSimResolver(pregnant_sim, bio_partner_sim)
            for loot in FamilyTreeForgeryTunables.LOOT_ON_SECRET_CHILD_FORGED:
                loot.apply_to_resolver(forger_loot_resolver)
        else:
            forger_loot_resolver = DoubleSimResolver(pregnant_sim, bio_partner_sim)
            forger_loot_resolver.set_additional_participant(ParticipantType.PregnancyPartnerActor, bio_partner_sim)
            for loot in FamilyTreeForgeryTunables.LOOT_ON_SECRET_CHILD_TRUTH:
                loot.apply_to_resolver(forger_loot_resolver)

    def apply_secret_child_forgery(self, child_id:'int', pregnant_sim_id:'int', bio_partner_sim_id:'Optional[int]'=None, chosen_partner_parent_id:'Optional[int]'=None):
        forgery_data = self.get_forgery_for_forger(pregnant_sim_id, secret_child_secret_parent_id=bio_partner_sim_id)
        if forgery_data is None:
            forgery_data = FamilyTreeForgeryData()
            self._forgeries.append(forgery_data)
        forgery_data.forger_sim_id = pregnant_sim_id
        forgery_data.secret_parent_id = bio_partner_sim_id if bio_partner_sim_id is not None else pregnant_sim_id
        if chosen_partner_parent_id is not None:
            self.add_or_remove_forged_relation(child_id, chosen_partner_parent_id, True)
            forgery_data.add_forged_connection(child_id, chosen_partner_parent_id)
        if bio_partner_sim_id is not None:
            self.add_or_remove_secret_child_relation(child_id, bio_partner_sim_id, True)
        forgery_data.secret_children_ids.append(child_id)

    def add_or_remove_forged_relation(self, sim_a_id:'int', sim_b_id:'int', adding_relation:'bool') -> 'None':
        ft_service = services.family_tree_service()
        if adding_relation:
            ft_service.set_family_relation(sim_a_id, sim_b_id, FamilyRelationBitFlags.FORGED, bidirectional=True)
        else:
            ft_service.clear_family_relations_between(sim_a_id, sim_b_id)
            ft_service.clear_family_relations_between(sim_b_id, sim_a_id)

    def add_or_remove_secret_child_relation(self, child_sim_id:'int', parent_sim_id:'int', adding_relation:'bool') -> 'None':
        ft_service = services.family_tree_service()
        child_sim = sim_info_manager().get(child_sim_id)
        child_sim_rel_tracker = child_sim.relationship_tracker if child_sim is not None else None
        parent_sim = sim_info_manager().get(parent_sim_id)
        parent_sim_rel_tracker = parent_sim.relationship_tracker if parent_sim is not None else None
        if adding_relation:
            ft_service.set_family_relation(child_sim_id, parent_sim_id, FamilyRelationBitFlags.SECRET_PARENT)
            ft_service.set_family_relation(parent_sim_id, child_sim_id, FamilyRelationBitFlags.SECRET_CHILD)
            if child_sim_rel_tracker is not None:
                child_sim_rel_tracker.add_relationship_bit(parent_sim_id, FamilyTreeForgeryTunables.RELBIT_SECRET_PARENT, allow_readdition=False)
            if parent_sim_rel_tracker is not None:
                parent_sim_rel_tracker.add_relationship_bit(child_sim_id, FamilyTreeForgeryTunables.RELBIT_SECRET_CHILD, allow_readdition=False)
        else:
            ft_service.clear_family_relations_between(parent_sim_id, child_sim_id)
            ft_service.clear_family_relations_between(child_sim_id, parent_sim_id)
            if child_sim_rel_tracker is not None:
                child_sim_rel_tracker.remove_relationship_bit(parent_sim_id, FamilyTreeForgeryTunables.RELBIT_SECRET_PARENT)
            if parent_sim_rel_tracker is not None:
                parent_sim_rel_tracker.remove_relationship_bit(child_sim_id, FamilyTreeForgeryTunables.RELBIT_SECRET_CHILD)
            if child_sim is not None and parent_sim is not None:
                child_sim.add_parent(parent_sim)
            else:
                ft_service.set_family_relation(parent_sim_id, child_sim_id, FamilyRelationBitFlags.PARENT)
                ft_service.set_family_relation(child_sim_id, parent_sim_id, FamilyRelationBitFlags.CHILD)

    def apply_premade_secret_children_fixup(self):
        ft_service = services.family_tree_service()
        for family_relation in FamilyTreeForgeryTunables.PREMADE_SECRET_CHILDREN:
            pregnant_sim_id = ft_service.get_sim_id_by_template(family_relation.pregnant_sim)
            child_sim_id = ft_service.get_sim_id_by_template(family_relation.child_sim)
            secret_parent_sim_id = ft_service.get_sim_id_by_template(family_relation.secret_parent_sim)
            if not pregnant_sim_id is None and not child_sim_id is None:
                if secret_parent_sim_id is None:
                    continue
                spouse_sim_id = ft_service.get_sim_id_by_template(family_relation.forged_spouse_sim)
                existing_forgery_data = self.get_forgery_for_forger(pregnant_sim_id, secret_parent_sim_id)
                if existing_forgery_data is not None and child_sim_id in existing_forgery_data.secret_children_ids:
                    continue
                if spouse_sim_id is not None and child_sim_id not in ft_service.get_family_relation_sim_ids(spouse_sim_id, RelationshipType.DESCENDANT):
                    continue
                if secret_parent_sim_id != pregnant_sim_id and child_sim_id not in ft_service.get_family_relation_sim_ids(secret_parent_sim_id, RelationshipType.SECRET_CHILD):
                    continue
                self.apply_secret_child_forgery(child_sim_id, pregnant_sim_id, secret_parent_sim_id, spouse_sim_id)

class SecretChildChosenPartnerParentOption(enum.Int):
    NONE = 0
    OTHER_BIO_PARENT = 1
    PARTNER = 2

