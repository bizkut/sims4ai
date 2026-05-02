# Decompiled with unpyc3
from __future__ import annotations
import sims4.resources
from collections import deque
from distributor.rollback import ProtocolBufferRollback
from family_tree.family_tree_enums import FamilyRelationBitFlags, FamilyRelationBitShift, FamilyTreeTraversalMode
from services import sim_info_manager
from sims.sim_info_types import Gender
from sims4 import log
from protocolbuffers.Localization_pb2 import LocalizedString
from protocolbuffers import GameplaySaveData_pb2
from sims4 import protocol_buffer_utils
from sims4.log import LEVEL_ERROR
from singletons import EMPTY_SET
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
logger = sims4.log.Logger('Family Tree', default_owner='sersanchez')

class FamilyTreeNodeKingdomData:
    __slots__ = ('localized_title', 'custom_title', 'region_name', 'level')

    def __init__(self, localized_title:'Optional[int]'=None, custom_title:'Optional[str]'=None, region_name:'Optional[int]'=None, level:'Optional[int]'=None) -> 'None':
        self.localized_title = None
        if localized_title is not None:
            self.localized_title = localized_title
        self.custom_title = custom_title
        self.region_name = None
        if region_name is not None:
            self.region_name = region_name
        self.level = level
        if level is not None:
            self.level = level

    def get_as_proto(self):
        try:
            kingdom_data_proto = GameplaySaveData_pb2.FamilyTreeNodeKingdomData()
            if self.localized_title is not None:
                kingdom_data_proto.localized_title = self.localized_title
            if self.custom_title is not None:
                kingdom_data_proto.custom_title = self.custom_title
            if self.region_name is not None:
                kingdom_data_proto.region_name = self.region_name
            if self.level is not None:
                kingdom_data_proto.level = self.level
            return kingdom_data_proto
        except Exception as e:
            return

    def set_from_proto(self, kingdom_data_proto:'GameplaySaveData_pb2.FamilyTreeNodeKingdomData'):
        if protocol_buffer_utils.has_field(kingdom_data_proto, 'localized_title'):
            self.localized_title = kingdom_data_proto.localized_title
        if protocol_buffer_utils.has_field(kingdom_data_proto, 'custom_title'):
            self.custom_title = kingdom_data_proto.custom_title
        if protocol_buffer_utils.has_field(kingdom_data_proto, 'region_name'):
            self.region_name = kingdom_data_proto.region_name
        if protocol_buffer_utils.has_field(kingdom_data_proto, 'level'):
            self.level = kingdom_data_proto.level

