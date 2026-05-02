# Decompiled with unpyc3
from __future__ import annotations
import time
import id_generator
import persistence_error_types
import services
import sims4.log
from collections import deque
from itertools import product
from dataclasses import dataclass
from distributor import shared_messages
from distributor.ops import GenericProtocolBufferOp
from distributor.rollback import ProtocolBufferRollback
from distributor.system import Distributor
from family_tree.ancestor_sim import TunablePremadeAncestor
from family_tree.family_tree_data_structures import FamilyTreeGraph, FamilyTreeNode, FamilyTreeEdge, FamilyTreeNodeKingdomData
from family_tree.family_tree_enums import FamilyRelationBitFlags, FamilyTreeTraversalMode
from filters.sim_template import SimTemplateType
from protocolbuffers import DistributorOps_pb2, UI_pb2, Consts_pb2
from relationships.global_relationship_tuning import RelationshipGlobalTuning
from relationships.relationship_enums import RelationshipType, FamilyMatrixType
from services import sim_info_manager
from sims import sim_info_utils
from sims.genealogy_tracker import FamilyRelationshipIndex
from sims.sim_info_types import Species
from sims4 import protocol_buffer_utils, math
from sims4.resources import Types
from sims4.service_manager import Service
from sims4.tuning.tunable import TunableList, TunableReference
from sims4.utils import classproperty
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from sims.sim_info_manager import SimInfoManager
    from relationships.relationship_bit import RelationshipBit
    from relationships.relationship_tracker import RelationshipTracker
    from family_tree.family_tree_forgery_service import FamilyTreeForgeryService
logger = sims4.log.Logger('Family Tree', default_owner='sersanchez')

