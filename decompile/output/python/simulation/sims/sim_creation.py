# Decompiled with unpyc3
import services
import sims4
from event_testing.resolver import DoubleSimResolver
from interactions.utils.creation import _SimFilterSimInfoSource, _SimTemplateSimInfoSource, _GenalogySetAsChild, _GenalogySetAsSecretChild
from interactions.utils.loot_basic_op import BaseLootOperation
from sims.household_enums import HouseholdChangeOrigin
from sims.sim_spawner import SimSpawner
from sims4.tuning.tunable import TunableVariant, TunableList, TunableReference, TunableEnumEntry, OptionalTunable
from venues.venue_constants import NPCSummoningPurpose
from world.spawn_actions import TunableSpawnActionVariant
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *

class CreateSimLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'sim_info_source': TunableVariant(description="""
            The source of the sim_info and position data for the sims to be
            created.
            Household will be Participant's household and Participant will be the parent if genealogy is set
            """, sim_filter=_SimFilterSimInfoSource.TunableFactory(), sim_template=_SimTemplateSimInfoSource.TunableFactory(), default='sim_filter'), 'spawn_action': TunableSpawnActionVariant(description="""
            Define the methods to show the Sim after spawning on the lot. This
            defaults to fading the Sim in, but can be a specific interaction or
            an animation.
            """), 'relationship_bits_to_add': TunableList(description="""
            A list of relationship bits to add between the source sim
            and the created sim.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True)), 'set_summoning_purpose': OptionalTunable(description="""
            If enabled this will trigger the summon NPC situation depending
            on the summoning purpose type set.  This should be tuned when
            we create Sims and don't add them into the active household.
            """, tunable=TunableEnumEntry(description="""
                The purpose that is used to summon the sim to the lot.  
                Defined in venue tuning.
                """, tunable_type=NPCSummoningPurpose, default=NPCSummoningPurpose.DEFAULT)), 'set_genealogy': TunableVariant(description="""
            Genealogy option to set on the created Sim.   
            Example: Setting a child of a family.
            """, set_as_child=_GenalogySetAsChild.TunableFactory(), set_as_secret_child=_GenalogySetAsSecretChild.TunableFactory(), locked_args={'no_action': None}, default='no_action'), 'pre_spawn_loot': TunableList(description="""
            List of loot actions to apply to the created sim info before it is
            spawned.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'locked_args': {'subject': None, 'subject_filter_tests': None}}

    def __init__(self, sim_info_source, spawn_action, relationship_bits_to_add, set_summoning_purpose, set_genealogy, pre_spawn_loot, **kwargs):
        super().__init__(**kwargs)
        self.pre_spawn_loot = pre_spawn_loot
        self.set_genealogy = set_genealogy
        self.set_summoning_purpose = set_summoning_purpose
        self.relationship_bits_to_add = relationship_bits_to_add
        self.spawn_action = spawn_action
        self.sim_info_source = sim_info_source

    def _apply_relationship_bits(self, actor_sim_info, created_sim_info):
        for rel_bit in self.relationship_bits_to_add:
            actor_sim_info.relationship_tracker.add_relationship_bit(created_sim_info.sim_id, rel_bit, force_add=True)

    def _apply_to_subject_and_target(self, subject, target, resolver):
        target_participant = resolver.get_participant(self.sim_info_source.participant)
        household = target_participant.household
        client_manager = services.client_manager()
        for (sim_info, position, location, use_fgl) in self.sim_info_source.get_sim_infos_and_positions(resolver, household):
            if target_participant is not None:
                self._apply_relationship_bits(target_participant, sim_info)
            resolver = DoubleSimResolver(sim_info, target_participant)
            for loot in self.pre_spawn_loot:
                loot.apply_to_resolver(resolver)
            self.sim_info_source.do_pre_spawn_behavior(sim_info, resolver, household, reason=HouseholdChangeOrigin.CREATION_BASIC_EXTRA)
            SimSpawner.spawn_sim(sim_info, position, spawn_action=self.spawn_action, sim_location=location, use_fgl=use_fgl)
            if self.set_summoning_purpose is not None:
                services.current_zone().venue_service.active_venue.summon_npcs((sim_info,), self.set_summoning_purpose)
            if self.set_genealogy is not None and target_participant is not None:
                self.set_genealogy(target_participant, sim_info)
            self.sim_info_source.do_post_spawn_behavior(sim_info, resolver, client_manager)
        return True

