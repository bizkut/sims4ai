# Decompiled with unpyc3
from event_testing.resolver import DoubleSimResolver
from relationships.object_relationship_track_tracker import RelationshipTrackTrackerBase
from relationships.relationship_track import RelationshipTrack
from sims.sim_info_types import Species
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, Tunable, TunableSet, TunableMapping, TunableEnumEntry, TunableList, TunableTuple, TunableReference
from tunable_multiplier import TunableMultiplier
from tunable_utils.tested_list import TunableTestedList
import services
import sims4.random

class DefaultGenealogyLink(DynamicEnum):
    Roommate = 0
    FamilyMember = 1
    Spouse = 2
    Fiance = 3
    Steady = 4

class DefaultRelationship(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'relationship_tracks': TunableList(description="""
            A list of relationship track and value pairs. E.g. a spouse has
            Romantic relationship track value of 75.
            """, tunable=TunableTuple(track=TunableReference(description="""
                    The relationship track that is added to the relationship
                    between the two sims.
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RelationshipTrack',), pack_safe=True), value=Tunable(description="""
                    The relationship track is set to this value.
                    """, tunable_type=int, default=0))), 'relationship_bits': TunableSet(description="""
            A set of untracked relationship bits that are applied to the
            relationship between the two sims. These are bits that are provided
            outside of the relationship_track being set. E.g. everyone in the
            household should have the Has Met bit and the spouse should have the
            First Kiss bit.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',), pack_safe=True)), 'random_relationship_bits': TunableList(description="""
            A list of random relationship bits that can be applied.
            """, tunable=TunableList(description="""
                A list of relationship bits and weights that that relationship
                bit can be chosen to add.
                """, tunable=TunableTuple(description="""
                    A number of weighted relationship bits that have a chance
                    of being applied.
                    """, bit=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',), pack_safe=True), weight=TunableMultiplier.TunableFactory(description="""
                        A tunable list of tests and multipliers to apply to the 
                        weight of this relationship bit being applied.
                        """)))), '_apply_in_both_directions': Tunable(description="""
            If enabled, will apply these defaults to both sims in the
            relationship. Enable this if you have unidirectional bits
            or tracks that need to show up on both sims.
            """, tunable_type=bool, default=False), '_loots': TunableList(description="""
            A list of loot actions that will be applied to the actor and target sim, 
            after everything else is applied.
            If \"apply in both directions\" is checked, all loots will be applied to actor,
            and then all loots will be applied to target.
            """, tunable=TunableReference(description="""
                A loot to apply to the actor and target sim.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))}

    def apply(self, relationship, actor_sim_id, target_sim_id, bits_only=False):
        if not bits_only:
            try:
                affected_trackers = set()

                def _apply_data_to_tracker(tracker:RelationshipTrackTrackerBase, track:RelationshipTrack, value:float, sim_id_a:int, sim_id_b:int) -> None:
                    if tracker not in affected_trackers:
                        affected_trackers.add(tracker)
                        tracker.suppress_callback_setup_during_load = True
                        tracker.load_in_progress = True
                    relationship_track = tracker.get_statistic(track, True)
                    if relationship_track is None:
                        return
                    if relationship_track.get_value() < value:
                        tracker.set_value(track, value, apply_initial_modifier=True)
                    (old_bit, new_bit) = relationship_track.update_instance_data()
                    if old_bit is not None and old_bit is not new_bit:
                        relationship.remove_bit(sim_id_a, sim_id_b, old_bit)
                    if new_bit is not None and not relationship.has_bit(sim_id_a, new_bit):
                        relationship.add_relationship_bit(sim_id_a, sim_id_b, new_bit)
                    relationship_track.fixup_callbacks_during_load()

                for data in self.relationship_tracks:
                    track = data.track
                    value = data.value
                    tracker_actor = relationship.get_track_tracker(actor_sim_id, data.track)
                    _apply_data_to_tracker(tracker_actor, track, value, actor_sim_id, target_sim_id)
                    if self._apply_in_both_directions:
                        tracker_target = relationship.get_track_tracker(target_sim_id, data.track)
                        _apply_data_to_tracker(tracker_target, track, value, target_sim_id, actor_sim_id)
            finally:
                for affected_tracker in affected_trackers:
                    affected_tracker.suppress_callback_setup_during_load = False
                    affected_tracker.load_in_progress = False
        for bit in self.relationship_bits:
            relationship.add_relationship_bit(actor_sim_id, target_sim_id, bit)
        sim_info_manager = services.sim_info_manager()
        actor_sim_info = sim_info_manager.get(actor_sim_id)
        target_sim_info = sim_info_manager.get(target_sim_id)
        resolver = DoubleSimResolver(actor_sim_info, target_sim_info)
        for random_relationships in self.random_relationship_bits:
            weights = []
            for random_bit in random_relationships:
                weight = random_bit.weight.get_multiplier(resolver)
                if weight > 0:
                    weights.append((weight, random_bit.bit))
            if weights:
                selected_bit = sims4.random.weighted_random_item(weights)
                relationship.add_relationship_bit(actor_sim_id, target_sim_id, selected_bit)
        for loot in self._loots:
            loot.apply_to_resolver(resolver)
        if self._apply_in_both_directions:
            reverse_resolver = DoubleSimResolver(target_sim_info, actor_sim_info)
            for loot in self._loots:
                loot.apply_to_resolver(reverse_resolver)

class DefaultRelationshipInHousehold:
    RelationshipSetupMap = TunableMapping(description="""
        A mapping of the possible genealogy links in a family to the default 
        relationship values that we want to start our household members. 
        """, key_name='Family Link', key_type=TunableEnumEntry(description="""
            A genealogy link between the two Sims in the household.
            """, tunable_type=DefaultGenealogyLink, default=DefaultGenealogyLink.Roommate), value_name='Default Relationship Setup', value_type=TunableTestedList(description="""
            A list of relationship actions to apply.
            """, tunable_type=DefaultRelationship.TunableFactory()))
    SPECIES_TO_ROOMATE_LINK = TunableList(description="""
        Define what the \"roommate\" relationship, i.e. two Sims unrelated by
        blood or marriage within the same household translates to. For instance,
        two humans would use the regular \"Roommate\" link, but a human and a dog
        would use an \"owner/pet\" link.
        """, tunable=TunableTuple(description="""
            An entry that defines the \"roommate\" mapping for two Sims.
            """, species_actor=TunableEnumEntry(description="""
                The species of the actor Sim, i.e. the Sim that is going to own
                any applied bits.
                """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), species_target=TunableEnumEntry(description="""
                The species of the target Sim, i.e. the Sim that is going to be
                the target of any bit applied to the actor.
                """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), genealogy_link=TunableEnumEntry(description="""
                The default genealogy link to create between two Sims of the
                specified species.
                """, tunable_type=DefaultGenealogyLink, default=DefaultGenealogyLink.Roommate)))
    SPECIES_TO_FAMILY_MEMBER_LINK = TunableList(description="""
        Define what the \"family member\" relationship, i.e. two Sims related by
        blood or marriage within the same household translates to. For instance,
        humans would use the regular \"FamilyMember\" link, but dogs would use a
        dog specific link.
        
        It's assumed that the two sims involved are the same species.
        """, tunable=TunableTuple(description="""
            An entry that defines the \"family member\" mapping for two Sims.
            """, species=TunableEnumEntry(description="""
                The species of the family members.
                """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), genealogy_link=TunableEnumEntry(description="""
                The default genealogy link to create between two Sims of the
                specified species.
                """, tunable_type=DefaultGenealogyLink, default=DefaultGenealogyLink.FamilyMember)))

