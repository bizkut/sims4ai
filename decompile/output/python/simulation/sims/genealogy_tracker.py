# Decompiled with unpyc3
from __future__ import annotations
from protocolbuffers import SimObjectAttributes_pb2 as protocols
from itertools import product
from distributor.rollback import ProtocolBufferRollback
from relationships.global_relationship_tuning import TropeGlobalTuning
from relationships.relationship_enums import RelationshipType
from family_tree.family_tree_enums import FamilyRelationBitFlags
from datetime import datetime
from sims import sim_info_utils
from sims.sim_info_lod import SimInfoLODLevel
from sims.sim_info_tracker import SimInfoTracker
from sims4.resources import Types
from sims4.tuning.tunable import TunableList, TunableReference
from sims4.utils import classproperty
from sims4 import protocol_buffer_utils
import enum
import services
import sims4.log
import id_generator
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from relationships.relationship_bit import RelationshipBit
logger = sims4.log.Logger('Genealogy')

class FamilyRelationshipIndex(enum.Int):
    MOTHER = 0
    FATHER = 1
    MOTHERS_MOM = 2
    MOTHERS_FATHER = 3
    FATHERS_MOM = 4
    FATHERS_FATHER = 5

class RelationshipTropeType(enum.Int):
    SIM_FAMILY_TROPE = 0
    SIM_ROMANCE_TROPE = 1

class FamilyRelationshipTuning:
    MATRIX = TunableList(description="""
        This matrix is mirrored in RelationshipHelper.cpp in CAS Systems code.
        Please discuss with a GPE and CAS engineer if you wish to update this
        tuning.
                     
                   Sim Y's ancestry depth  ----> 
            +-------------+-------------+-------------+
            |             |             |             |
            |   Spouse    |    Parent   | Grandparent |  Sim X's 
            |             |             |             | ancestry
            +-------------+-------------+-------------+  depth
            |             |             |             |    |
            |   Child     |   Sibling   | Uncle/Aunt  |    |
            |             |             |             |    |
            +-------------+-------------+-------------+    V   
            |             |             |             |
            | Grandchild  |   Nephew    |   Cousin    |
            |             |             |             |
            +-------------+-------------+-------------+
        """, tunable=TunableList(tunable=TunableReference(services.get_instance_manager(Types.RELATIONSHIP_BIT))))
    SIBLING_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's sibling.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    GRANDPARENT_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's grandparent.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    GRANDCHILD_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's grandchild.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    DIVORCED_SPOUSE_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's estranged spouse.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))
    DEAD_SPOUSE_RELATIONSHIP_BIT = TunableReference(description="""
        A bit indicating that one Sim is another Sim's deceased spouse.
        """, manager=services.get_instance_manager(Types.RELATIONSHIP_BIT))