class FamilyTreeService(Service):
    CLOSE_FAMILY_MATRIX = TunableList(description="""
        4x4 Matrix that contains all the relbits that represent close family, which are those that 
        can happen in family relations between Sim A and Sim B. 

        These shall be Spouse, Parent, Grandparent, Great-Grandparent, Child, Sibling, Uncle/Aunt, Great Uncle/Aunt, 
        Grandchild, Nephew, Cousin, 1st Cousin Once Removed, Great Grandchild, Grand Nephew or Niece, 
        1st Cousin Once Removed, and 2nd Cousin.
        The indices to access this matrix shall be the Ancestry Depth for both sims.

                        ---- Sim B's ancestry depth  ----> 
            +-------------+-------------+-------------+-------------+
            |             |             |             |    Great    |
            |   Spouse    |    Parent   | Grandparent | Grandparent |
            |0-0          |1-0          |2-0          |3-0          |
            +-------------+-------------+-------------+-------------+    |
            |             |             |             |    Grand    |    |
            |   Child     |   Sibling   | Uncle/Aunt  | Uncle/Aunt  |    |
            |0-1          |1-1          |2-1          |3-1          | Sim A's
            +-------------+-------------+-------------+-------------+ ancestry
            |             |   Nephew    |             | 1st Cousin  |  depth
            | Grandchild  |   /Niece    |   Cousin    |  1xRemoved  |    |
            |0-2          |1-2          |2-2          |3-2          |    |
            +-------------+-------------+-------------+-------------+    V
            |    Great    |   Grand     | 1st Cousin  |             |
            | Grandchild  |Nephew/Niece |  1xRemoved  | 2nd Cousin  |
            |0-3          |1-3          |2-3          |3-3          |
            +-------------+-------------+-------------+-------------+

        """, tunable=TunableList(tunable=TunableReference(services.get_instance_manager(Types.RELATIONSHIP_BIT))))
    EXTENDED_FAMILY_MATRIX = TunableList(description="""
        3x3 Matrix that contains all the relbits that represent extended family, which are those that can happen 
        in family relations between Sim A's Partner and Sim B. 
        These shall be Spouse, Parent in Law, Grandparent in Law, Child, Sibling in Law, Uncle or Aunt in Law, 
        Grand Child, Nephew or Niece in Law, and Cousin in Law.
        The indices to access this matrix shall be the Ancestry Depth for both sims. 

        Note that in contrast with the CLOSE_FAMILY_MATRIX matrix, this one uses Sim A's Partner's ancestry depth in 
        relation to Sim B, not Sim A's ancestry depth.

                   --- Sim B's ancestry depth --->
            +-------------+-------------+-------------+
            |             |   Parent    |             |
            |   Spouse    |     in      | Grandparent |
            |             |    Law      |   in Law    |    |
            +-------------+-------------+-------------+    |
            |             |   Sibling   |  Uncle or   |  Sim A's
            |   Child     |     in      |   Aunt in   |  partner's
            |             |    Law      |     Law     |  ancestry
            +-------------+-------------+-------------+   depth
            |             |  Nephew or  |   Cousin    |    |
            | Grandchild  |  Niece in   |     in      |    V
            |             |    Law      |    Law      |
            +-------------+-------------+-------------+
        """, tunable=TunableList(tunable=TunableReference(services.get_instance_manager(Types.RELATIONSHIP_BIT))))
    DIVORCED_SPOUSE_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's estranged spouse.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    DEAD_SPOUSE_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's deceased spouse.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    HALF_SIBLING_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's half sibling (they share the same parent, but not the other).
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    STEP_PARENT_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's step-parent.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    STEP_CHILD_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's step-child.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    STEP_SIBLING_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's step-sibling.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    HIDDEN_STEP_PARENT_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim was another Sim's step-parent before the sim connecting them died.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    HIDDEN_STEP_FAMILY_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim was another Sim's step-family before the sim connecting them died.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    SPOUSE_OF_CHILD_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is the spouse of another Sim's child.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    SPOUSE_OF_GRAND_CHILD_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is the spouse of another Sim's grand-child.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    SPOUSE_OF_PIBLING_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is the spouse of another Sim's pibling (sibling of parent).
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    DISTANT_RELATIVE_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's distant relative.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    DISTANT_ANCESTOR_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's distant ancestor.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    DISTANT_DESCENDANT_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's distant descendant.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    GENERIC_IN_LAW_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's generic/distant inlaw. Used as fallback for inlaws
        that are not represented in the matrix, or are just enough far away for us to not care that much,
        but still want to indicate they're inlaws.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    ADOPTED_BY_SIM_BIT = TunableReference(description="""
        A bit indicating that the target of the relationship is the sim that adopted the source. 
        (Opposite of ADOPTED_SIM_BIT)
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    ADOPTED_SIM_BIT = TunableReference(description="""
        A bit indicating that the target of the relationship is the sim that the source adopted. 
        (Opposite of ADOPTED_BY_SIM_BIT)
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    COMMON_ANCESTRY_DISTANCE_INCEST_THRESHOLD = 5
    __annotations__['COMMON_ANCESTRY_DISTANCE_INCEST_THRESHOLD'] = 'int'
    MAX_DYNAMIC_TRAVERSAL_DEPTH = 10
    __annotations__['MAX_DYNAMIC_TRAVERSAL_DEPTH'] = 'int'
    MAX_DYNAMIC_EDGE_INSTANCE_AMOUNT = 600
    __annotations__['MAX_DYNAMIC_EDGE_INSTANCE_AMOUNT'] = 'int'
    MIN_DYNAMIC_TRAVERSAL_DEPTH = 5
    __annotations__['MIN_DYNAMIC_TRAVERSAL_DEPTH'] = 'int'
    MIN_DYNAMIC_EDGE_INSTANCE_AMOUNT = 1500
    __annotations__['MIN_DYNAMIC_EDGE_INSTANCE_AMOUNT'] = 'int'
    MATRIX_USERS = {RelationshipType.GRANDPARENT: (2, 0, False), RelationshipType.GREAT_GRANDPARENT: (3, 0, False), RelationshipType.SIBLING: (1, 1, False), RelationshipType.PARENTS_SIBLING: (2, 1, False), RelationshipType.GRANDPARENT_SIBLING: (3, 1, False), RelationshipType.GRANDCHILD: (0, 2, False), RelationshipType.SIBLINGS_CHILD: (1, 2, False), RelationshipType.COUSIN: (2, 2, False), RelationshipType.COUSINS_CHILD: (2, 3, False), RelationshipType.PARENTS_COUSIN: (3, 2, False), RelationshipType.GREAT_GRANDCHILD: (0, 3, False), RelationshipType.SIBLINGS_GRANDCHILD: (1, 3, False), RelationshipType.PARENT_IN_LAW: (1, 0, True), RelationshipType.SIBLING_IN_LAW: (1, 1, True)}
    __annotations__['MATRIX_USERS'] = 'Dict[RelationshipType, Tuple[int, int, bool]]'
    IMMEDIATE_FAMILY_TYPES = [RelationshipType.DESCENDANT, RelationshipType.STEP_CHILD, RelationshipType.PARENT, RelationshipType.STEP_PARENT, RelationshipType.SIBLING, RelationshipType.STEP_SIBLING]
    __annotations__['IMMEDIATE_FAMILY_TYPES'] = 'List[RelationshipType]'

    def __init__(self) -> 'None':
        super().__init__()
        self.family_tree_graph = FamilyTreeGraph()
        self.type_map = FamilyTreeTypeMap()
        self._premade_ancestors = dict()
        self._processed_family_relation_fixup = []
        self._genealogy_bits = set()

        def _get_matrix_bits(matrix):
            for row in matrix:
                for bit in row:
                    self._genealogy_bits.add(bit)

        _get_matrix_bits(self.CLOSE_FAMILY_MATRIX)
        _get_matrix_bits(self.EXTENDED_FAMILY_MATRIX)
        self._genealogy_bits.update((self.HALF_SIBLING_RELATIONSHIP_BIT, self.STEP_PARENT_RELATIONSHIP_BIT, self.STEP_CHILD_RELATIONSHIP_BIT, self.STEP_SIBLING_RELATIONSHIP_BIT, self.SPOUSE_OF_CHILD_RELATIONSHIP_BIT, self.SPOUSE_OF_GRAND_CHILD_RELATIONSHIP_BIT, self.SPOUSE_OF_PIBLING_RELATIONSHIP_BIT, self.DISTANT_RELATIVE_BIT, self.DISTANT_ANCESTOR_BIT, self.DISTANT_DESCENDANT_BIT, self.GENERIC_IN_LAW_BIT))
        self._distant_genealogy_bits = {self.DISTANT_ANCESTOR_BIT, self.DISTANT_DESCENDANT_BIT, self.DISTANT_RELATIVE_BIT, self.GENERIC_IN_LAW_BIT}

    @property
    def premade_ancestors(self) -> 'dict':
        return self._premade_ancestors

    def is_genealogy_bit(self, relbit:'RelationshipBit') -> 'bool':
        return relbit in self._genealogy_bits

    def can_link_sim_id(self, sim_id_to_link:'int') -> 'bool':
        if sim_id_to_link is None:
            return False
        elif sim_id_to_link not in services.sim_info_manager():
            return self.family_tree_graph.contains_sim_id(sim_id_to_link)
        return True

    def add_node(self, node_data:'FamilyTreeNode') -> 'FamilyTreeNode':
        self.family_tree_graph.add_node(node_data)
        return node_data

    def add_sim_as_node(self, sim_info:'SimInfo', replace_relations:'bool'=False) -> 'Optional[FamilyTreeNode]':
        if sim_info.species != Species.HUMAN:
            return
        new_node = FamilyTreeNode.from_sim_info(sim_info)
        if self.family_tree_graph.contains_sim_id(sim_info.id):
            self.family_tree_graph.update_node(sim_info.id, new_node, replace_relations=replace_relations)
        else:
            self.family_tree_graph.add_node(new_node)
        return new_node

    def setup_graph(self) -> 'None':
        sims_manager = services.sim_info_manager()
        if sims_manager is None:
            return
        self.sync_missing_sims()
        self.push_sims_to_graph(sims_manager.values(), from_load=True)

    def create_ancestor(self, ancestor_data:'TunablePremadeAncestor') -> 'int':
        sim_id = id_generator.generate_object_id()
        death_trait = None
        if ancestor_data.death_trait is not None:
            death_trait = ancestor_data.death_trait.guid64
        self._premade_ancestors[ancestor_data.guid64] = sim_id
        kingdom_data = None
        if ancestor_data.kingdom_data is not None and ancestor_data.kingdom_data.localized_title and ancestor_data.kingdom_data.region_name:
            kingdom_data = FamilyTreeNodeKingdomData(localized_title=ancestor_data.kingdom_data.localized_title.hash, region_name=ancestor_data.kingdom_data.region_name.hash, level=ancestor_data.kingdom_data.level)
        self.add_node(FamilyTreeNode(sim_id=sim_id, is_culled=True, gender=ancestor_data.gender, full_name_loc=ancestor_data.full_name, thumbnail_override=ancestor_data.thumbnail, death_trait_override=death_trait, dead_kingdom_data=kingdom_data))
        return sim_id

    def create_premade_fixup_relationship(self, sim_a:'int', sim_tuning_id_a:'int', sim_b:'int', sim_tuning_id_b:'int', flag:'FamilyRelationBitFlags'):
        if self.has_premade_fixup_relationship_processed(sim_tuning_id_a, sim_tuning_id_b):
            return
        self._processed_family_relation_fixup.append((sim_tuning_id_a, sim_tuning_id_b))
        self.set_family_relation(sim_a, sim_b, flag, True)

    def has_premade_fixup_relationship_processed(self, sim_tuning_id_a:'int', sim_tuning_id_b:'int') -> 'bool':
        return (sim_tuning_id_a, sim_tuning_id_b) in self._processed_family_relation_fixup

    def consider_fixup_relationship_applied(self, sim_tuning_id_a:'int', sim_tuning_id_b:'int'):
        if self.has_premade_fixup_relationship_processed(sim_tuning_id_a, sim_tuning_id_b):
            return
        self._processed_family_relation_fixup.append((sim_tuning_id_a, sim_tuning_id_b))

    def sync_missing_sims(self) -> 'None':
        sims_manager = services.sim_info_manager()
        if sims_manager is None:
            return
        sim_ids_missing = []
        for sim_id in self.family_tree_graph.get_all_sim_ids_gen():
            if sim_id not in sims_manager:
                sim_ids_missing.append(sim_id)
        for sim_id in sim_ids_missing:
            sim_node = self.family_tree_graph.get_node(sim_id)
            if sim_node is None:
                continue
            if sim_node.is_virtual():
                if not sim_node.is_culled:
                    self.family_tree_graph.cull_sim(sim_id)
                    self._remove_sim_from_tree(sim_id)
            else:
                self._remove_sim_from_tree(sim_id)

    def push_sims_to_graph(self, sim_infos:'List[SimInfo]', from_load:'bool'=False) -> 'None':
        for sim_info in sim_infos:
            self.add_sim_as_node(sim_info)
        for sim_info in sim_infos:
            self._create_links_from_sim_info(sim_info, from_load)
        self._reconnect_parentless_siblings(sim_infos)
        for sim_info in sim_infos:
            sim_info.genealogy.validate_grandparent_relations()

    def _create_links_from_sim_info(self, sim_info:'SimInfo', from_load:'bool'=False) -> 'None':
        if sim_info is not None:
            spouse_sim_id = sim_info.spouse_sim_id
            fiance_sim_id = sim_info.fiance_sim_id
            steady_sim_ids = sim_info.steady_sim_ids
            father_id_from_tracker = sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.FATHER)
            mother_id_from_tracker = sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.MOTHER)
            sim_manager = services.sim_info_manager()
            if from_load:
                previous_spouses = self.get_family_relation_sim_ids(sim_info.id, RelationshipType.SPOUSE)
                previous_spouse = None if len(previous_spouses) == 0 else next(iter(previous_spouses))
                if previous_spouse is not None and spouse_sim_id != previous_spouse and (previous_spouse in sim_manager or spouse_sim_id is not None):
                    self.set_marriage(sim_info.id, previous_spouse, False)
                previous_fiances = self.get_family_relation_sim_ids(sim_info.id, RelationshipType.FIANCE)
                previous_fiance = None if len(previous_fiances) == 0 else next(iter(previous_fiances))
                if previous_fiance is not None and fiance_sim_id != previous_fiance and (previous_fiance in sim_manager or fiance_sim_id is not None):
                    self.family_tree_graph.delete_relation(sim_info.id, previous_fiance, FamilyRelationBitFlags.FIANCE, True)
                previous_steadies = self.get_family_relation_sim_ids(sim_info.id, RelationshipType.STEADY)
                if steady_sim_ids is not None:
                    non_present_steadies = previous_steadies - set(steady_sim_ids)
                    for non_present_steady in non_present_steadies:
                        self.family_tree_graph.delete_relation(sim_info.id, non_present_steady, FamilyRelationBitFlags.STEADY, True)
                previous_parents = set([node.sim_id for node in self.family_tree_graph.get_neighbors(sim_info.id, lambda edge: edge.has_relation(FamilyRelationBitFlags.CHILD) and not edge.has_relation(FamilyRelationBitFlags.FORGED)) if node is not None])
                current_parents = set()
                if father_id_from_tracker is not None:
                    current_parents.add(father_id_from_tracker)
                if mother_id_from_tracker is not None:
                    current_parents.add(mother_id_from_tracker)
                non_present_parents = previous_parents - current_parents
                for non_present_parent in non_present_parents:
                    if non_present_parent not in self._premade_ancestors.values():
                        self.family_tree_graph.delete_relation(sim_info.id, non_present_parent, FamilyRelationBitFlags.CHILD, True)
            if spouse_sim_id is not None:
                self.set_family_relation(sim_info.id, spouse_sim_id, FamilyRelationBitFlags.SPOUSE, True)
            if fiance_sim_id is not None:
                self.set_family_relation(sim_info.id, fiance_sim_id, FamilyRelationBitFlags.FIANCE, True)
            if steady_sim_ids is not None:
                for steady_sim_id in steady_sim_ids:
                    self.set_family_relation(sim_info.id, steady_sim_id, FamilyRelationBitFlags.STEADY, True)
            if father_id_from_tracker is not None:
                self.set_family_relation(sim_info.id, father_id_from_tracker, FamilyRelationBitFlags.CHILD, True)
            if mother_id_from_tracker is not None:
                self.set_family_relation(sim_info.id, mother_id_from_tracker, FamilyRelationBitFlags.CHILD, True)

    def _reconnect_parentless_siblings(self, sim_infos:'List[SimInfo]'):
        parentless_siblings = {}

        def detect_parentless_sibling(parent_id:'int'):
            if parent_id is not None and not self.can_link_sim_id(parent_id):
                if parent_id not in parentless_siblings:
                    parentless_siblings[parent_id] = []
                parentless_siblings[parent_id].append(sim_info)

        for sim_info in sim_infos:
            mother_parent_id = sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.MOTHER, allow_invalid_parent=True)
            father_parent_id = sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.FATHER, allow_invalid_parent=True)
            detect_parentless_sibling(mother_parent_id)
            detect_parentless_sibling(father_parent_id)
        for (_, siblings) in parentless_siblings.items():
            if len(siblings) < 2:
                continue
            first_sibling_sim_info = siblings.pop(0)
            for sibling_sim_info in siblings:
                sibling_sim_info.genealogy.set_parent_of_parentless_siblings(first_sibling_sim_info)

    def is_sim_id_in_graph(self, sim_id:'int') -> 'bool':
        return self.family_tree_graph.contains_sim_id(sim_id)

    def set_parents_of_sim(self, sim_info_id:'int', parent_a_id:'int', parent_b_id:'Optional[int]'=None, is_adopted:'bool'=False) -> 'None':
        family_relation_bit_flags = FamilyRelationBitFlags.CHILD
        if is_adopted:
            family_relation_bit_flags |= FamilyRelationBitFlags.ADOPTED
        if parent_a_id is not None:
            self.set_family_relation(sim_info_id, parent_a_id, family_relation_bit_flags, bidirectional=True)
        if parent_b_id is not None:
            self.set_family_relation(sim_info_id, parent_b_id, family_relation_bit_flags, bidirectional=True)

    def _get_close_connections_by_type(self, sim_id:'int', type_flag:'FamilyRelationBitFlags') -> 'List[int]':
        connected_node_ids = []
        self.family_tree_graph.traverse(sim_id, visitor_function=lambda node: connected_node_ids.append(node.sim_id), max_depth=3, edge_filter_function=lambda edge, path: edge.has_any_relation_of([type_flag]))
        if len(connected_node_ids) > 0:
            connected_node_ids.pop(0)
        return connected_node_ids

    def _get_close_sim_ancestors(self, sim_id:'int') -> 'List[int]':
        return self._get_close_connections_by_type(sim_id, FamilyRelationBitFlags.CHILD)

    def _get_close_sim_descendants(self, sim_id:'int') -> 'List[int]':
        return self._get_close_connections_by_type(sim_id, FamilyRelationBitFlags.PARENT)

    def set_inlaw_relbits_between_sims(self, source_sim_id:'int', target_sim_id:'int', should_set:'bool') -> 'None':
        if source_sim_id is None and target_sim_id is None:
            logger.error('Attempted to modify the inlaw relbits between sims without specifying sim ids', owner='sersanchez')
            return
        sim_manager = services.sim_info_manager()

        def set_inlaw_bit_if_found(from_sim:'SimInfo', to_sim:'SimInfo'):
            source_to_target_bit = self._get_extended_family_relationship_bit(from_sim.id, to_sim.id)
            if source_to_target_bit is not None and source_to_target_bit not in self._distant_genealogy_bits:
                source_relationship_tracker = from_sim.relationship_tracker
                already_has_bit = source_relationship_tracker.has_bit(to_sim.id, source_to_target_bit)
                if should_set:
                    if already_has_bit:
                        source_relationship_tracker.add_relationship_bit(to_sim.id, source_to_target_bit)
                elif already_has_bit:
                    source_relationship_tracker.remove_relationship_bit(to_sim.id, source_to_target_bit)

        def apply_to_inlaws(sim_info:'SimInfo', spouse_sim_id:'int'):
            spouse_ancestors = self._get_close_sim_ancestors(spouse_sim_id)
            visited_relatives = set()

            def apply_to_relative(relative_node:'FamilyTreeNode'):
                visited_relatives.add(relative_node.sim_id)
                relative_sim_info = sim_manager.get(relative_node.sim_id)
                if relative_sim_info is not None:
                    set_inlaw_bit_if_found(sim_info, relative_sim_info)
                    set_inlaw_bit_if_found(relative_sim_info, sim_info)
                return False

            def filter_non_spouse_child_edges(analyzed_edge:'FamilyTreeEdge', edges_of_path_taken:'List[FamilyTreeEdge]'):
                if analyzed_edge.target_sim_id == spouse_sim_id:
                    return False
                elif analyzed_edge.has_any_relation_of([FamilyRelationBitFlags.PARENT]):
                    return analyzed_edge.target_sim_id not in visited_relatives
                else:
                    return False

            for spouse_ancestor_inlaw_id in reversed(spouse_ancestors):
                if spouse_ancestor_inlaw_id in visited_relatives:
                    continue
                self.family_tree_graph.traverse(spouse_ancestor_inlaw_id, visitor_function=apply_to_relative, edge_filter_function=filter_non_spouse_child_edges, max_depth=4)

        source_sim_info = sim_manager.get(source_sim_id)
        target_sim_info = sim_manager.get(target_sim_id)
        if source_sim_info is not None:
            apply_to_inlaws(source_sim_info, target_sim_id)
        if target_sim_info is not None:
            apply_to_inlaws(target_sim_info, source_sim_id)

    def set_step_relbits_between_sims(self, source_sim_id:'int', target_sim_id:'int', should_set:'bool') -> 'None':
        if source_sim_id is None and target_sim_id is None:
            logger.error('Attempted to modify the step-family relbits between sims without specifying sim ids', owner='sersanchez')
            return
        sim_manager = services.sim_info_manager()

        def set_step_bit_if_found(from_sim:'SimInfo', to_sim:'SimInfo'):
            step_bit = self._get_step_family_relationship_bit(from_sim.id, to_sim.id)
            if step_bit is not None:
                relationship_tracker = from_sim.relationship_tracker
                already_has_bit = relationship_tracker.has_bit(to_sim.id, step_bit)
                if should_set:
                    if already_has_bit:
                        relationship_tracker.add_relationship_bit(to_sim.id, step_bit)
                elif already_has_bit:
                    relationship_tracker.remove_relationship_bit(to_sim.id, step_bit)

        source_descendants = set(self._get_close_sim_descendants(source_sim_id))
        target_descendants = set(self._get_close_sim_descendants(target_sim_id))
        source_tree_nodes = source_descendants - target_descendants
        target_tree_nodes = target_descendants - source_descendants
        source_tree_nodes.add(source_sim_id)
        target_tree_nodes.add(target_sim_id)
        for (source_sim_id, target_sim_id) in product(source_tree_nodes, target_tree_nodes):
            source_sim_info = sim_manager.get(source_sim_id)
            target_sim_info = sim_manager.get(target_sim_id)
            if source_sim_info is not None and target_sim_info is not None:
                set_step_bit_if_found(source_sim_info, target_sim_info)
                set_step_bit_if_found(target_sim_info, source_sim_info)

    def set_marriage(self, source_sim_id:'int', target_sim_id:'int', married_status:'bool') -> 'None':
        spouses = self.get_family_relation_sim_ids(source_sim_id, RelationshipType.SPOUSE)
        already_married = target_sim_id in spouses
        if already_married == married_status:
            return
        relationship_service = services.relationship_service()
        marriage_relbit = self.type_map.get_relbit_by_relationship_type(RelationshipType.SPOUSE)
        if marriage_relbit is None:
            logger.error('Marriage relbit is not tuned!', owner='sersanchez')
            return
        if not married_status:
            relationship_service.remove_relationship_bit(source_sim_id, target_sim_id, marriage_relbit)
            self.set_inlaw_relbits_between_sims(source_sim_id, target_sim_id, False)
            self.set_step_relbits_between_sims(source_sim_id, target_sim_id, False)
        self._toggle_romantic_relationship(source_sim_id, target_sim_id, FamilyRelationBitFlags.SPOUSE, married_status)
        if married_status:
            relationship_service.add_relationship_bit(source_sim_id, target_sim_id, marriage_relbit)
            self.set_inlaw_relbits_between_sims(source_sim_id, target_sim_id, True)
            self.set_step_relbits_between_sims(source_sim_id, target_sim_id, True)

    def set_engagement(self, source_sim_id:'int', target_sim_id:'int', engaged_status:'bool') -> 'None':
        self._toggle_romantic_relationship(source_sim_id, target_sim_id, FamilyRelationBitFlags.FIANCE, engaged_status)

    def set_steady_relationship(self, source_sim_id:'int', target_sim_id:'int', relationship_status:'bool') -> 'None':
        self._toggle_romantic_relationship(source_sim_id, target_sim_id, FamilyRelationBitFlags.STEADY, relationship_status)

    def _toggle_romantic_relationship(self, source_sim_id:'int', target_sim_id:'int', relationship_flag:'int', relationship_status:'bool') -> 'None':
        if source_sim_id is None or target_sim_id is None:
            return
        if relationship_status:
            self.set_family_relation(source_sim_id, target_sim_id, relationship_flag, bidirectional=True)
            self.set_family_relation(source_sim_id, target_sim_id, FamilyRelationBitFlags.PARTNER & ~relationship_flag, bidirectional=True, invert_operation=True)
        else:
            self.family_tree_graph.delete_relation(source_sim_id, target_sim_id, relationship_flag, reciprocal=True)

    def _determine_optimal_traversal_depth(self, sim_infos_to_process:'List[SimInfo]') -> 'int':
        total_sim_infos = len(sim_infos_to_process)
        average_edges_per_node = 0
        beta_index = 0
        if FamilyTreeNode.instances != 0 and FamilyTreeEdge.instances != 0:
            average_edges_per_node = FamilyTreeEdge.instances/FamilyTreeNode.instances
            beta_index = FamilyTreeNode.instances/FamilyTreeEdge.instances
        if total_sim_infos > 1250 or FamilyTreeNode.instances > 2000 and (beta_index > 1 or average_edges_per_node > 2.25):
            return 4
        else:
            return 8

    def set_genealogy_bits(self, sim_infos_to_eval:'Optional[List[SimInfo]]'=None, validate_current_bits:'bool'=False) -> 'None':
        reciprocal = True
        sim_info_manager = services.sim_info_manager()
        if sim_infos_to_eval is None:
            sim_infos_to_eval = sim_info_manager.values()
            reciprocal = False
        if validate_current_bits:
            fixed_sim_infos = set()
        relationship_service = services.relationship_service()
        traversal_depth = self._determine_optimal_traversal_depth(sim_infos_to_eval)
        for sim_info_to_eval in sim_infos_to_eval:
            if not sim_info_to_eval.is_human:
                continue
            list_of_relationships = []

            def visitor_function(node:'FamilyTreeNode') -> 'bool':
                source_sim_id = sim_info_to_eval.id
                node_sim_id = node.sim_id
                if source_sim_id == node_sim_id:
                    return False
                relbit = self.get_family_relationship_bit(source_sim_id, node_sim_id)
                if relbit is not None:
                    list_of_relationships.append((source_sim_id, node_sim_id, relbit))
                if reciprocal:
                    reverse_relbit = self.get_family_relationship_bit(node_sim_id, source_sim_id)
                    if reverse_relbit is not None:
                        list_of_relationships.append((node_sim_id, source_sim_id, reverse_relbit))
                return False

            self.family_tree_graph.traverse(sim_info_to_eval.id, visitor_function=visitor_function, max_depth=traversal_depth)
            valid_bits = {}
            for relationship in list_of_relationships:
                source_sim_info = sim_info_manager.get(relationship[0])
                target_sim_info = sim_info_manager.get(relationship[1])
                relationship_bit = relationship[2]
                if validate_current_bits and source_sim_info is not None and target_sim_info is not None:
                    if source_sim_info.id not in valid_bits:
                        valid_bits[source_sim_info.id] = {}
                    if target_sim_info.id not in valid_bits[source_sim_info.id]:
                        valid_bits[source_sim_info.id][target_sim_info.id] = set()
                    valid_bits[source_sim_info.id][target_sim_info.id] = relationship_bit
                if relationship_bit in self._distant_genealogy_bits:
                    continue
                if source_sim_info is not None and target_sim_info is not None:
                    target_sim_info.add_family_link(source_sim_info, bit=relationship_bit)
                    if relationship_bit == self.CLOSE_FAMILY_MATRIX[1][0] or relationship_bit == self.CLOSE_FAMILY_MATRIX[0][1]:
                        self.add_adoption_relbits(source_sim_info, target_sim_info)
            if validate_current_bits:
                valid_sim_bits = valid_bits[sim_info_to_eval.sim_id] if sim_info_to_eval.sim_id in valid_bits else None
                for relationship in relationship_service.get_all_sim_relationships(sim_info_to_eval.sim_id):
                    other_sim_id = relationship.get_other_sim_id(sim_info_to_eval.sim_id)
                    valid_relbit = valid_sim_bits[other_sim_id] if valid_sim_bits is not None and other_sim_id in valid_sim_bits else None
                    for bit in relationship.get_bits(sim_info_to_eval.sim_id):
                        if bit not in self._genealogy_bits:
                            continue
                        if bit != valid_relbit and self._process_invalid_family_relbit(sim_info_to_eval, other_sim_id, bit, valid_relbit):
                            fixed_sim_infos.add(sim_info_to_eval)
        if validate_current_bits and len(fixed_sim_infos) > 0:
            self.set_genealogy_bits(list(fixed_sim_infos))

    def _process_invalid_family_relbit(self, source_sim_info:'SimInfo', target_sim_id:'int', invalid_relbit:'RelationshipBit', valid_relbit:'RelationshipBit'=None):
        if source_sim_info.genealogy.is_family_relbit_pinned(target_sim_id, invalid_relbit):
            return False
        bit_fixed = False
        other_sim_info = services.sim_info_manager().get(target_sim_id)
        if other_sim_info is not None and valid_relbit is None:
            bit_fixed = self._fixup_invalid_family_relbit(source_sim_info, other_sim_info, invalid_relbit)
        if bit_fixed:
            return True
        else:
            logger.warn('Archiving the invalid family relbit {} from {} / {}({}) to {} / {}({}) (correct one is {})'.format(invalid_relbit, source_sim_info.household.name if source_sim_info.household is not None else None, source_sim_info, source_sim_info.sim_id, other_sim_info.household.name if other_sim_info is not None and other_sim_info.household is not None else None, other_sim_info, target_sim_id, valid_relbit))
            source_sim_info.archive_invalid_family_link(target_sim_id, invalid_relbit)
            return False

    def _fixup_invalid_family_relbit(self, source_sim_info:'SimInfo', target_sim_info:'SimInfo', invalid_relbit:'RelationshipBit'):
        if invalid_relbit == self.type_map.get_relbit_by_relationship_type(RelationshipType.SIBLING):
            if len(source_sim_info.genealogy.get_parent_sim_ids()) < 2 or len(target_sim_info.genealogy.get_parent_sim_ids()) < 2:
                if source_sim_info.genealogy.set_parent_of_parentless_siblings(target_sim_info):
                    return True
                logger.warn('Failed set unify parents for siblings {} and {}'.format(source_sim_info, target_sim_info))
            else:
                logger.warn("Both 'parentless siblings' {} and {} already had both (different) parents assigned".format(source_sim_info, target_sim_info))
        else:
            grandchild_sim_info = None
            grandparent_sim_info = None
            if invalid_relbit == self.type_map.get_relbit_by_relationship_type(RelationshipType.GRANDCHILD):
                grandchild_sim_info = target_sim_info
                grandparent_sim_info = source_sim_info
            elif invalid_relbit == self.type_map.get_relbit_by_relationship_type(RelationshipType.GRANDPARENT):
                grandchild_sim_info = source_sim_info
                grandparent_sim_info = target_sim_info
            if grandchild_sim_info is not None and grandparent_sim_info is not None:
                if grandchild_sim_info.genealogy.fix_chain_to_grandparent(grandparent_sim_info.id):
                    return True
                logger.warn('Failed to reconnect grandchild {} to grandparent {}'.format(grandchild_sim_info, grandparent_sim_info))
        return False

    def add_adoption_relbits(self, source_sim_info:'SimInfo', target_sim_info:'SimInfo') -> 'None':
        if source_sim_info is None or target_sim_info is None:
            return
        edge = self.family_tree_graph.get_edge(source_sim_info.id, target_sim_info.id)
        if edge is not None:
            is_adoptive_child = edge.has_relation(FamilyRelationBitFlags.ADOPTED) and edge.has_relation(FamilyRelationBitFlags.CHILD)
            is_adoptive_parent = edge.has_relation(FamilyRelationBitFlags.ADOPTED) and edge.has_relation(FamilyRelationBitFlags.PARENT)
            adopted_relbit = None
            if is_adoptive_child:
                adopted_relbit = self.ADOPTED_BY_SIM_BIT
            elif is_adoptive_parent:
                adopted_relbit = self.ADOPTED_SIM_BIT
            if adopted_relbit is not None:
                source_relationship_tracker = source_sim_info.relationship_tracker
                source_relationship_tracker.add_relationship_bit(target_sim_info.id, adopted_relbit, allow_readdition=False)

    def set_family_relation(self, src_sim_id:'int', dst_sim_id:'int', relationship_enum:'FamilyRelationBitFlags'=FamilyRelationBitFlags.NONE, bidirectional:'bool'=False, invert_operation:'bool'=False) -> 'None':
        if not self.is_sim_id_in_graph(src_sim_id):
            self.add_node(FamilyTreeNode.from_sim_id(src_sim_id))
        if not self.is_sim_id_in_graph(dst_sim_id):
            self.add_node(FamilyTreeNode.from_sim_id(dst_sim_id))
        if not invert_operation:
            self.family_tree_graph.set_relation(src_sim_id, dst_sim_id, relationship_enum)
        else:
            self.family_tree_graph.delete_relation(src_sim_id, dst_sim_id, relationship_enum)
        if bidirectional:
            if relationship_enum & FamilyRelationBitFlags.CHILD != FamilyRelationBitFlags.NONE:
                relationship_enum = relationship_enum ^ FamilyRelationBitFlags.CHILD | FamilyRelationBitFlags.PARENT
            elif relationship_enum & FamilyRelationBitFlags.PARENT != FamilyRelationBitFlags.NONE:
                relationship_enum = relationship_enum ^ FamilyRelationBitFlags.PARENT | FamilyRelationBitFlags.CHILD
            elif relationship_enum & FamilyRelationBitFlags.SECRET_CHILD != FamilyRelationBitFlags.NONE:
                relationship_enum = relationship_enum ^ FamilyRelationBitFlags.SECRET_CHILD | FamilyRelationBitFlags.SECRET_PARENT
            elif relationship_enum & FamilyRelationBitFlags.SECRET_PARENT != FamilyRelationBitFlags.NONE:
                relationship_enum = relationship_enum ^ FamilyRelationBitFlags.SECRET_PARENT | FamilyRelationBitFlags.SECRET_CHILD
            if not invert_operation:
                self.family_tree_graph.set_relation(dst_sim_id, src_sim_id, relationship_enum)
            else:
                self.family_tree_graph.delete_relation(dst_sim_id, src_sim_id, relationship_enum)

    def clear_family_relation(self, sim_id:'int', relationship_enum:'FamilyRelationBitFlags'=FamilyRelationBitFlags.NONE) -> 'None':
        node = self.family_tree_graph.get_node(sim_id)
        if node is not None:
            affected_edges = []
            for outgoing_edge in node.outgoing_edges:
                if outgoing_edge.has_relation(relationship_enum):
                    affected_edges.append(outgoing_edge)
            for affected_edge in affected_edges:
                self.family_tree_graph.delete_relation(affected_edge.source_sim_id, affected_edge.target_sim_id, relationship_enum)

    def clear_family_relations_between(self, source_sim_id:'int', dst_sim_id:'int') -> 'None':
        self.family_tree_graph.delete_edge(source_sim_id, dst_sim_id)

    def on_sim_info_removed(self, sim_id:'int', culled:'bool'=False) -> 'None':
        if culled:
            self.family_tree_graph.cull_sim(sim_id)
        else:
            self._remove_sim_from_tree(sim_id)

    def _remove_sim_from_tree(self, sim_id:'int'):
        spouse_sim_id = self._get_unique_spouse_id_of_sim(sim_id, use_sim_info=False)
        if spouse_sim_id is not None:
            self.set_marriage(sim_id, spouse_sim_id, False)
        self.family_tree_graph.delete_node(sim_id)

    def get_sim_id_by_template(self, template) -> 'Optional[int]':
        if template is None:
            return
        if template.template_type == SimTemplateType.PREMADE_ANCESTOR:
            return self.premade_ancestors.get(template.guid64)
        else:
            sim_info = sim_info_manager().get_by_template_id(template.guid64)
            if sim_info is not None:
                return sim_info.sim_id

    def get_family_relation_sim_ids(self, sim_id:'int', relation:'RelationshipType') -> 'Set[int]':
        if sim_id is None or relation is None:
            logger.error('Provided an invalid sim_id or relation')
            return set()
        return_list = []
        if relation == RelationshipType.PARENT:
            return_list = [node.sim_id for node in self.family_tree_graph.get_parents(sim_id) if node is not None]
        elif relation == RelationshipType.DESCENDANT:
            return_list = [node.sim_id for node in self.family_tree_graph.get_children(sim_id) if node is not None]
        elif relation == RelationshipType.SPOUSE:
            return_list = [node.sim_id for node in self.family_tree_graph.get_neighbors(sim_id, lambda edge: edge.has_relation(FamilyRelationBitFlags.SPOUSE)) if node is not None]
        elif relation == RelationshipType.FIANCE:
            return_list = [node.sim_id for node in self.family_tree_graph.get_neighbors(sim_id, lambda edge: edge.has_relation(FamilyRelationBitFlags.FIANCE)) if node is not None]
        elif relation == RelationshipType.STEADY:
            return_list = [node.sim_id for node in self.family_tree_graph.get_neighbors(sim_id, lambda edge: edge.has_relation(FamilyRelationBitFlags.STEADY)) if node is not None]
        elif relation == RelationshipType.SECRET_PARENT:
            return_list = [node.sim_id for node in self.family_tree_graph.get_neighbors(sim_id, lambda edge: edge.is_exact_relation(FamilyRelationBitFlags.SECRET_CHILD)) if node is not None]
        elif relation == RelationshipType.SECRET_CHILD:
            return_list = [node.sim_id for node in self.family_tree_graph.get_neighbors(sim_id, lambda edge: edge.is_exact_relation(FamilyRelationBitFlags.SECRET_PARENT)) if node is not None]
        elif relation in self.MATRIX_USERS:
            start_sim_ids = self.get_spouses_of_sim(sim_id) if self.MATRIX_USERS[relation][2] else {sim_id}
            ancestry_steps_up = self.MATRIX_USERS[relation][0]
            ancestry_steps_down = self.MATRIX_USERS[relation][1]
            for start_sim_id in start_sim_ids:
                last_results = {start_sim_id}
                already_explored_sims = set()
                for _ in range(ancestry_steps_up):
                    new_results = set()
                    for result in last_results:
                        if result not in already_explored_sims:
                            new_results.update(self.get_family_relation_sim_ids(result, RelationshipType.PARENT))
                            already_explored_sims.add(result)
                    last_results = new_results
                for _ in range(ancestry_steps_down):
                    new_results = set()
                    for result in last_results:
                        if result not in already_explored_sims:
                            new_results.update(self.get_family_relation_sim_ids(result, RelationshipType.DESCENDANT))
                            already_explored_sims.add(result)
                    last_results = new_results
                return_list.extend(last_results - already_explored_sims)
        elif relation == RelationshipType.STEP_PARENT:
            parents = self.get_family_relation_sim_ids(sim_id, RelationshipType.PARENT)
            for parent in parents:
                partners_of_parent = self.get_spouses_of_sim(parent)
                for partner_of_parent in partners_of_parent:
                    if sim_id not in self.get_family_relation_sim_ids(partner_of_parent, RelationshipType.DESCENDANT):
                        return_list.append(partner_of_parent)
        elif relation == RelationshipType.STEP_CHILD:
            partners = self.get_spouses_of_sim(sim_id)
            for partner in partners:
                children_of_partner = self.get_family_relation_sim_ids(partner, RelationshipType.DESCENDANT)
                for child_of_partner in children_of_partner:
                    if sim_id not in self.get_family_relation_sim_ids(child_of_partner, RelationshipType.PARENT):
                        return_list.append(child_of_partner)
        elif relation == RelationshipType.STEP_SIBLING:
            parents = self.get_family_relation_sim_ids(sim_id, RelationshipType.PARENT)
            children = set()
            step_children = set()
            for parent in parents:
                children.update(self.get_family_relation_sim_ids(parent, RelationshipType.DESCENDANT))
                step_children.update(self.get_family_relation_sim_ids(parent, RelationshipType.STEP_CHILD))
            return_list.extend(step_children - children)
        elif relation == RelationshipType.HALF_SIBLING:
            parents = self.get_family_relation_sim_ids(sim_id, RelationshipType.PARENT)
            for parent in parents:
                parent_children = self.get_family_relation_sim_ids(parent, RelationshipType.DESCENDANT) - {sim_id}
                for child_of_parent in parent_children:
                    parents_of_child = self.get_family_relation_sim_ids(child_of_parent, RelationshipType.PARENT)
                    if len(parents) > 1 and len(parents & parents_of_child) == 1:
                        return_list.append(child_of_parent)
        elif relation == RelationshipType.CHILD_IN_LAW:
            children = self.get_family_relation_sim_ids(sim_id, RelationshipType.DESCENDANT)
            for child in children:
                return_list.extend(self.get_spouses_of_sim(child))
        else:
            logger.error('Currently unsupported RelationshipType provided ({}). Fetch of sim ids has been aborted.', relation)
        return set(return_list)

    def get_family_relationship_bit(self, source_sim_id:'int', target_sim_id:'int') -> 'Optional[RelationshipBit]':
        if not (self.family_tree_graph.contains_sim_id(source_sim_id) and self.family_tree_graph.contains_sim_id(target_sim_id)):
            return
        result_bit = None
        closest_common_ancestor = self._get_closest_common_ancestor(source_sim_id, target_sim_id)
        if closest_common_ancestor is not None:
            x_ancestor_depth = closest_common_ancestor[1]
            y_ancestor_depth = closest_common_ancestor[2]
            if y_ancestor_depth >= len(self.CLOSE_FAMILY_MATRIX) and x_ancestor_depth == 0:
                result_bit = self.DISTANT_DESCENDANT_BIT
            elif x_ancestor_depth >= len(self.CLOSE_FAMILY_MATRIX[0]) and y_ancestor_depth == 0:
                result_bit = self.DISTANT_ANCESTOR_BIT
            elif y_ancestor_depth >= len(self.CLOSE_FAMILY_MATRIX) or x_ancestor_depth >= len(self.CLOSE_FAMILY_MATRIX[0]):
                result_bit = self.DISTANT_RELATIVE_BIT
            elif x_ancestor_depth == 1 and y_ancestor_depth == 1:
                result_bit = self._get_full_or_half_sibling_relationship_bit(source_sim_id, target_sim_id)
            else:
                result_bit = self.CLOSE_FAMILY_MATRIX[y_ancestor_depth][x_ancestor_depth]
            if result_bit in self._distant_genealogy_bits and x_ancestor_depth + y_ancestor_depth > self.COMMON_ANCESTRY_DISTANCE_INCEST_THRESHOLD:
                partner_bit = self._get_partner_relationship_bit(source_sim_id, target_sim_id)
                if partner_bit is not None:
                    result_bit = partner_bit
        else:
            result_bit = self._get_partner_relationship_bit(source_sim_id, target_sim_id)
            if result_bit is None:
                sim_info_manager = services.sim_info_manager()
                sim_info = sim_info_manager.get(source_sim_id)
                if sim_info is not None:
                    divorced_spouses = [relationship.get_other_sim_id(sim_info.sim_id) for relationship in sim_info.relationship_tracker if relationship.has_bit(sim_info.sim_id, self.DIVORCED_SPOUSE_RELATIONSHIP_BIT)]
                    if target_sim_id in divorced_spouses:
                        result_bit = self.DIVORCED_SPOUSE_RELATIONSHIP_BIT
                    if result_bit is None:
                        dead_spouses = [relationship.get_other_sim_id(sim_info.sim_id) for relationship in sim_info.relationship_tracker if relationship.has_bit(sim_info.sim_id, self.DEAD_SPOUSE_RELATIONSHIP_BIT)]
                        if target_sim_id in dead_spouses:
                            result_bit = self.DEAD_SPOUSE_RELATIONSHIP_BIT
            if result_bit is None:
                result_bit = self._get_step_family_relationship_bit(source_sim_id, target_sim_id)
            if result_bit is None:
                result_bit = self._get_extended_family_relationship_bit(source_sim_id, target_sim_id)
        return result_bit

    def _get_unique_spouse_id_of_sim(self, sim_id:'int', use_sim_info:'bool'=True) -> 'Optional[int]':
        sim_info_manager = services.sim_info_manager()
        sim_info = sim_info_manager.get(sim_id)
        if use_sim_info and sim_info is not None:
            return sim_info.spouse_sim_id
        spouses = self.get_family_relation_sim_ids(sim_id, RelationshipType.SPOUSE)
        if len(spouses) == 0:
            return
        else:
            return next(iter(spouses))

    def _get_unique_fiance_id_of_sim(self, sim_id:'int') -> 'Optional[int]':
        sim_info_manager = services.sim_info_manager()
        sim_info = sim_info_manager.get(sim_id)
        if sim_info is not None:
            return sim_info.fiance_sim_id
        fiances = self.get_family_relation_sim_ids(sim_id, RelationshipType.FIANCE)
        if len(fiances) == 0:
            return
        else:
            return next(iter(fiances))

    def _get_partner_relationship_bit(self, source_sim_id:'int', target_sim_id:'int') -> 'Optional[RelationshipBit]':
        sim_info_manager = services.sim_info_manager()
        source_sim_info = sim_info_manager.get(source_sim_id)
        if source_sim_info is not None:
            steady_sim_ids = source_sim_info.steady_sim_ids
        else:
            steady_sim_ids = self.get_family_relation_sim_ids(source_sim_id, RelationshipType.STEADY)
        spouse_sim_id = self._get_unique_spouse_id_of_sim(source_sim_id)
        fiance_sim_id = self._get_unique_fiance_id_of_sim(source_sim_id)
        if spouse_sim_id is not None and spouse_sim_id == target_sim_id:
            return self.CLOSE_FAMILY_MATRIX[0][0]
        if fiance_sim_id is not None and fiance_sim_id == target_sim_id:
            return RelationshipGlobalTuning.ENGAGEMENT_RELATIONSHIP_BIT
        elif steady_sim_ids is not None and target_sim_id in steady_sim_ids:
            return RelationshipGlobalTuning.STEADY_RELATIONSHIP_BIT
        else:
            return

    def get_spouses_of_sim(self, sim_id:'int') -> 'Set[int]':
        spouses = self.get_family_relation_sim_ids(sim_id, RelationshipType.SPOUSE)
        return spouses

    def get_partners_of_sim(self, sim_id:'int') -> 'Set[int]':
        spouses = self.get_family_relation_sim_ids(sim_id, RelationshipType.SPOUSE)
        fiances = self.get_family_relation_sim_ids(sim_id, RelationshipType.FIANCE)
        steadies = self.get_family_relation_sim_ids(sim_id, RelationshipType.STEADY)
        return spouses | fiances | steadies

    def _get_extended_family_relationship_bit(self, source_sim_id:'int', target_sim_id:'int', sim_id_of_source_spouse:'Optional[int]'=None) -> 'Optional[RelationshipBit]':

        def extract_from_extended_matrix(partners:'Set[int]', sim_id:'int', invert_direction:'bool'=False) -> 'Optional[RelationshipBit]':
            for partner_id in partners:
                partner_common_ancestor = self._get_closest_common_ancestor(partner_id, sim_id)
                if partner_common_ancestor is not None:
                    x_partner_ancestor_depth = partner_common_ancestor[1 if not invert_direction else 2]
                    y_ancestor_depth = partner_common_ancestor[2 if not invert_direction else 1]
                    if y_ancestor_depth >= len(self.EXTENDED_FAMILY_MATRIX) or x_partner_ancestor_depth >= len(self.EXTENDED_FAMILY_MATRIX[0]):
                        return self.GENERIC_IN_LAW_BIT
                    return self.EXTENDED_FAMILY_MATRIX[y_ancestor_depth][x_partner_ancestor_depth]

        if sim_id_of_source_spouse is None:
            source_partners = self.get_spouses_of_sim(source_sim_id)
        else:
            source_partners = {sim_id_of_source_spouse}
        relbit_from_source_partners = extract_from_extended_matrix(source_partners, target_sim_id)
        if relbit_from_source_partners is not None:
            return relbit_from_source_partners
        target_partners = self.get_spouses_of_sim(target_sim_id)
        relbit_from_target_partners = extract_from_extended_matrix(target_partners, source_sim_id, invert_direction=True)
        if relbit_from_target_partners is not None:
            return relbit_from_target_partners
        source_children = self.get_family_relation_sim_ids(source_sim_id, RelationshipType.DESCENDANT)
        for child_id in source_children:
            child_partners = self.get_spouses_of_sim(child_id)
            if target_sim_id in child_partners:
                return self.SPOUSE_OF_CHILD_RELATIONSHIP_BIT
            source_grandchildren = self.get_family_relation_sim_ids(child_id, RelationshipType.DESCENDANT)
            for grandchild_id in source_grandchildren:
                grandchild_partners = self.get_spouses_of_sim(grandchild_id)
                if target_sim_id in grandchild_partners:
                    return self.SPOUSE_OF_GRAND_CHILD_RELATIONSHIP_BIT
        source_piblings = self.get_family_relation_sim_ids(source_sim_id, RelationshipType.PARENTS_SIBLING)
        for pibling_id in source_piblings:
            pibling_partners = self.get_spouses_of_sim(pibling_id)
            if target_sim_id in pibling_partners:
                return self.SPOUSE_OF_PIBLING_RELATIONSHIP_BIT

    def _get_full_or_half_sibling_relationship_bit(self, source_sim_id:'int', target_sim_id:'int') -> 'Optional[RelationshipBit]':
        source_parents = self.get_family_relation_sim_ids(source_sim_id, RelationshipType.PARENT)
        target_parents = self.get_family_relation_sim_ids(target_sim_id, RelationshipType.PARENT)
        common_parents = source_parents & target_parents
        if (len(source_parents) > 1 or len(target_parents) > 1) and len(common_parents) == 1:
            return self.HALF_SIBLING_RELATIONSHIP_BIT
        elif len(common_parents) > 0:
            return self.CLOSE_FAMILY_MATRIX[1][1]
        else:
            return

    def _get_step_family_relationship_bit(self, source_sim_id:'int', target_sim_id:'int') -> 'Optional[RelationshipBit]':
        source_parents = self.get_family_relation_sim_ids(source_sim_id, RelationshipType.PARENT)
        for source_parent_id in source_parents:
            edge = self.family_tree_graph.get_edge(source_parent_id, target_sim_id)
            if edge is not None and edge.has_relation(FamilyRelationBitFlags.SPOUSE):
                return self.STEP_PARENT_RELATIONSHIP_BIT
        source_partners = self.get_spouses_of_sim(source_sim_id)
        source_children = self.get_family_relation_sim_ids(source_sim_id, RelationshipType.DESCENDANT)
        for source_partner_id in source_partners:
            children_of_partner = self.get_family_relation_sim_ids(source_partner_id, RelationshipType.DESCENDANT)
            if target_sim_id in children_of_partner and target_sim_id not in source_children:
                return self.STEP_CHILD_RELATIONSHIP_BIT
        target_parents = self.get_family_relation_sim_ids(target_sim_id, RelationshipType.PARENT)
        for source_parent_id in source_parents:
            for target_parent_id in target_parents:
                edge = self.family_tree_graph.get_edge(source_parent_id, target_parent_id)
                if edge is not None and edge.has_relation(FamilyRelationBitFlags.SPOUSE):
                    return self.STEP_SIBLING_RELATIONSHIP_BIT

    def are_sims_related(self, src_sim_id:'int', dst_sim_id:'int', max_search_depth:'int'=10) -> 'bool':
        return self.family_tree_graph.are_nodes_connected(src_sim_id, dst_sim_id, max_depth=max_search_depth)

    def are_sims_blood_related(self, src_sim_id:'int', dst_sim_id:'int', max_ancestor_depth:'Optional[int]'=None) -> 'bool':
        src_ancestors = self._get_all_ancestor_depths(src_sim_id, max_ancestor_depth=max_ancestor_depth)
        dst_ancestors = self._get_all_ancestor_depths(dst_sim_id, max_ancestor_depth=max_ancestor_depth)
        return len(src_ancestors.keys() & dst_ancestors.keys()) > 0

    def is_relationship_incest(self, src_sim_id:'int', dst_sim_id:'int') -> 'bool':
        common_ancestor = self._get_closest_common_ancestor(src_sim_id, dst_sim_id)
        if common_ancestor:
            return common_ancestor[1] + common_ancestor[2] <= self.COMMON_ANCESTRY_DISTANCE_INCEST_THRESHOLD
        else:
            return False

    def is_sim_adopted(self, sim_id:'int') -> 'bool':
        node = self.family_tree_graph.get_node(sim_id)
        if node is not None:
            for outgoing_edge in node.outgoing_edges:
                if outgoing_edge.has_relation(FamilyRelationBitFlags.ADOPTED) and outgoing_edge.has_relation(FamilyRelationBitFlags.CHILD):
                    return True
            for incoming_edge in node.incoming_edges:
                if incoming_edge.has_relation(FamilyRelationBitFlags.ADOPTED) and incoming_edge.has_relation(FamilyRelationBitFlags.PARENT):
                    return True
        return False

    @sim_info_utils.sim_info_auto_finder
    def get_family_sim_infos_gen(self, sim_id:'int') -> 'Generator[SimInfo, None, None]':
        yield from self.get_family_sim_ids_gen(sim_id)

    def get_family_sim_ids_gen(self, sim_id:'int') -> 'Generator[int, None, None]':
        for family_node in self.family_tree_graph.traverse_gen(sim_id):
            yield family_node.sim_id

    @sim_info_utils.sim_info_auto_finder
    def get_relation_sim_infos_gen(self, sim_id:'int', relationship_types:'list[RelationshipType]') -> 'Generator[SimInfo, None, None]':
        yield from self.get_relation_sim_ids_gen(sim_id, relationship_types)

    def get_relation_sim_ids_gen(self, sim_id:'int', relationship_types:'list[RelationshipType]') -> 'Generator[int, None, None]':
        for rel_type in relationship_types:
            for rel_sim_id in self.get_family_relation_sim_ids(sim_id, rel_type):
                yield rel_sim_id

    @sim_info_utils.sim_info_auto_finder
    def get_immediate_family_sim_infos_gen(self, sim_id:'int') -> 'Generator[SimInfo, None, None]':
        yield from self.get_immediate_family_sim_ids_gen(sim_id)

    def get_immediate_family_sim_ids_gen(self, sim_id:'int') -> 'Generator[int, None, None]':
        for family_sim_id in self.get_relation_sim_ids_gen(sim_id, FamilyTreeService.IMMEDIATE_FAMILY_TYPES):
            yield family_sim_id

    def handle_death_of_married_sim(self, deceased_sim_id:'int', widow_sim_id:'int') -> 'None':
        sim_info_manager = services.sim_info_manager()
        deceased_sim_info = sim_info_manager.get(deceased_sim_id)
        widow_sim_info = sim_info_manager.get(widow_sim_id)
        if deceased_sim_info is None or widow_sim_info is None:
            return
        children_of_deceased = self.get_family_relation_sim_ids(deceased_sim_id, RelationshipType.DESCENDANT)
        children_of_widow = self.get_family_relation_sim_ids(widow_sim_id, RelationshipType.DESCENDANT)
        stepchildren_of_deceased = set()
        stepchildren_of_widow = set()
        for child_of_deceased_sim_id in children_of_deceased:
            if widow_sim_id not in self.get_family_relation_sim_ids(child_of_deceased_sim_id, RelationshipType.PARENT):
                stepchildren_of_widow.add(child_of_deceased_sim_id)
        for child_of_widow_sim_id in children_of_widow:
            if deceased_sim_id not in self.get_family_relation_sim_ids(child_of_widow_sim_id, RelationshipType.PARENT):
                stepchildren_of_deceased.add(child_of_widow_sim_id)
        relationships_to_add = []
        for stepchild_of_deceased_sim_id in stepchildren_of_deceased:
            for stepchild_of_widow_sim_id in stepchildren_of_widow:
                relationships_to_add += [(stepchild_of_deceased_sim_id, stepchild_of_widow_sim_id, self.HIDDEN_STEP_FAMILY_RELATIONSHIP_BIT)]
        for stepchild_of_widow_sim_id in stepchildren_of_widow:
            for stepchild_of_deceased_sim_id in stepchildren_of_deceased:
                relationships_to_add += [(stepchild_of_widow_sim_id, stepchild_of_deceased_sim_id, self.HIDDEN_STEP_FAMILY_RELATIONSHIP_BIT)]
            relationships_to_add += [(widow_sim_id, stepchild_of_widow_sim_id, self.HIDDEN_STEP_FAMILY_RELATIONSHIP_BIT)]
            relationships_to_add += [(stepchild_of_widow_sim_id, widow_sim_id, self.HIDDEN_STEP_FAMILY_RELATIONSHIP_BIT)]
            relationships_to_add += [(stepchild_of_widow_sim_id, widow_sim_id, self.HIDDEN_STEP_PARENT_RELATIONSHIP_BIT)]
        for relationship in relationships_to_add:
            source_sim_info = sim_info_manager.get(relationship[0])
            target_sim_info = sim_info_manager.get(relationship[1])
            relationship_bit = relationship[2]
            if source_sim_info is not None and target_sim_info is not None and relationship_bit is not None:
                source_relationship_tracker = source_sim_info.relationship_tracker
                source_relationship_tracker.add_relationship_bit(target_sim_info.id, relationship_bit, allow_readdition=False)

    def get_spouse_relbit(self) -> 'RelationshipBit':
        return self.CLOSE_FAMILY_MATRIX[0][0]

    def get_generation_depth(self, sim_id:'int') -> 'int':
        return max(self._get_all_ancestor_depths(sim_id).values()) + 1

    def _get_all_ancestor_depths(self, sim_id:'int', max_ancestor_depth:'Optional[int]'=None) -> 'Dict[int, int]':
        ancestor_depths = {}
        start_node = self.family_tree_graph.get_node(sim_id)
        if start_node is not None:
            ancestor_depths[start_node.sim_id] = 0
            nodes_queue = deque([start_node])
            current_depth = 0
            while nodes_queue:
                next_node = nodes_queue.popleft()
                current_node_depth = ancestor_depths[next_node.sim_id]
                if max_ancestor_depth is not None and current_node_depth > max_ancestor_depth:
                    continue
                if current_node_depth > current_depth:
                    current_depth = current_node_depth
                parent_nodes = self.family_tree_graph.get_parents(next_node.sim_id)
                for parent_node in parent_nodes:
                    if parent_node.sim_id in ancestor_depths:
                        continue
                    nodes_queue.append(parent_node)
                    ancestor_depths[parent_node.sim_id] = current_depth + 1
        return ancestor_depths

    def _get_closest_common_ancestor(self, sim_id_a:'int', sim_id_b:'int', max_ancestor_depth:'Optional[int]'=None) -> 'Optional[Tuple[int, int, int]]':
        a_ancestors = self._get_all_ancestor_depths(sim_id_a, max_ancestor_depth=max_ancestor_depth)
        b_ancestors = self._get_all_ancestor_depths(sim_id_b, max_ancestor_depth=max_ancestor_depth)
        common_ancestor_ids = set(a_ancestors.keys() & b_ancestors.keys())
        if len(common_ancestor_ids) == 0:
            return
        else:
            ancestors_with_depths = set()
            for ancestor_id in common_ancestor_ids:
                ancestors_with_depths.add((ancestor_id, a_ancestors[ancestor_id], b_ancestors[ancestor_id]))
            closest_ancestor = min(ancestors_with_depths, key=lambda x: x[1] + x[2])
            return closest_ancestor

    def show_family_tree(self, sim_id:'int', pov_sim_id:'Optional[int]'=None) -> 'None':
        if not self.is_sim_id_in_graph(sim_id):
            logger.error(f'Attempted to show the family tree for a sim id {sim_id}" that is not present in the services data."', owner='sersanchez')
            return
        if pov_sim_id is None:
            pov_sim_id = sim_id
        msg = UI_pb2.ShowFamilyTreeUI()
        msg.pov_sim_id = pov_sim_id
        msg.sim_id = sim_id
        op = shared_messages.create_message_op(msg, Consts_pb2.MSG_SHOW_FAMILY_TREE_UI)
        Distributor.instance().add_op_with_no_owner(op)

    def _compute_dynamic_ui_traversal_depth(self, sim_id:'int') -> 'int':
        depth = self.MAX_DYNAMIC_TRAVERSAL_DEPTH
        sim_info = services.sim_info_manager().get(sim_id)
        if not (not sim_info is not None or sim_info.is_premade_sim) or sim_info is None and sim_id not in self.premade_ancestors.values():
            clamped_instances = math.clamp(self.MAX_DYNAMIC_EDGE_INSTANCE_AMOUNT, FamilyTreeEdge.instances, self.MIN_DYNAMIC_EDGE_INSTANCE_AMOUNT)
            percentage_ratio_float = (clamped_instances - self.MAX_DYNAMIC_EDGE_INSTANCE_AMOUNT)/(self.MIN_DYNAMIC_EDGE_INSTANCE_AMOUNT - self.MAX_DYNAMIC_EDGE_INSTANCE_AMOUNT)
            depth = int(math.interpolate(self.MAX_DYNAMIC_TRAVERSAL_DEPTH, self.MIN_DYNAMIC_TRAVERSAL_DEPTH, percentage_ratio_float) + 0.5)
        return depth

    def populate_family_tree_ui(self, sim_id:'int', pov_sim_id:'Optional[int]'=None) -> 'None':
        if not self.is_sim_id_in_graph(sim_id):
            logger.error("Attempted to populate the family tree for a sim id {} that is not present in the service's data.", sim_id, owner='sersanchez')
            return
        family_tree_msg = DistributorOps_pb2.DisplayFamilyTree()
        distributor = Distributor.instance()
        family_tree_msg.root_id = sim_id
        max_depth = self._compute_dynamic_ui_traversal_depth(sim_id)
        if pov_sim_id is None:
            pov_sim_id = services.get_active_sim().sim_id
        if pov_sim_id is None:
            pov_sim_id = sim_id
        forgery_service = services.family_tree_forgery_service()

        def visitor_function_with_path(node:'FamilyTreeNode', path_to_node:'List[FamilyTreeEdge]') -> 'bool':
            with ProtocolBufferRollback(family_tree_msg.family_nodes) as family_node:
                spouse = self._get_unique_spouse_id_of_sim(node.sim_id)
                fiance = self._get_unique_fiance_id_of_sim(node.sim_id)
                steadies = self.get_family_relation_sim_ids(node.sim_id, RelationshipType.STEADY)
                parents = self.get_family_relation_sim_ids(node.sim_id, RelationshipType.PARENT)
                children = self.get_family_relation_sim_ids(node.sim_id, RelationshipType.DESCENDANT)
                siblings = self.get_family_relation_sim_ids(node.sim_id, RelationshipType.SIBLING)
                relbit = self.get_family_relationship_bit(sim_id, node.sim_id)
                relbit_guid64 = relbit.guid64 if relbit is not None else 0
                is_adopted = self.is_sim_adopted(node.sim_id)
                is_forged = False
                sims_connected_by_forgery = []
                known_secret_children = []
                known_secret_parents = []
                if forgery_service is not None and pov_sim_id is not None:
                    (secret_child_ids, secret_parent_ids, secret_child_forged_ids) = forgery_service.get_known_secret_children_data_for_sim_id(pov_sim_id, node.sim_id)
                    if secret_child_ids is not None:
                        known_secret_children.extend(secret_child_ids)
                    if secret_parent_ids is not None:
                        known_secret_parents.extend(secret_parent_ids)
                    if secret_child_forged_ids is not None:
                        sims_connected_by_forgery.extend(secret_child_forged_ids)
                    (adjacent_forged_sim_id, _) = forgery_service.get_adjacent_forged_sim_id(pov_sim_id, node.sim_id)
                    if adjacent_forged_sim_id is not None and adjacent_forged_sim_id not in sims_connected_by_forgery:
                        sims_connected_by_forgery.append(adjacent_forged_sim_id)
                    forged_edge = next((path for path in path_to_node if path.has_relation(FamilyRelationBitFlags.FORGED)), None)
                    if forged_edge is not None:
                        is_forged = forgery_service.is_forged_edge_known_by_sim(pov_sim_id, forged_edge)
                sim_info = sim_info_manager().get(node.sim_id)
                if sim_info is not None:
                    divorced_spouses = [relationship.get_other_sim_id(sim_info.sim_id) for relationship in sim_info.relationship_tracker if relationship.has_bit(sim_info.sim_id, self.DIVORCED_SPOUSE_RELATIONSHIP_BIT)]
                    dead_spouses = [relationship.get_other_sim_id(sim_info.sim_id) for relationship in sim_info.relationship_tracker if relationship.has_bit(sim_info.sim_id, self.DEAD_SPOUSE_RELATIONSHIP_BIT)]
                else:
                    divorced_spouses = []
                    dead_spouses = []
                family_node.sim_id = node.sim_id
                family_node.spouse = spouse if spouse is not None else 0
                family_node.fiance = fiance if fiance is not None else 0
                family_node.steady_relationships.extend(steadies)
                family_node.parents.extend(parents)
                family_node.children.extend(children)
                family_node.siblings.extend(siblings)
                family_node.sims_connected_by_forgery.extend(sims_connected_by_forgery)
                if hasattr(family_node, 'known_secret_children'):
                    family_node.known_secret_children.extend(known_secret_children)
                if hasattr(family_node, 'known_secret_parents'):
                    family_node.known_secret_parents.extend(known_secret_parents)
                family_node.bit_id = relbit_guid64
                family_node.is_adopted = is_adopted
                family_node.is_forged = is_forged
                if node.first_name is not None:
                    family_node.first_name = node.first_name
                if node.last_name is not None:
                    family_node.last_name = node.last_name
                if node.full_name_loc is not None and hasattr(family_node, 'localized_full_name'):
                    family_node.localized_full_name = node.full_name_loc
                if hasattr(family_node, 'gender'):
                    family_node.gender = int(node.gender)
                family_node.divorced_spouses.extend(divorced_spouses)
                family_node.dead_spouses.extend(dead_spouses)
                if node.thumbnail_override is not None and hasattr(family_node, 'thumbnail_override'):
                    family_node.thumbnail_override = sims4.resources.get_protobuff_for_key(node.thumbnail_override)
                if node.death_trait_override is not None and hasattr(family_node, 'death_trait_id_override'):
                    family_node.death_trait_id_override = node.death_trait_override
                if node.dead_kingdom_data is not None and hasattr(family_node, 'dead_kingdom_data'):
                    family_node.dead_kingdom_data = node.dead_kingdom_data.get_as_proto()
            return False

        def edge_filter_function(analyzed_edge:'FamilyTreeEdge', edges_of_path_taken:'List[FamilyTreeEdge]') -> 'bool':
            if edges_of_path_taken is not None and len(edges_of_path_taken) > 0 and edges_of_path_taken[-1].has_any_relation_of([FamilyRelationBitFlags.SPOUSE, FamilyRelationBitFlags.FIANCE, FamilyRelationBitFlags.STEADY]) and analyzed_edge.has_relation(FamilyRelationBitFlags.PARENT):
                return True
            for edge_of_path_taken in edges_of_path_taken:
                if edge_of_path_taken.has_any_relation_of([FamilyRelationBitFlags.SPOUSE, FamilyRelationBitFlags.FIANCE, FamilyRelationBitFlags.STEADY]):
                    return False
            return True

        self.family_tree_graph.traverse(sim_id, visitor_function_with_path=visitor_function_with_path, edge_filter_function=edge_filter_function, max_depth=max_depth)
        family_tree_op = GenericProtocolBufferOp(DistributorOps_pb2.Operation.DISPLAY_FAMILY_TREE, family_tree_msg)
        distributor.add_op_with_no_owner(family_tree_op)

    @classproperty
    def save_error_code(cls):
        return persistence_error_types.ErrorCodes.SERVICE_SAVE_FAILED_FAMILY_TREE_SERVICE

    def save(self, save_slot_data=None, **kwargs):
        if not hasattr(save_slot_data.gameplay_data, 'family_tree_service'):
            return
        family_tree_service_data = save_slot_data.gameplay_data.family_tree_service
        family_tree_service_data.Clear()
        family_tree_service_data.family_tree_graph = self.family_tree_graph.get_as_proto()
        if hasattr(family_tree_service_data.family_tree_graph, 'premade_ancestors'):
            for (ancestor_tuning, ancestor_id) in self._premade_ancestors.items():
                with ProtocolBufferRollback(family_tree_service_data.family_tree_graph.premade_ancestors) as ancestor_data:
                    ancestor_data.tuning_id = ancestor_tuning
                    ancestor_data.ancestor_sim_id = ancestor_id
        if hasattr(family_tree_service_data.family_tree_graph, 'family_fixups'):
            for (sim_a, sim_b) in self._processed_family_relation_fixup:
                with ProtocolBufferRollback(family_tree_service_data.family_tree_graph.family_fixups) as fixup_data:
                    fixup_data.sim_id_a = sim_a
                    fixup_data.sim_id_b = sim_b

    def load(self, **_):
        save_slot_data = services.get_persistence_service().get_save_slot_proto_buff()
        if not protocol_buffer_utils.has_field(save_slot_data.gameplay_data, 'family_tree_service'):
            return
        family_tree_service_data = save_slot_data.gameplay_data.family_tree_service
        self.family_tree_graph.set_from_proto(family_tree_service_data.family_tree_graph)
        if protocol_buffer_utils.has_field(family_tree_service_data.family_tree_graph, 'premade_ancestors'):
            for ancestor in family_tree_service_data.family_tree_graph.premade_ancestors:
                self._premade_ancestors[ancestor.tuning_id] = ancestor.ancestor_sim_id
        if protocol_buffer_utils.has_field(family_tree_service_data.family_tree_graph, 'family_fixups'):
            for fixup in family_tree_service_data.family_tree_graph.family_fixups:
                self._processed_family_relation_fixup.append((fixup.sim_id_a, fixup.sim_id_b))

    def describe_sim_tree(self, sim_id:'int', max_depth=5):
        sim_manager = services.sim_info_manager()
        relationship_service = services.relationship_service()
        source_sim_info = sim_manager.get(sim_id)
        source_household = source_sim_info.household if source_sim_info is not None else None
        tree_desc = """Genealogy tree for {} (id={}) from {}
""".format(source_sim_info, source_sim_info.id if source_sim_info is not None else None, source_household.name if source_household is not None else None)

        def visitor_function(node:'FamilyTreeNode', path:'List[FamilyTreeEdge]') -> 'bool':
            nonlocal tree_desc
            distance = len(path)
            if distance > 0:
                edge = path[-1]
                indent = ' '*distance
                target_sim_info = sim_manager.get(node.sim_id)
                target_household = target_sim_info.household if target_sim_info is not None else None
                relations_desc = edge.describe_relations()
                relbit = self.get_family_relationship_bit(sim_id, node.sim_id)
                relbit_set = False
                if relbit is not None and source_sim_info is not None and target_sim_info is not None:
                    relbit_set = relationship_service.has_bit(sim_id, node.sim_id, relbit)
                tree_desc += """{}{} of {} (id={}){}{}
""".format(indent, relations_desc, target_sim_info if target_sim_info is not None else '{} {}'.format(node.first_name, node.last_name), node.sim_id, ' from {}'.format(target_household.name) if target_household is not None else '', ' ({}{} for {})'.format(relbit, '+' if relbit_set else '-', source_sim_info) if target_sim_info is not None else '')
            return False

        self.family_tree_graph.traverse(sim_id, visitor_function_with_path=visitor_function, max_depth=max_depth, traversal_mode=FamilyTreeTraversalMode.TRAVERSAL_DEPTH_FIRST)
        return tree_desc

    def set_node_dead_kingdom_data(self, sim_id:'int', family_tree_node_kingdom_data:'FamilyTreeNodeKingdomData') -> 'None':
        node = self.family_tree_graph.nodes.get(sim_id)
        if node is not None:
            node.set_dead_kingdom_data(family_tree_node_kingdom_data)

    def call_debug_setup(self):
        self.family_tree_graph.nodes = {}
        self.add_node(FamilyTreeNode(sim_id=1, first_name='A'))
        self.add_node(FamilyTreeNode(sim_id=2, first_name='B'))
        self.add_node(FamilyTreeNode(sim_id=3, first_name='C'))
        self.add_node(FamilyTreeNode(sim_id=4, first_name='D'))
        self.add_node(FamilyTreeNode(sim_id=5, first_name='E'))
        self.add_node(FamilyTreeNode(sim_id=6, first_name='F'))
        self.add_node(FamilyTreeNode(sim_id=7, first_name='G'))
        self.add_node(FamilyTreeNode(sim_id=8, first_name='H'))
        self.add_node(FamilyTreeNode(sim_id=9, first_name='I'))
        self.add_node(FamilyTreeNode(sim_id=10, first_name='J'))
        self.add_node(FamilyTreeNode(sim_id=11, first_name='K'))
        self.add_node(FamilyTreeNode(sim_id=12, first_name='L'))
        self.add_node(FamilyTreeNode(sim_id=13, first_name='M'))
        self.add_node(FamilyTreeNode(sim_id=14, first_name='N'))
        self.add_node(FamilyTreeNode(sim_id=15, first_name='O'))
        self.add_node(FamilyTreeNode(sim_id=16, first_name='P'))
        self.add_node(FamilyTreeNode(sim_id=17, first_name='Q'))
        self.add_node(FamilyTreeNode(sim_id=18, first_name='R'))
        self.add_node(FamilyTreeNode(sim_id=19, first_name='S'))
        self.add_node(FamilyTreeNode(sim_id=20, first_name='T'))
        self.add_node(FamilyTreeNode(sim_id=21, first_name='U'))
        self.add_node(FamilyTreeNode(sim_id=22, first_name='V'))
        self.add_node(FamilyTreeNode(sim_id=23, first_name='W'))
        self.set_family_relation(1, 2, FamilyRelationBitFlags.SPOUSE, bidirectional=True)
        self.set_family_relation(1, 8, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(8, 1, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(2, 8, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(8, 2, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(1, 9, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(9, 1, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(2, 9, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(9, 2, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(9, 10, FamilyRelationBitFlags.SPOUSE, bidirectional=True)
        self.set_family_relation(9, 16, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(16, 9, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(10, 16, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(16, 10, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(3, 4, FamilyRelationBitFlags.SPOUSE, bidirectional=True)
        self.set_family_relation(3, 10, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(10, 3, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(4, 10, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(10, 4, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(3, 11, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(11, 3, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(4, 11, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(11, 4, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(7, 8, FamilyRelationBitFlags.SPOUSE, bidirectional=True)
        self.set_family_relation(8, 15, FamilyRelationBitFlags.PARENT | FamilyRelationBitFlags.ADOPTED)
        self.set_family_relation(15, 8, FamilyRelationBitFlags.CHILD | FamilyRelationBitFlags.ADOPTED)
        self.set_family_relation(7, 15, FamilyRelationBitFlags.PARENT | FamilyRelationBitFlags.ADOPTED)
        self.set_family_relation(15, 7, FamilyRelationBitFlags.CHILD | FamilyRelationBitFlags.ADOPTED)
        self.set_family_relation(16, 17, FamilyRelationBitFlags.SPOUSE, bidirectional=True)
        self.set_family_relation(16, 20, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(20, 16, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(17, 20, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(20, 17, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(16, 21, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(21, 16, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(17, 21, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(21, 17, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(16, 23, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(23, 16, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(17, 22, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(22, 17, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(13, 14, FamilyRelationBitFlags.SPOUSE, bidirectional=True)
        self.set_family_relation(13, 17, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(17, 13, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(14, 17, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(17, 14, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(13, 18, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(18, 13, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(14, 18, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(18, 14, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(13, 19, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(19, 13, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(14, 19, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(19, 14, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(5, 6, FamilyRelationBitFlags.SPOUSE, bidirectional=True)
        self.set_family_relation(5, 12, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(12, 5, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(6, 12, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(12, 6, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(5, 13, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(13, 5, FamilyRelationBitFlags.CHILD)
        self.set_family_relation(6, 13, FamilyRelationBitFlags.PARENT)
        self.set_family_relation(13, 6, FamilyRelationBitFlags.CHILD)

class FamilyTreeTypeMap:

    @dataclass
    class Item:
        __annotations__['matrix_tuple'] = 'Tuple[int, int, FamilyMatrixType]'
        __annotations__['relationship_type'] = 'RelationshipType'
        __annotations__['relbit'] = 'RelationshipBit'

        def __init__(self):
            pass

    def __init__(self):
        self._dict_matrix_tuple = {}
        self._dict_relationship_type = {}
        self._dict_relbit_id = {}
        self._add_item(RelationshipType.SPOUSE, (0, 0, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.PARENT, (1, 0, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.SIBLING, (1, 1, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.DESCENDANT, (0, 1, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.GRANDPARENT, (2, 0, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.GRANDCHILD, (0, 2, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.SIBLINGS_CHILD, (1, 2, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.PARENTS_SIBLING, (2, 1, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.COUSIN, (2, 2, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.GREAT_GRANDPARENT, (3, 0, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.GREAT_GRANDCHILD, (0, 3, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.GRANDPARENT_SIBLING, (3, 1, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.PARENTS_COUSIN, (3, 2, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.COUSINS_CHILD, (2, 3, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.SIBLINGS_GRANDCHILD, (1, 3, FamilyMatrixType.CLOSE))
        self._add_item(RelationshipType.PARENT_IN_LAW, (1, 0, FamilyMatrixType.EXTENDED))
        self._add_item(RelationshipType.SIBLING_IN_LAW, (1, 1, FamilyMatrixType.EXTENDED))

    def _add_item(self, relationship_type:'RelationshipType', matrix_tuple:'Tuple[int, int, FamilyMatrixType]'):
        new_item = FamilyTreeTypeMap.Item()
        new_item.matrix_tuple = matrix_tuple
        new_item.relationship_type = relationship_type
        if matrix_tuple[2] == FamilyMatrixType.CLOSE:
            matrix = FamilyTreeService.CLOSE_FAMILY_MATRIX
        else:
            matrix = FamilyTreeService.EXTENDED_FAMILY_MATRIX
        new_item.relbit = matrix[matrix_tuple[1]][matrix_tuple[0]]
        self._dict_matrix_tuple.update({new_item.matrix_tuple: new_item})
        self._dict_relationship_type.update({new_item.relationship_type: new_item})
        self._dict_relbit_id.update({new_item.relbit.guid64: new_item})

    def get_by_matrix_tuple(self, index:'Tuple[int, int, FamilyMatrixType]') -> 'FamilyTreeTypeMap.Item':
        result = self._dict_matrix_tuple.get(index)
        if result is None:
            logger.warn(f'Trying to get FamilyTreeTypeMap Item with invalid Matrix Tuple: {index}')
            return
        else:
            return result

    def get_by_relationship_type(self, index:'RelationshipType') -> 'FamilyTreeTypeMap.Item':
        result = self._dict_relationship_type.get(index)
        if result is None:
            logger.warn(f'Trying to get FamilyTreeTypeMap Item with invalid RelationshipType: {index}')
            return
        else:
            return result

    def get_by_relbit_id(self, index:'int') -> 'FamilyTreeTypeMap.Item':
        result = self._dict_relbit_id.get(index)
        if result is None:
            logger.warn(f'Trying to get FamilyTreeTypeMap Item with invalid Relbit Id: {index}')
            return
        else:
            return result

    def get_relbit_by_relationship_type(self, index:'RelationshipType') -> 'RelationshipBit':
        map_item = self.get_by_relationship_type(index)
        if map_item is not None:
            return map_item.relbit
        else:
            return