class FamilyTreeNode:
    __slots__ = ('sim_id', 'is_culled', 'first_name', 'last_name', 'gender', 'outgoing_edges', 'incoming_edges', 'thumbnail_override', 'death_trait_override', 'full_name_loc', 'dead_kingdom_data')
    instances = 0

    def __init__(self, sim_id:'int'=0, is_culled:'bool'=False, first_name:'str'=None, last_name:'str'=None, gender:'Gender'=Gender.MALE, outgoing_edges:'List[FamilyTreeEdge]'=None, incoming_edges:'List[FamilyTreeEdge]'=None, thumbnail_override=None, death_trait_override:'int'=None, full_name_loc:'LocalizedString'=None, dead_kingdom_data:'FamilyTreeNodeKingdomData'=None) -> 'None':
        self.sim_id = sim_id
        self.is_culled = is_culled
        self.first_name = first_name
        self.last_name = last_name
        self.gender = gender
        self.outgoing_edges = outgoing_edges if outgoing_edges is not None else []
        self.incoming_edges = incoming_edges if incoming_edges is not None else []
        self.thumbnail_override = thumbnail_override
        self.death_trait_override = death_trait_override
        self.full_name_loc = None
        if full_name_loc is not None:
            self.full_name_loc = LocalizedString()
            self.full_name_loc.MergeFrom(full_name_loc)
        self.dead_kingdom_data = dead_kingdom_data
        FamilyTreeNode.instances += 1

    def __del__(self):
        FamilyTreeNode.instances -= 1

    def set_dead_kingdom_data(self, dead_kingdom_data:'FamilyTreeNodeKingdomData') -> 'None':
        self.dead_kingdom_data = dead_kingdom_data

    @classmethod
    def from_sim_info(cls, sim_info:'SimInfo') -> 'FamilyTreeNode':
        return cls(sim_id=sim_info.sim_id, is_culled=False, first_name=sim_info.first_name, last_name=sim_info.last_name, gender=sim_info.gender)

    @classmethod
    def from_sim_id(cls, sim_id:'int') -> 'FamilyTreeNode':
        sim_info = sim_info_manager().get(sim_id)
        if sim_info is not None:
            return cls.from_sim_info(sim_info)
        else:
            return cls(sim_id=sim_id, is_culled=True)

    def __eq__(self, o):
        return self.sim_id == o.sim_id

    def __ne__(self, o):
        return self.sim_id != o.sim_id

    def __lt__(self, o):
        return self.sim_id > o.sim_id

    def __le__(self, o):
        return self.sim_id >= o.sim_id

    def __gt__(self, o):
        return self.sim_id < o.sim_id

    def __ge__(self, o):
        return self.sim_id <= o.sim_id

    def __hash__(self):
        return id(self)

    def get_parents_edges(self) -> 'List[FamilyTreeEdge]':
        result = []
        for edge in self.outgoing_edges:
            if edge.has_relation(FamilyRelationBitFlags.CHILD):
                result.append(edge)
        return result

    def get_children_edges(self) -> 'List[FamilyTreeEdge]':
        result = []
        for edge in self.outgoing_edges:
            if edge.has_relation(FamilyRelationBitFlags.PARENT):
                result.append(edge)
        return result

    def get_partner_edges(self) -> 'List[FamilyTreeEdge]':
        result = []
        for edge in self.outgoing_edges:
            if edge.has_relation(FamilyRelationBitFlags.PARTNER):
                result.append(edge)
        return result

    def get_edge_to_sim(self, target_sim_id:'int') -> 'Optional[FamilyTreeEdge]':
        for edge in self.outgoing_edges:
            if edge.target_sim_id == target_sim_id:
                return edge

    def is_virtual(self) -> 'bool':
        if self.is_culled:
            return True
        elif self.first_name is None and self.last_name is None:
            return True
        else:
            return False

    def __repr__(self):
        return "<sim '{0} {1}' {2:#x}>".format(self.first_name, self.last_name, self.sim_id)

    def __str__(self):
        return '{0} {1}'.format(self.first_name, self.last_name)

class FamilyTreeEdge:
    __slots__ = ('source_sim_id', 'target_sim_id', 'edge_data')
    instances = 0

    def __init__(self, source_sim_id:'int'=0, target_sim_id:'int'=0, edge_data:'int'=FamilyRelationBitFlags.NONE) -> 'None':
        self.source_sim_id = source_sim_id
        self.target_sim_id = target_sim_id
        self.edge_data = edge_data
        FamilyTreeEdge.instances += 1

    def __del__(self):
        FamilyTreeEdge.instances -= 1

    def has_relation(self, relation:'FamilyRelationBitFlags') -> 'bool':
        return self.edge_data & relation != FamilyRelationBitFlags.NONE

    def has_any_relation_of(self, relations:'List[FamilyRelationBitFlags]') -> 'bool':
        for relation in relations:
            if self.has_relation(relation):
                return True
        return False

    def is_exact_relation(self, relation:'FamilyRelationBitFlags') -> 'bool':
        return self.edge_data == relation

    def __repr__(self):
        return '<{0} edge between {1:#x} and {2:#x}>'.format(self.edge_data, self.source_sim_id, self.target_sim_id)

    def __str__(self):
        return '<{0} edge between {1:#x} and {2:#x}>'.format(self.edge_data, self.source_sim_id, self.target_sim_id)

    def describe_relations(self) -> 'str':
        relations_desc = ''
        for rel_bit_shift in range(0, int(FamilyRelationBitShift.BITSHIFT_MAX) + 1):
            rel_flag = 1 << rel_bit_shift
            if self.edge_data & rel_flag != 0:
                if len(relations_desc) > 0:
                    relations_desc += '|'
                relations_desc += FamilyRelationBitFlags(rel_flag).name
        return relations_desc

