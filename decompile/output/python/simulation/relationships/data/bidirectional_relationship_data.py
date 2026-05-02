# Decompiled with unpyc3
from __future__ import annotations
import services
from relationships.compatibility import Compatibility
from relationships.data.relationship_data import RelationshipData, logger
from relationships.global_relationship_tuning import RelationshipGlobalTuning, TropeGlobalTuning
from relationships.object_relationship_track_tracker import ObjectRelationshipTrackTracker
from relationships.relationship_track_tracker import RelationshipTrackTracker
from sims4.resources import Types
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from protocolbuffers.SimObjectAttributes_pb2 import PersistableRelationship, PersistableGenealogyTracker
    from relationships.compatibility_tuning import CompatibilityLevel
    from relationships.relationship_bit import RelationshipBit
    from relationships.relationship_objects.relationship import Relationship
    from relationships.relationship_track import RelationshipTrack
    from sims.sim_info_mixin import HasSimInfoMixin
    from statistics.base_statistic import BaseStatistic
    from services.persistence_service import PersistenceService

class BidirectionalRelationshipData(RelationshipData):
    __slots__ = ('_level_change_watcher_id', '_compatibility', '_family_trope', '_family_trope_id', '_romance_trope', '_romance_trope_id')

    def __init__(self, relationship:'Relationship') -> 'None':
        super().__init__(relationship)
        if relationship.is_object_rel:
            self._track_tracker = ObjectRelationshipTrackTracker(self)
        else:
            self._track_tracker = RelationshipTrackTracker(self)
        self._level_change_watcher_id = self._track_tracker.add_watcher(self._value_changed)
        self._compatibility = Compatibility(relationship.sim_id_a, relationship.sim_id_b)
        self._family_trope_id = None
        self._family_trope = None
        self._romance_trope_id = None
        self._romance_trope = None

    def __repr__(self) -> 'str':
        return 'BidirectionalRelationshipData between: {} and {}'.format(self.sim_id_a, self.sim_id_b)

    @property
    def sim_id_a(self) -> 'int':
        return self.relationship.sim_id_a

    @property
    def sim_id_b(self) -> 'int':
        return self.relationship.sim_id_b

    def _sim_ids(self) -> 'Tuple[int, ...]':
        return (self.sim_id_a, self.sim_id_b)

    @property
    def family_trope(self) -> 'RelationshipBit':
        if self._family_trope_id is None:
            return
        if self._family_trope is None or self._family_trope_id != self._family_trope.guid64:
            rel_manager = services.get_instance_manager(Types.RELATIONSHIP_BIT)
            self._family_trope = rel_manager.get(self._family_trope_id)
        return self._family_trope

    @property
    def family_trope_id(self) -> 'int':
        return self._family_trope_id

    @property
    def romance_trope(self) -> 'RelationshipBit':
        if self._romance_trope_id is None:
            return
        if self._romance_trope is None or self._romance_trope_id != self._romance_trope.guid64:
            rel_manager = services.get_instance_manager(Types.RELATIONSHIP_BIT)
            self._romance_trope = rel_manager.get(self._romance_trope_id)
        return self._romance_trope

    @property
    def romance_trope_id(self) -> 'int':
        return self._romance_trope_id

    def _value_changed(self, stat_type:'Type[BaseStatistic]', old_value:'float', new_value:'float') -> 'None':
        if stat_type.causes_delayed_removal_on_convergence:
            self.relationship._destroy_culling_alarm()
        self.relationship._last_update_time = services.time_service().sim_now

    def get_prevailing_short_term_context_track(self) -> 'RelationshipTrack':
        tracks = [track for track in self._track_tracker if track.is_short_term_context]
        if tracks:
            return max(tracks, key=lambda t: abs(t.get_value()))
        return self.get_track(RelationshipGlobalTuning.DEFAULT_SHORT_TERM_CONTEXT_TRACK, add=True)

    def _update_client_from_bit_add(self, bit_type:'Type[RelationshipBit]', bit_instance:'RelationshipBit', from_load:'bool') -> 'None':
        sim_info_manager = services.sim_info_manager()
        sim_info_a = sim_info_manager.get(self.sim_id_a)
        sim_info_b = sim_info_manager.get(self.sim_id_b)
        self._update_client_for_sim_info_for_bit_add(bit_type, bit_instance, sim_info_a, sim_info_b, from_load)
        if sim_info_b is not None:
            self._update_client_for_sim_info_for_bit_add(bit_type, bit_instance, sim_info_b, sim_info_a, from_load)

    def add_bit(self, bit_type:'Type[RelationshipBit]', bit_instance:'RelationshipBit', from_load:'bool'=False) -> 'None':
        super().add_bit(bit_type, bit_instance, from_load=from_load)
        sim_info_manager = services.sim_info_manager()
        sim_info_a = sim_info_manager.get(self.sim_id_a)
        sim_info_b = sim_info_manager.get(self.sim_id_b)
        if sim_info_a is not None:
            bit_instance.add_appropriateness_buffs(sim_info_a)
        if sim_info_b is not None:
            bit_instance.add_appropriateness_buffs(sim_info_b)

    def _update_client_from_bit_remove(self, bit_type:'Type[RelationshipBit]', bit_instance:'RelationshipBit') -> 'None':
        sim_info_manager = services.sim_info_manager()
        sim_info_a = sim_info_manager.get(self.sim_id_a)
        sim_info_b = sim_info_manager.get(self.sim_id_b)
        self._update_client_for_sim_info_for_bit_remove(bit_type, bit_instance, sim_info_a, sim_info_b)
        self._update_client_for_sim_info_for_bit_remove(bit_type, bit_instance, sim_info_b, sim_info_a)

    def remove_bit(self, bit:'Type[RelationshipBit]') -> 'None':
        if bit not in self._bits:
            logger.debug("Attempting to remove bit for {} that doesn't exist: {}", self, bit)
            return
        bit_instance = self._bits[bit]
        super().remove_bit(bit)
        sim_info_manager = services.sim_info_manager()
        sim_info_a = sim_info_manager.get(self.sim_id_a)
        sim_info_b = sim_info_manager.get(self.sim_id_b)
        if sim_info_a:
            bit_instance.remove_appropriateness_buffs(sim_info_a)
        if sim_info_b:
            bit_instance.remove_appropriateness_buffs(sim_info_b)

    def set_relationship_trope_id(self, trope_id:'int'):
        rel_manager = services.get_instance_manager(Types.RELATIONSHIP_BIT)
        trope_bit = rel_manager.get(trope_id)
        if trope_bit in TropeGlobalTuning.TROPES:
            self._family_trope_id = trope_id
        elif trope_bit in TropeGlobalTuning.ROMANCE_TROPES:
            self._romance_trope_id = trope_id

    def set_relationship_trope_bit(self, trope_bit:'RelationshipBit'):
        if trope_bit in TropeGlobalTuning.TROPES:
            self._family_trope = trope_bit
            self._family_trope_id = trope_bit.guid64
        elif trope_bit in TropeGlobalTuning.ROMANCE_TROPES:
            self._romance_trope = trope_bit
            self._romance_trope_id = trope_bit.guid64

    def remove_relationship_trope(self, trope_bit):
        if trope_bit in TropeGlobalTuning.TROPES:
            self._family_trope = None
        elif trope_bit in TropeGlobalTuning.ROMANCE_TROPES:
            self._romance_trope = None

    def destroy(self) -> 'None':
        super().destroy()
        self._track_tracker.remove_watcher(self._level_change_watcher_id)
        self._level_change_watcher_id = None
        self._track_tracker.destroy()
        self._track_tracker = None

    def can_cull_relationship(self, consider_convergence:'bool', is_played_relationship:'bool') -> 'bool':
        if consider_convergence and not self._track_tracker.are_all_tracks_that_cause_culling_at_convergence():
            return False
        return super().can_cull_relationship(consider_convergence, is_played_relationship)

    def show_bit_added_dialog(self, relationship_bit:'RelationshipBit', sim:'HasSimInfoMixin', target_sim_info:'HasSimInfoMixin') -> 'None':
        if relationship_bit.bit_added_notification is None:
            return
        if sim.is_selectable and sim.is_human:
            relationship_bit.show_bit_added_dialog(sim, sim, target_sim_info)

    def show_bit_removed_dialog(self, relationship_bit:'RelationshipBit', sim:'HasSimInfoMixin', target_sim_info:'HasSimInfoMixin') -> 'None':
        if relationship_bit.bit_removed_notification is None:
            return
        if sim.is_selectable and sim.is_human:
            relationship_bit.show_bit_removed_dialog(sim, target_sim_info)

    def update_compatibility(self) -> 'None':
        self._compatibility.calculate_score()

    def get_compatibility_level(self) -> 'CompatibilityLevel':
        return self._compatibility.get_level()

    def get_compatibility_score(self) -> 'int':
        return self._compatibility.get_score()

    def set_npc_compatibility_preferences(self) -> 'None':
        sim_info_manager = services.sim_info_manager()
        sim_info_a = sim_info_manager.get(self.sim_id_a)
        sim_info_b = sim_info_manager.get(self.sim_id_b)
        if sim_info_a is None or sim_info_b is None:
            return
        if sim_info_a.is_toddler_or_younger or sim_info_b.is_toddler_or_younger:
            return
        trait_tracker_a = sim_info_a.trait_tracker
        trait_tracker_b = sim_info_b.trait_tracker
        if trait_tracker_a is None or trait_tracker_b is None:
            return
        if sim_info_a.is_npc and not trait_tracker_a.has_characteristic_preferences():
            self._compatibility.assign_npc_preferences(sim_info_a)
        if sim_info_b.is_npc and not trait_tracker_b.has_characteristic_preferences():
            self._compatibility.assign_npc_preferences(sim_info_b)

    def save_relationship_data(self, relationship_data_msg:'PersistableRelationship') -> 'None':
        super().save_relationship_data(relationship_data_msg)
        if self._family_trope is not None:
            relationship_data_msg.family_trope_id = self._family_trope.guid64
        if self._romance_trope is not None:
            relationship_data_msg.romance_trope_id = self._romance_trope.guid64
        self._compatibility.save_compatibility(relationship_data_msg)

    def load_relationship_data(self, relationship_data_msg:'PersistableRelationship') -> 'None':
        super().load_relationship_data(relationship_data_msg)
        if hasattr(relationship_data_msg, 'family_trope_id'):
            self._family_trope_id = relationship_data_msg.family_trope_id
        if hasattr(relationship_data_msg, 'romance_trope_id'):
            self._romance_trope_id = relationship_data_msg.romance_trope_id
        self.fixup_load_tropes_from_genealogy()
        self._compatibility.load_compatibility(relationship_data_msg)

    def fixup_load_tropes_from_genealogy(self):
        if self._family_trope is None and self._romance_trope is None:
            persistence = services.get_persistence_service()
            a_sim_data = persistence.get_sim_proto_buff(self.sim_id_a)
            if a_sim_data is None:
                return
            a_genealogy = a_sim_data.attributes.genealogy_tracker
            if a_genealogy is None:
                return
            for relationship_trope in a_genealogy.relationship_tropes:
                if relationship_trope.sim_id == self.sim_id_a:
                    continue
                self.set_relationship_trope_id(relationship_trope.trope_id)