class GenealogyTracker(SimInfoTracker):

    def __init__(self, sim_info):
        self._owner_id = sim_info.id
        self._family_relations = {}
        self._relationship_tropes = {}
        self._relationship_romance_tropes = {}
        self._relationship_trope_tuples = []
        self._archived_relationship_bits = {}
        self._pinned_relationship_bits = {}

    def _set_family_relation(self, relation:'FamilyRelationshipIndex', sim_id:'Optional[int]'=None):
        if sim_id == self._owner_id:
            return
        if sim_id is not None:
            self._family_relations[relation] = sim_id
        else:
            del self._family_relations[relation]

    def set_relationship_trope(self, target_sim_id, trope_id):
        if target_sim_id == self._owner_id:
            return
        rel_manager = services.get_instance_manager(Types.RELATIONSHIP_BIT)
        trope_bit = rel_manager.get(trope_id)
        if trope_bit in TropeGlobalTuning.TROPES:
            if target_sim_id in self._relationship_tropes and not self.verify_and_remove_extra_tropes(self._relationship_tropes, target_sim_id, trope_id):
                return
            self._relationship_tropes[target_sim_id] = trope_id
        elif trope_bit in TropeGlobalTuning.ROMANCE_TROPES:
            if target_sim_id in self._relationship_romance_tropes and not self.verify_and_remove_extra_tropes(self._relationship_romance_tropes, target_sim_id, trope_id):
                return
            self._relationship_romance_tropes[target_sim_id] = trope_id

    def verify_and_remove_extra_tropes(self, trope_dict, target_sim_id, trope_id):
        if trope_dict[target_sim_id] != trope_id:
            rel_manager = services.get_instance_manager(Types.RELATIONSHIP_BIT)
            bit_to_remove = rel_manager.get(trope_dict[target_sim_id])
            sim_info = services.sim_info_manager().get(self._owner_id)
            if bit_to_remove is not None and sim_info is not None:
                sim_info.relationship_tracker.remove_relationship_bit(target_sim_id, bit_to_remove)
            return True
        else:
            return False

    def remove_relationship_trope(self, target_sim_id, bit):
        if target_sim_id in self._relationship_tropes and bit in TropeGlobalTuning.TROPES:
            del self._relationship_tropes[target_sim_id]
        elif target_sim_id in self._relationship_romance_tropes and bit in TropeGlobalTuning.ROMANCE_TROPES:
            del self._relationship_romance_tropes[target_sim_id]

    def get_relations(self, relationship_type:'RelationshipType') -> 'Set[int]':
        family_tree_service = services.family_tree_service()
        return family_tree_service.get_family_relation_sim_ids(self._owner_id, relationship_type)

    def get_parent_relation(self, relation:'FamilyRelationshipIndex', allow_invalid_parent:'bool'=False) -> 'int':
        if relation not in (FamilyRelationshipIndex.FATHER, FamilyRelationshipIndex.MOTHER):
            return
        else:
            parent_sim_id = self._family_relations.get(relation)
            if not allow_invalid_parent and not services.family_tree_service().can_link_sim_id(parent_sim_id):
                return
        return parent_sim_id

    def identify_parent_relation(self, parent_sim_info):
        if self.get_parent_relation(FamilyRelationshipIndex.MOTHER) == parent_sim_info.sim_id:
            return FamilyRelationshipIndex.MOTHER
        elif self.get_parent_relation(FamilyRelationshipIndex.FATHER) == parent_sim_info.sim_id:
            return FamilyRelationshipIndex.FATHER
        else:
            return

    def clear_parent_relations(self):
        self._family_relations = {}
        family_tree_service = services.family_tree_service()
        family_tree_service.clear_family_relation(self._owner_id, FamilyRelationBitFlags.PARENT)

    def set_parent_of_parentless_siblings(self, sibling_sim_info) -> 'None':
        sim_info_manager = services.sim_info_manager()
        parent_relation = FamilyRelationshipIndex.MOTHER
        parent_id = self.get_parent_relation(parent_relation)
        sibling_parent_id = sibling_sim_info.genealogy.get_parent_relation(parent_relation)
        if parent_id is not None and sibling_parent_id is not None:
            parent_relation = FamilyRelationshipIndex.FATHER
            parent_id = self.get_parent_relation(parent_relation)
            sibling_parent_id = sibling_sim_info.genealogy.get_parent_relation(parent_relation)
        if parent_id is not None and sibling_parent_id is not None:
            logger.warn('No parent slot found, which is vacant in at least one parentless sim!')
            return False

        def update_sibling_children_granny(sim_info):
            for child_sim_id in sim_info.genealogy.get_children_sim_ids_gen():
                child_sim_info = sim_info_manager.get(child_sim_id)
                if child_sim_info is not None:
                    child_relation = child_sim_info.genealogy.identify_parent_relation(sim_info)
                    if parent_relation == FamilyRelationshipIndex.MOTHER:
                        grandparent_relation = FamilyRelationshipIndex.MOTHERS_MOM if child_relation == FamilyRelationshipIndex.MOTHER else FamilyRelationshipIndex.FATHERS_MOM
                    else:
                        grandparent_relation = FamilyRelationshipIndex.MOTHERS_FATHER if child_relation == FamilyRelationshipIndex.MOTHER else FamilyRelationshipIndex.FATHERS_FATHER
                    child_sim_info.genealogy._set_family_relation(grandparent_relation, parent_id)

        if parent_id is None or parent_id != sibling_parent_id:
            parent_id = sibling_parent_id or id_generator.generate_object_id()
            self._set_family_relation(parent_relation, parent_id)
            current_sim_info = sim_info_manager.get(self._owner_id)
            update_sibling_children_granny(current_sim_info)
        if sibling_parent_id != parent_id:
            sibling_sim_info.genealogy._set_family_relation(parent_relation, parent_id)
            update_sibling_children_granny(sibling_sim_info)
        family_tree_service = services.family_tree_service()
        family_tree_service.set_parents_of_sim(self._owner_id, parent_id)
        family_tree_service.set_parents_of_sim(sibling_sim_info.id, parent_id)
        return True

    def set_parent_relation(self, relation, parent_sim_info, is_adopted=False):
        if parent_sim_info.id == self._owner_id:
            return
        if relation not in (FamilyRelationshipIndex.MOTHER, FamilyRelationshipIndex.FATHER):
            logger.error('{} relation is not supported for direct setting and propagation, only direct parental relations are.', relation)
            return
        family_tree_service = services.family_tree_service()
        family_tree_service.set_parents_of_sim(self._owner_id, parent_sim_info.id, is_adopted=is_adopted)
        self._set_family_relation(relation, parent_sim_info.id)
        if relation == FamilyRelationshipIndex.MOTHER:
            mothers_mom = parent_sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.MOTHER)
            if mothers_mom is not None:
                self._set_family_relation(FamilyRelationshipIndex.MOTHERS_MOM, mothers_mom)
            mothers_dad = parent_sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.FATHER)
            if mothers_dad is not None:
                self._set_family_relation(FamilyRelationshipIndex.MOTHERS_FATHER, mothers_dad)
        elif relation == FamilyRelationshipIndex.FATHER:
            fathers_mom = parent_sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.MOTHER)
            if fathers_mom is not None:
                self._set_family_relation(FamilyRelationshipIndex.FATHERS_MOM, fathers_mom)
            fathers_dad = parent_sim_info.genealogy.get_parent_relation(FamilyRelationshipIndex.FATHER)
            if fathers_dad is not None:
                self._set_family_relation(FamilyRelationshipIndex.FATHERS_FATHER, fathers_dad)

    def _validate_grandparent(self, relation:'FamilyRelationshipIndex'):
        if relation not in self._family_relations:
            return
        if relation == FamilyRelationshipIndex.MOTHERS_MOM:
            parent_relation = FamilyRelationshipIndex.MOTHER
            grandparent_relation = FamilyRelationshipIndex.MOTHER
        elif relation == FamilyRelationshipIndex.MOTHERS_FATHER:
            parent_relation = FamilyRelationshipIndex.MOTHER
            grandparent_relation = FamilyRelationshipIndex.FATHER
        elif relation == FamilyRelationshipIndex.FATHERS_MOM:
            parent_relation = FamilyRelationshipIndex.FATHER
            grandparent_relation = FamilyRelationshipIndex.MOTHER
        elif relation == FamilyRelationshipIndex.FATHERS_FATHER:
            parent_relation = FamilyRelationshipIndex.FATHER
            grandparent_relation = FamilyRelationshipIndex.FATHER
        else:
            return
        grandparent_sim_id = self._family_relations[relation]
        if not services.family_tree_service().can_link_sim_id(grandparent_sim_id):
            return
        self._family_relations[relation] = self._validate_chain_to_grandparent(grandparent_sim_id, parent_relation, grandparent_relation)

    def _validate_chain_to_grandparent(self, grandparent_sim_id:'int', parent_relation:'FamilyRelationshipIndex', grandparent_relation:'FamilyRelationshipIndex') -> 'int':
        family_tree_service = services.family_tree_service()
        sim_info_manager = services.sim_info_manager()
        parent_sim_id = self.get_parent_relation(parent_relation)
        parent_parents_in_graph = set()
        if parent_sim_id is not None:
            parent_parents_in_graph = family_tree_service.get_family_relation_sim_ids(parent_sim_id, RelationshipType.PARENT)
        else:
            parent_sim_id = id_generator.generate_object_id()
            self._set_family_relation(parent_relation, parent_sim_id)
            family_tree_service.set_parents_of_sim(self._owner_id, parent_sim_id)
        if grandparent_sim_id not in parent_parents_in_graph:
            parent_sim_info = sim_info_manager.get(parent_sim_id)
            if parent_sim_info is not None:
                parent_parent_sim_id = parent_sim_info.genealogy.get_parent_relation(grandparent_relation)
                if parent_parent_sim_id is not None:
                    if parent_parent_sim_id != grandparent_sim_id:
                        logger.warn("Sim {} had a parent sim {} inconsistent with its child {}'s grandparent {}", parent_sim_id, parent_parent_sim_id, self._owner_id, grandparent_sim_id)
                    else:
                        logger.error("Sim's {} parent sim {} is not registered in the Family Tree Service", parent_sim_id, parent_parent_sim_id)
                    return parent_parent_sim_id
                grandparent_sim_info = sim_info_manager.get(grandparent_sim_id)
                if grandparent_sim_info is not None:
                    parent_sim_info.set_parent_relation(grandparent_relation, grandparent_sim_info)
                else:
                    family_tree_service.set_parents_of_sim(parent_sim_id, grandparent_sim_id)
            else:
                family_tree_service.set_parents_of_sim(parent_sim_id, grandparent_sim_id)
        return grandparent_sim_id

    def fix_chain_to_grandparent(self, grandparent_sim_id):
        parental_relations = [FamilyRelationshipIndex.MOTHER, FamilyRelationshipIndex.FATHER]
        for (parent_relation, grandparent_relation) in product(parental_relations, parental_relations):
            correct_grandparent_sim_id = self._validate_chain_to_grandparent(grandparent_sim_id, parent_relation, grandparent_relation)
            if correct_grandparent_sim_id == grandparent_sim_id:
                return True
        return False

    def validate_grandparent_relations(self) -> 'bool':
        mother_sim_id = self.get_parent_relation(FamilyRelationshipIndex.MOTHER)
        father_sim_id = self.get_parent_relation(FamilyRelationshipIndex.FATHER)
        family_tree_service = services.family_tree_service()
        parent_sim_ids = family_tree_service.get_family_relation_sim_ids(self._owner_id, RelationshipType.PARENT)

        def parent_valid_in_graph(parent_sim_id):
            if parent_sim_id is not None and parent_sim_id not in parent_sim_ids:
                logger.error("Sim's {} parent sim {} is not registered in the Family Tree Service", self._owner_id, parent_sim_id)
                return False
            return True

        if not (parent_valid_in_graph(mother_sim_id) and parent_valid_in_graph(father_sim_id)):
            return False
        grandparent_relations = [FamilyRelationshipIndex.MOTHERS_MOM, FamilyRelationshipIndex.MOTHERS_FATHER, FamilyRelationshipIndex.FATHERS_MOM, FamilyRelationshipIndex.FATHERS_FATHER]
        for relation in grandparent_relations:
            self._validate_grandparent(relation)
        return True

    def get_family_relationship_bit(self, sim_id, output=None):
        bit = None
        sim_x = services.sim_info_manager().get(self._owner_id)
        sim_y = services.sim_info_manager().get(sim_id)
        if sim_y is None:
            if output is not None:
                output('Could not find sim_info for {}.'.format(sim_id))
            return
        family_tree_service = services.family_tree_service()
        bit = family_tree_service.get_family_relationship_bit(self._owner_id, sim_id)
        if output is not None:
            if bit is None:
                output('Sims {} and {} are not related.'.format(sim_x.full_name, sim_y.full_name))
            else:
                output('Sim {} is {} of Sim {}'.format(sim_x.full_name, bit, sim_y.full_name))
        return bit

    def get_parent_sim_ids_gen(self):
        father_sim_id = self.get_parent_relation(FamilyRelationshipIndex.FATHER)
        if father_sim_id is not None:
            yield father_sim_id
        mother_sim_id = self.get_parent_relation(FamilyRelationshipIndex.MOTHER)
        if mother_sim_id is not None:
            yield mother_sim_id

    def get_parent_sim_ids(self):
        return list(self.get_parent_sim_ids_gen())

    def get_grandparent_sim_ids_gen(self):
        family_tree_service = services.family_tree_service()
        yield from family_tree_service.get_relation_sim_ids_gen(self._owner_id, [RelationshipType.GRANDPARENT])

    @sim_info_utils.sim_info_auto_finder
    def get_parent_sim_infos_gen(self):
        yield from self.get_parent_sim_ids_gen()

    def get_children_sim_ids_gen(self):
        family_tree_service = services.family_tree_service()
        yield from family_tree_service.get_relation_sim_ids_gen(self._owner_id, [RelationshipType.DESCENDANT])

    @sim_info_utils.sim_info_auto_finder
    def get_child_sim_infos_gen(self):
        yield from self.get_children_sim_ids_gen()

    def get_siblings_sim_ids_gen(self):
        family_tree_service = services.family_tree_service()
        yield from family_tree_service.get_relation_sim_ids_gen(self._owner_id, [RelationshipType.SIBLING])

    @sim_info_utils.sim_info_auto_finder
    def get_siblings_sim_infos_gen(self):
        yield from self.get_siblings_sim_ids_gen()

    def get_immediate_family_sim_ids_gen(self):
        yield from self.get_parent_sim_ids_gen()
        yield from self.get_children_sim_ids_gen()
        yield from self.get_siblings_sim_ids_gen()

    def get_family_sim_ids_gen(self, include_self=False):
        family_tree_service = services.family_tree_service()
        yield from family_tree_service.get_family_sim_ids_gen(self._owner_id)
        if include_self:
            yield self._owner_id

    def get_generation_depth(self) -> 'int':
        family_tree_service = services.family_tree_service()
        return family_tree_service.get_generation_depth(self._owner_id)

    def save_genealogy(self):
        save_data = protocols.PersistableGenealogyTracker()
        for (relation, sim_id) in self._family_relations.items():
            with ProtocolBufferRollback(save_data.family_relations) as entry:
                entry.relation_type = relation
                entry.sim_id = sim_id
        for (target_sim_id, trope_id) in self._relationship_tropes.items():
            with ProtocolBufferRollback(save_data.relationship_tropes) as entry:
                entry.sim_id = target_sim_id
                entry.trope_id = trope_id
        for (target_sim_id, trope_id) in self._relationship_romance_tropes.items():
            with ProtocolBufferRollback(save_data.relationship_tropes) as entry:
                entry.sim_id = target_sim_id
                entry.trope_id = trope_id
        if hasattr(save_data, 'archived_family_relbits'):
            for (target_sim_id, archived_bits) in self._archived_relationship_bits.items():
                for (bit_guid, archive_time) in archived_bits.items():
                    with ProtocolBufferRollback(save_data.archived_family_relbits) as entry:
                        entry.target_sim_id = target_sim_id
                        entry.relationship_bit_id = bit_guid
                        entry.time_archived = int(archive_time.timestamp())
        if hasattr(save_data, 'pinned_family_relbits'):
            for (target_sim_id, pinned_bits) in self._pinned_relationship_bits.items():
                for bit_guid in pinned_bits:
                    with ProtocolBufferRollback(save_data.pinned_family_relbits) as entry:
                        entry.target_sim_id = target_sim_id
                        entry.relationship_bit_id = bit_guid
        return save_data

    def load_genealogy(self, genealogy_proto_msg):
        self._family_relations.clear()
        self._relationship_tropes.clear()
        self._archived_relationship_bits.clear()
        for family_relation in genealogy_proto_msg.family_relations:
            if family_relation.sim_id == self._owner_id:
                continue
            relation_type_int = family_relation.relation_type
            try:
                relation_type = FamilyRelationshipIndex(relation_type_int)
            except KeyError:
                logger.error('Failed to load genealogy entry. Invalid to family_relation {} for sim {} to sim_id {}.', relation_type_int, self._owner_id, family_relation.sim_id)
                continue
            self._set_family_relation(relation_type, family_relation.sim_id)
        for relationship_trope in genealogy_proto_msg.relationship_tropes:
            if relationship_trope.sim_id == self._owner_id:
                continue
            self._relationship_trope_tuples.append((relationship_trope.sim_id, relationship_trope.trope_id))
        relbit_manager = services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)
        if protocol_buffer_utils.has_field(genealogy_proto_msg, 'archived_family_relbits'):
            for archived_family_relation in genealogy_proto_msg.archived_family_relbits:
                target_sim_id = archived_family_relation.target_sim_id
                relationship_bit = relbit_manager.get(archived_family_relation.relationship_bit_id)
                time_archived = datetime.fromtimestamp(archived_family_relation.time_archived)
                if relationship_bit is not None and target_sim_id > 0:
                    self.store_archived_family_link(target_sim_id, relationship_bit, time_archived)
        if protocol_buffer_utils.has_field(genealogy_proto_msg, 'pinned_family_relbits'):
            for pinned_family_relation in genealogy_proto_msg.pinned_family_relbits:
                target_sim_id = pinned_family_relation.target_sim_id
                relationship_bit = relbit_manager.get(pinned_family_relation.relationship_bit_id)
                if relationship_bit is not None and target_sim_id > 0:
                    self.pin_family_relbit(target_sim_id, relationship_bit)

    def describe(self, max_depth:'int'):
        family_tree_service = services.family_tree_service()
        return family_tree_service.describe_sim_tree(self._owner_id, max_depth)

    @classproperty
    def _tracker_lod_threshold(cls):
        return SimInfoLODLevel.MINIMUM

    def on_all_households_and_sim_infos_loaded(self):
        rel_manager = services.get_instance_manager(Types.RELATIONSHIP_BIT)
        for (target_sim_id, trope_id) in self._relationship_trope_tuples:
            bit_to_add = rel_manager.get(trope_id)
            sim_info = services.sim_info_manager().get(self._owner_id)
            target_sim_info = services.sim_info_manager().get(target_sim_id)
            if bit_to_add is not None and sim_info is not None and target_sim_info is not None:
                sim_info.relationship_tracker.add_relationship_bit(target_sim_id, bit_to_add, from_load=True)
        self._relationship_trope_tuples.clear()

    def store_archived_family_link(self, target_sim_id:'int', archived_bit:'RelationshipBit', time_added:'Optional[datetime]'=None):
        if target_sim_id not in self._archived_relationship_bits:
            self._archived_relationship_bits[target_sim_id] = {}
        if time_added is None:
            time_added = datetime.now()
        self._archived_relationship_bits[target_sim_id][archived_bit.guid64] = time_added

    def remove_archived_family_link(self, target_sim_id:'int', archived_bit:'RelationshipBit') -> 'bool':
        removed = False
        if target_sim_id in self._archived_relationship_bits:
            target_sim_archived_bits = self._archived_relationship_bits[target_sim_id]
            if archived_bit.guid64 in target_sim_archived_bits:
                del target_sim_archived_bits[archived_bit.guid64]
                removed = True
            if len(target_sim_archived_bits) == 0:
                del self._archived_relationship_bits[target_sim_id]
        return removed

    def archived_relationship_bits_gen(self) -> 'Generator[Tuple[int, RelationshipBit, datetime]]':
        relbit_manager = services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)
        for (target_sim_id, archived_bits) in self._archived_relationship_bits.items():
            for (relbit_guid, time_added) in archived_bits.items():
                relationship_bit = relbit_manager.get(relbit_guid)
                if relationship_bit is not None:
                    yield (target_sim_id, relationship_bit, time_added)

    def pinned_relationship_bits_gen(self) -> 'Generator[Tuple[int, RelationshipBit]]':
        relbit_manager = services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)
        for (target_sim_id, pinned_bits) in self._pinned_relationship_bits.items():
            for relbit_guid in pinned_bits:
                relationship_bit = relbit_manager.get(relbit_guid)
                if relationship_bit is not None:
                    yield (target_sim_id, relationship_bit)

    def pin_family_relbit(self, target_sim_id:'int', bit_to_pin:'RelationshipBit'):
        if not services.family_tree_service().is_genealogy_bit(bit_to_pin):
            logger.warn("Relbit {} can't be pinned for sims {}->{} as it's not a valid family relbit".format(bit_to_pin, target_sim_id, self._owner_id))
            return
        if target_sim_id not in self._pinned_relationship_bits:
            self._pinned_relationship_bits[target_sim_id] = set()
        self._pinned_relationship_bits[target_sim_id].add(bit_to_pin.guid64)

    def is_family_relbit_pinned(self, target_sim_id:'int', bit_to_pin:'RelationshipBit') -> 'bool':
        if bit_to_pin is None:
            return False
        elif target_sim_id in self._pinned_relationship_bits:
            return bit_to_pin.guid64 in self._pinned_relationship_bits[target_sim_id]
        return False

    def unpin_family_relbit(self, target_sim_id:'int', bit_to_pin:'RelationshipBit') -> 'bool':
        if bit_to_pin is None:
            return False
        if target_sim_id in self._pinned_relationship_bits:
            if bit_to_pin.guid64 in self._pinned_relationship_bits[target_sim_id]:
                self._pinned_relationship_bits[target_sim_id].remove(bit_to_pin.guid64)
                if len(self._pinned_relationship_bits[target_sim_id]) == 0:
                    del self._pinned_relationship_bits[target_sim_id]
                return True
        else:
            return False