class FamilyTreeGraph:

    def __init__(self):
        self.nodes = {}

    def add_node(self, node:'FamilyTreeNode') -> 'None':
        if node.sim_id not in self.nodes:
            self.nodes[node.sim_id] = node

    def update_node(self, sim_id:'int', node_data:'FamilyTreeNode', replace_relations:'bool'=False) -> 'None':
        if sim_id in self.nodes:
            old_node = self.nodes[sim_id]
            node_data.set_dead_kingdom_data(old_node.dead_kingdom_data)
            if replace_relations:
                for old_outgoing_edge in old_node.outgoing_edges:
                    if old_outgoing_edge not in node_data.outgoing_edges:
                        self.delete_edge(old_outgoing_edge.source_sim_id, old_outgoing_edge.target_sim_id)
                for old_incoming_edge in old_node.incoming_edges:
                    if old_incoming_edge not in node_data.incoming_edges:
                        self.delete_edge(old_incoming_edge.source_sim_id, old_incoming_edge.target_sim_id)
                self.nodes[sim_id] = node_data
                for outgoing_edge in node_data.outgoing_edges:
                    self.set_relation(outgoing_edge.source_sim_id, outgoing_edge.target_sim_id, outgoing_edge.edge_data, True)
                for incoming_edge in node_data.incoming_edges:
                    self.set_relation(incoming_edge.source_sim_id, incoming_edge.target_sim_id, incoming_edge.edge_data, True)
            else:
                node_data.outgoing_edges = old_node.outgoing_edges
                node_data.incoming_edges = old_node.incoming_edges
                self.nodes[sim_id] = node_data

    def delete_node(self, sim_id:'int', due_to_culled_cleanup:'bool'=False) -> 'None':
        if sim_id in self.nodes:
            if not due_to_culled_cleanup:
                self.delete_all_outgoing_edges_of_node(sim_id)
                self.delete_all_incoming_edges_of_node(sim_id)
            del self.nodes[sim_id]

    def contains_sim_id(self, sim_id:'int') -> 'bool':
        return sim_id in self.nodes

    def set_relation(self, source_sim_id:'int', target_sim_id:'int', edge_relationship:'FamilyRelationBitFlags', replace:'bool'=False) -> 'None':
        source_node = self.nodes.get(source_sim_id)
        target_node = self.nodes.get(target_sim_id)
        if source_node is None or target_node is None:
            return
        existing_edge = source_node.get_edge_to_sim(target_sim_id)
        if existing_edge is None:
            existing_edge = FamilyTreeEdge(source_sim_id, target_sim_id, edge_relationship)
            source_node.outgoing_edges.append(existing_edge)
            target_node.incoming_edges.append(existing_edge)
        if replace:
            existing_edge.edge_data = edge_relationship
        else:
            existing_edge.edge_data = existing_edge.edge_data | edge_relationship
        if existing_edge.edge_data is None:
            existing_edge.edge_data = FamilyRelationBitFlags.NONE
            logger.error('FamilyTreeGraph.set_relation: existing_edge.edge_data was None, setting to FamilyRelationBitFlags.NONE from sims {0} {1}', source_sim_id, target_sim_id)
            logger.callstack('FamilyTreeGraph.set_relation: existing_edge.edge_data was None', level=LEVEL_ERROR)

    def delete_relation(self, source_sim_id:'int', target_sim_id:'int', edge_relationship:'FamilyRelationBitFlags', reciprocal:'bool'=False) -> 'None':
        source_node = self.nodes.get(source_sim_id)
        target_node = self.nodes.get(target_sim_id)
        if source_node is not None and target_node is not None:
            existing_edge = source_node.get_edge_to_sim(target_sim_id)
            if existing_edge is not None:
                existing_edge.edge_data = existing_edge.edge_data & ~edge_relationship
                if existing_edge.edge_data == FamilyRelationBitFlags.NONE:
                    self._delete_edge(source_node, target_node, existing_edge)
            if reciprocal:
                reverse_relationship = edge_relationship
                if reverse_relationship & FamilyRelationBitFlags.CHILD != FamilyRelationBitFlags.NONE:
                    reverse_relationship = reverse_relationship ^ FamilyRelationBitFlags.CHILD | FamilyRelationBitFlags.PARENT
                elif reverse_relationship & FamilyRelationBitFlags.PARENT != FamilyRelationBitFlags.NONE:
                    reverse_relationship = reverse_relationship ^ FamilyRelationBitFlags.PARENT | FamilyRelationBitFlags.CHILD
                self.delete_relation(target_sim_id, source_sim_id, reverse_relationship, False)

    def delete_edge(self, source_sim_id:'int', target_sim_id:'int') -> 'None':
        source_node = self.nodes.get(source_sim_id)
        target_node = self.nodes.get(target_sim_id)
        if source_node is not None and target_node is not None:
            existing_edge = source_node.get_edge_to_sim(target_sim_id)
            if existing_edge is not None:
                self._delete_edge(source_node, target_node, existing_edge)

    def _delete_edge(self, source_node:'FamilyTreeNode', target_node:'FamilyTreeNode', edge_to_delete:'FamilyTreeEdge') -> 'None':
        source_node.outgoing_edges.remove(edge_to_delete)
        target_node.incoming_edges.remove(edge_to_delete)
        del edge_to_delete
        if source_node.is_culled:
            self.cull_sim(source_node.sim_id)
        if target_node.is_culled:
            self.cull_sim(target_node.sim_id)

    def delete_all_outgoing_edges_of_node(self, sim_id:'int') -> 'None':
        node = self.nodes.get(sim_id)
        if node is not None:
            for outgoing_edge in node.outgoing_edges[:]:
                self.delete_edge(outgoing_edge.source_sim_id, outgoing_edge.target_sim_id)

    def delete_all_incoming_edges_of_node(self, sim_id:'int') -> 'None':
        node = self.nodes.get(sim_id)
        if node is not None:
            for incoming_edge in node.incoming_edges[:]:
                self.delete_edge(incoming_edge.source_sim_id, incoming_edge.target_sim_id)

    def get_node(self, sim_id:'int') -> 'Optional[FamilyTreeNode]':
        return self.nodes.get(sim_id)

    def get_edge(self, source_sim_id:'int', target_sim_id:'int') -> 'Optional[FamilyTreeEdge]':
        source_node = self.nodes.get(source_sim_id)
        if source_node is not None:
            return source_node.get_edge_to_sim(target_sim_id)

    def get_neighbors(self, sim_id:'int', edge_filter_function:'Callable[[FamilyTreeEdge], bool]'=None) -> 'Set[FamilyTreeNode]':

        def default_edge_filter_function(analyzed_edge:'FamilyTreeEdge') -> 'bool':
            return True

        edge_filter_func = default_edge_filter_function if edge_filter_function is None else edge_filter_function
        node = self.nodes.get(sim_id)
        if node is not None:
            neighbors_ids = []
            for edge in node.outgoing_edges:
                if edge_filter_func(edge):
                    neighbors_ids.append(edge.target_sim_id)
            return set([self.nodes[neighbor_id] for neighbor_id in neighbors_ids if neighbor_id in self.nodes])
        return EMPTY_SET

    def get_neighbor_edges_gen(self, sim_id:'int') -> 'Generator[FamilyTreeEdge]':
        node = self.nodes.get(sim_id)
        if node is not None:
            for edge in node.outgoing_edges:
                yield edge
            for edge in node.incoming_edges:
                yield edge

    def get_parents(self, sim_id:'int') -> 'List[FamilyTreeNode]':
        node = self.nodes.get(sim_id)
        parents = [self.nodes[edge.target_sim_id] for edge in node.get_parents_edges() if edge.target_sim_id in self.nodes] if node is not None else []
        return sorted(parents)

    def get_children(self, sim_id:'int') -> 'List[FamilyTreeNode]':
        node = self.nodes.get(sim_id)
        children = [self.nodes[edge.target_sim_id] for edge in node.get_children_edges() if edge.target_sim_id in self.nodes] if node is not None else []
        return sorted(children)

    def traverse(self, start_sim_id:'int', visitor_function:'Callable[[FamilyTreeNode], bool]'=None, visitor_function_with_path:'Optional[Callable[[FamilyTreeNode, List[FamilyTreeEdge]], bool]]'=None, max_depth:'int'=10, edge_filter_function:'Optional[Callable[[FamilyTreeEdge, List[FamilyTreeEdge]], bool]]'=None, ignore_edge_direction:'bool'=False, traversal_mode:'Optional[FamilyTreeTraversalMode]'=FamilyTreeTraversalMode.TRAVERSAL_BREADTH_FIRST) -> 'bool':
        gen = self.traverse_gen(start_sim_id, visitor_function, visitor_function_with_path, max_depth, edge_filter_function, ignore_edge_direction, traversal_mode=traversal_mode)
        try:
            while True:
                next(gen)
        except StopIteration as e:
            return e.value

    def traverse_gen(self, start_sim_id:'int', visitor_function:'Optional[Callable[[FamilyTreeNode], bool]]'=None, visitor_function_with_path:'Optional[Callable[[FamilyTreeNode, List[FamilyTreeEdge]], bool]]'=None, max_depth:'int'=10, edge_filter_function:'Optional[Callable[[FamilyTreeEdge, List[FamilyTreeEdge]], bool]]'=None, ignore_edge_direction:'bool'=False, traversal_mode:'Optional[FamilyTreeTraversalMode]'=FamilyTreeTraversalMode.TRAVERSAL_BREADTH_FIRST) -> 'Generator[FamilyTreeNode, None, bool]':

        def default_filter_function(analyzed_edge:'FamilyTreeEdge', edges_of_path_taken:'List[FamilyTreeEdge]') -> 'bool':
            return True

        if visitor_function is not None and visitor_function_with_path is not None:
            logger.error('[Traverse] Both visitors were supplied to traverse the family tree from {}, but only one per call is supported!'.format(start_sim_id))

        def visitor(visited_node:'FamilyTreeNode', path_to_node:'List[FamilyTreeEdge]') -> 'bool':
            if visitor_function_with_path is not None:
                return visitor_function_with_path(visited_node, list(path_to_node))
            elif visitor_function is not None:
                return visitor_function(visited_node)
            else:
                return False

        edge_filter_func = default_filter_function if edge_filter_function is None else edge_filter_function
        start_node = self.nodes.get(start_sim_id)
        if start_node is None:
            return False
            yield
        encountered_at_depth = {start_node: 0}
        nodes_queue = deque([(start_node, [])])
        current_depth = 0
        while nodes_queue:
            next_entry = nodes_queue.popleft()
            next_node = next_entry[0]
            path_to_next_node = next_entry[1]
            yield next_node
            if visitor(next_node, path_to_next_node):
                return True
                yield
            if next_node not in encountered_at_depth:
                return False
                yield
            current_node_depth = encountered_at_depth[next_node]
            if traversal_mode == FamilyTreeTraversalMode.TRAVERSAL_BREADTH_FIRST:
                if current_node_depth > max_depth:
                    break
                if current_node_depth < current_depth:
                    continue
                if current_node_depth > current_depth:
                    current_depth = current_node_depth
            else:
                current_depth = current_node_depth
            valid_outgoing_edges = [edge for edge in next_node.outgoing_edges if edge_filter_func(edge, path_to_next_node)]
            valid_outgoing_edges.sort(key=lambda edge: edge.has_any_relation_of([FamilyRelationBitFlags.SPOUSE, FamilyRelationBitFlags.FIANCE, FamilyRelationBitFlags.STEADY]))
            nodes_to_check = [(self.nodes[outgoing_edge.target_sim_id], outgoing_edge) for outgoing_edge in valid_outgoing_edges if outgoing_edge.target_sim_id in self.nodes]
            if ignore_edge_direction:
                valid_incoming_edges = [incoming_edge for incoming_edge in next_node.incoming_edges if edge_filter_func(incoming_edge, path_to_next_node)]
                valid_incoming_edges.sort(key=lambda edge: edge.has_any_relation_of([FamilyRelationBitFlags.SPOUSE, FamilyRelationBitFlags.FIANCE, FamilyRelationBitFlags.STEADY]))
                nodes_to_check += [(self.nodes[incoming_edge.source_sim_id], incoming_edge) for incoming_edge in valid_incoming_edges if incoming_edge.source_sim_id in self.nodes]
            for node_checked in nodes_to_check:
                node = node_checked[0]
                edge = node_checked[1]
                if node in encountered_at_depth:
                    continue
                if current_depth < max_depth:
                    new_entry = (node, path_to_next_node + [edge])
                    if traversal_mode == FamilyTreeTraversalMode.TRAVERSAL_BREADTH_FIRST:
                        nodes_queue.append(new_entry)
                    else:
                        nodes_queue.appendleft(new_entry)
                    encountered_at_depth[node] = current_depth + 1
        return False
        yield

    def are_nodes_connected(self, src_sim_id:'int', dst_sim_id:'int', max_depth:'int'=10, edge_filter_function:'Optional[Callable[[FamilyTreeEdge, List[FamilyTreeEdge]], bool]]'=None) -> 'bool':

        def visitor_func(tree_node:'FamilyTreeNode') -> 'bool':
            return tree_node.sim_id == dst_sim_id

        return self.traverse(src_sim_id, visitor_func, max_depth=max_depth, edge_filter_function=edge_filter_function)

    def cull_sim(self, sim_id:'int') -> 'None':
        targeted_node = self.nodes.get(sim_id)
        if targeted_node is not None:
            targeted_node.is_culled = True
            already_culled_sim_nodes = []

            def visitor_func(tree_node:'FamilyTreeNode') -> 'bool':
                if tree_node.is_culled:
                    already_culled_sim_nodes.append(tree_node)
                    return False
                else:
                    return True

            found_unculled = self.traverse(sim_id, visitor_func, ignore_edge_direction=True)
            if not found_unculled:
                for culled_node in already_culled_sim_nodes:
                    self.delete_node(culled_node.sim_id, due_to_culled_cleanup=True)

    def get_all_sim_ids_gen(self) -> 'Generator[int]':
        for sim_id in self.nodes.keys():
            yield sim_id

    def set_from_proto(self, proto_data:'GameplaySaveData_pb2.FamilyTreeGraph') -> 'None':
        self.nodes = {}
        relations_data = []
        for node_data in proto_data.nodes:
            loaded_first_name = node_data.first_name if protocol_buffer_utils.has_field(node_data, 'first_name') else None
            loaded_last_name = node_data.last_name if protocol_buffer_utils.has_field(node_data, 'last_name') else None
            loaded_full_name = node_data.full_name if protocol_buffer_utils.has_field(node_data, 'full_name') else None
            loaded_thumbnail_override = sims4.resources.get_key_from_protobuff(node_data.thumbnail_override) if protocol_buffer_utils.has_field(node_data, 'thumbnail_override') else None
            loaded_death_trait_id = node_data.death_trait_id_override if protocol_buffer_utils.has_field(node_data, 'death_trait_id_override') else None
            loaded_gender = Gender(node_data.gender) if protocol_buffer_utils.has_field(node_data, 'gender') else Gender.MALE
            loaded_culled = node_data.culled if protocol_buffer_utils.has_field(node_data, 'culled') else False
            loaded_dead_kingdom_data = None
            if protocol_buffer_utils.has_field(node_data, 'dead_kingdom_data'):
                loaded_dead_kingdom_data = FamilyTreeNodeKingdomData()
                loaded_dead_kingdom_data.set_from_proto(node_data.dead_kingdom_data)
            family_tree_node = FamilyTreeNode(node_data.sim_id, is_culled=loaded_culled, first_name=loaded_first_name, last_name=loaded_last_name, full_name_loc=loaded_full_name, gender=loaded_gender, thumbnail_override=loaded_thumbnail_override, death_trait_override=loaded_death_trait_id, dead_kingdom_data=loaded_dead_kingdom_data)
            self.add_node(family_tree_node)
            for outgoing_edge in node_data.outgoing_edges:
                relations_data.append(outgoing_edge)
        for relation_data in relations_data:
            self.set_relation(relation_data.source_sim_id, relation_data.target_sim_id, relation_data.relationship_flags)

    def get_as_proto(self) -> 'GameplaySaveData_pb2.FamilyTreeGraph':
        graph_data = GameplaySaveData_pb2.FamilyTreeGraph()
        for node in self.nodes.values():
            with ProtocolBufferRollback(graph_data.nodes) as node_data:
                node_data.sim_id = node.sim_id
                if node.first_name is not None:
                    node_data.first_name = node.first_name
                if node.last_name is not None:
                    node_data.last_name = node.last_name
                if node.full_name_loc is not None and hasattr(node_data, 'full_name'):
                    node_data.full_name = LocalizedString()
                    node_data.full_name.MergeFrom(node.full_name_loc)
                if node.thumbnail_override is not None and hasattr(node_data, 'thumbnail_override'):
                    node_data.thumbnail_override = sims4.resources.get_protobuff_for_key(node.thumbnail_override)
                if node.death_trait_override is not None and hasattr(node_data, 'death_trait_id_override'):
                    node_data.death_trait_id_override = node.death_trait_override
                if node.dead_kingdom_data is not None and hasattr(node_data, 'dead_kingdom_data'):
                    node_data.dead_kingdom_data = node.dead_kingdom_data.get_as_proto()
                if node.gender is not None and hasattr(node_data, 'gender'):
                    node_data.gender = int(node.gender)
                if hasattr(node_data, 'culled'):
                    node_data.culled = node.is_culled
                for outgoing_edge in node.outgoing_edges:
                    with ProtocolBufferRollback(node_data.outgoing_edges) as edge_data:
                        edge_data.source_sim_id = outgoing_edge.source_sim_id
                        edge_data.target_sim_id = outgoing_edge.target_sim_id
                        if outgoing_edge.edge_data is None:
                            outgoing_edge.edge_data = FamilyRelationBitFlags.NONE
                            logger.error('FamilyTreeGraph.get_as_proto: outgoing_edge.edge_data was None, setting to FamilyRelationBitFlags.NONE from sims {0} {1}', outgoing_edge.source_sim_id, outgoing_edge.target_sim_id)
                            logger.callstack('FamilyTreeGraph.get_as_proto: outgoing_edge.edge_data was None', level=LEVEL_ERROR)
                            edge_data.relationship_flags = FamilyRelationBitFlags.NONE
                        else:
                            edge_data.relationship_flags = outgoing_edge.edge_data
        return graph_data

