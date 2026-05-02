# Decompiled with unpyc3
from __future__ import annotations
import sims
from family_tree.family_tree_forgery_service import FamilyTreeForgeryService
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from objects.game_object import GameObject
    from typing import *
from animation.animation_utils import flush_all_animations
from carry.carry_elements import CarryElementHelper
from element_utils import build_critical_section
from event_testing.resolver import DoubleSimResolver
from interactions.interaction_finisher import FinishingType
from interactions.utils.interaction_elements import XevtTriggeredElement
from objects import VisibilityState
from objects.object_creation import ObjectCreationMixin
from objects.object_telemetry import send_create_object_basic_extra_telemetry
from sims4.tuning.tunable import TunableList, OptionalTunable
from singletons import DEFAULT
from venues.venue_constants import NPCSummoningPurpose
from world.spawn_actions import TunableSpawnActionVariant
import element_utils
import services
import sims4.log
import sims4.telemetry
from interactions import ParticipantType, ParticipantTypeActorTargetSim, ParticipantTypeSingleSim, ParticipantTypeSingle
from interactions.utils.clone_sim_info_name_generator import TunableCloneSimInfoNameGeneratorVariant
from objects.slots import RuntimeSlot
from sims.household_enums import HouseholdChangeOrigin
from sims.pregnancy.pregnancy_tracker import PregnancyTracker
from sims.sim_info_lod import SimInfoLODLevel
from sims.sim_spawner import SimSpawner, SimCreator
from sims4.tuning.geometric import TunableDistanceSquared
from sims4.tuning.tunable import Tunable, TunableEnumEntry, TunableVariant, TunableFactory, TunableReference, HasTunableSingletonFactory, AutoFactoryInit
from singletons import EMPTY_SET
from tag import Tag
logger = sims4.log.Logger('Creation')

class ObjectCreationElement(XevtTriggeredElement, ObjectCreationMixin):
    USE_CANCEL_ON_DESTROY = 1
    CANCEL = 2
    CONTINUE = 3
    FACTORY_TUNABLES = {'cancel_on_destroy': Tunable(description="""
            If checked, the interaction will be canceled if object is destroyed
            due to placement failure or if destroy on placement failure is
            unchecked and the fallback fails.
            """, tunable_type=bool, default=True), 'cancel_on_inaccessible_placement': TunableVariant(description="""
            Specify what to do when an object is successfully created and placed, however it is placed in a location where
            it is no longer accessible as a participant.  (e.g. placed on household inventory)
            """, locked_args={'use_cancel_on_destroy_setting': USE_CANCEL_ON_DESTROY, 'yes': CANCEL, 'no': CONTINUE}, default='use_cancel_on_destroy_setting'), 'transient': Tunable(description="""
            If checked, the created object will be destroyed when the interaction ends.
            """, tunable_type=bool, default=False), 'set_to_invisible': Tunable(description="""
            If checked, the created object will be set to invisible when the 
            interaction ends.
            """, tunable_type=bool, default=False)}

    def __init__(self, interaction, *args, sequence=(), **kwargs):
        super().__init__(interaction, *args, sequence=sequence, **kwargs)
        self._definition_cache = None
        self._placement_failed = False
        self.initialize_helper(interaction.get_resolver())
        if self.transient:
            self.require_claim = True

    @property
    def definition(self):
        if self._definition_cache is None:
            self._definition_cache = super().definition
        return self._definition_cache

    @property
    def placement_failed(self):
        return self._placement_failed

    def create_object_in_sequence(self):
        self._place_object(self._object_helper.object)
        if self._placement_failed:
            if self.cancel_on_destroy:
                self.interaction.cancel(FinishingType.FAILED_TESTS, cancel_reason_msg='Cannot place object')
                return False
            return True
        created_object = self._object_helper.object
        if created_object.id == 0:
            if self.cancel_on_inaccessible_placement != ObjectCreationElement.CONTINUE and (self.cancel_on_inaccessible_placement == ObjectCreationElement.CANCEL or self.cancel_on_destroy):
                self.interaction.cancel(FinishingType.FAILED_TESTS, cancel_reason_msg='Cannot place object')
        else:
            if not self.transient:
                self._object_helper.claim()
            if self.set_to_invisible:
                created_object.visibility = VisibilityState(False)
        send_create_object_basic_extra_telemetry(self.interaction.guid64, created_object.definition.id)
        return True

    def _setup_created_object(self, created_object:'GameObject') -> 'None':
        self.interaction.object_create_helper = self._object_helper
        super()._setup_created_object(created_object)

    def _place_object(self, created_object):
        place_object = super()._place_object(created_object)
        if not place_object:
            self._placement_failed = True
        return place_object

    def _build_outer_elements(self, sequence):

        def set_carry_target(_):
            self.interaction.track = DEFAULT
            self.interaction.map_create_target(self.interaction.created_target)

        def enter_carry(timeline):
            carry_element_helper = CarryElementHelper(interaction=self.interaction, carry_target=self.interaction.created_target, carry_track=self.location.carry_track_override, owning_affordance=None, sequence=build_critical_section(sequence, flush_all_animations))
            result = yield from element_utils.run_child(timeline, carry_element_helper.enter_carry_while_holding())
            return result
            yield

        location_type = getattr(self.location, 'location', None)
        if location_type == self.CARRY:
            return self._object_helper.create(set_carry_target, enter_carry)
        else:
            return self._object_helper.create(sequence)

    def _do_behavior(self):
        self.create_object_in_sequence()

class _ActiveHouseholdFactory(TunableFactory):

    @staticmethod
    def factory(_):
        return services.active_household()

    FACTORY_TYPE = factory

class _ParticipantHouseholdFactory(TunableFactory):

    @staticmethod
    def factory(interaction, participant):
        sim = interaction.get_participant(participant)
        if sim is None:
            logger.error('_ParticipantHouseholdFactory: {} does not have participant {}', interaction, participant, owner='jjacobson')
            return
        return sim.household

    FACTORY_TYPE = factory

    def __init__(self, *args, **kwargs):
        super().__init__(participant=TunableEnumEntry(description="""
                The participant that will have their household used to put the
                sim into.
                """, tunable_type=ParticipantTypeActorTargetSim, default=ParticipantTypeActorTargetSim.Actor), **kwargs)

class _NoHousheoldFactory(TunableFactory):

    @staticmethod
    def factory(_):
        pass

    FACTORY_TYPE = factory

class _HiddenHouseholdFactory(TunableFactory):

    @staticmethod
    def factory(_):
        household = services.household_manager().create_household(services.get_first_client().account)
        household.set_to_hidden(family_funds=0)
        return household

    FACTORY_TYPE = factory

class _NewHouseholdFactory(TunableFactory):

    @staticmethod
    def factory(_):
        household = services.household_manager().create_household(services.get_first_client().account)
        return household

    FACTORY_TYPE = factory

class _BaseSimInfoSource(HasTunableSingletonFactory, AutoFactoryInit):

    def get_sim_infos_and_positions(self, resolver):
        raise NotImplementedError('Attempting to use the _BaseSimInfoSource base class, use sub-classes instead.')

    def _try_add_sim_info_to_household(self, sim_info, resolver, household, skip_household_check=False, reason=HouseholdChangeOrigin.UNKNOWN):
        if household is not None and (skip_household_check or household is not sim_info.household):
            if not household.can_add_sim_info(sim_info):
                logger.warn('create_sim_from_sim_info element on the interaction: {} could not add a new sim to the tuned household.', resolver.interaction)
                return False
            if sim_info.household is not household:
                old_household = sim_info.household
                old_household.remove_sim_info(sim_info, destroy_if_empty_household=True)
            household.add_sim_info_to_household(sim_info, reason=reason)
        return True

    def do_pre_spawn_behavior(self, sim_info, resolver, household, reason=HouseholdChangeOrigin.UNKNOWN):
        self._try_add_sim_info_to_household(sim_info, resolver, household, reason=reason)

    def do_post_spawn_behavior(self, sim_info, resolver, client_manager):
        client = client_manager.get_client_by_household_id(sim_info.household_id)
        if client is not None:
            client.add_selectable_sim_info(sim_info)

class _TargetedObjectResurrection(_BaseSimInfoSource):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant of the interaction against whom any relationship
            and genealogy tunables are applied.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'sim_info_subject': TunableEnumEntry(description="""
            The subject from which the Sim Info used to create the new Sim
            should be fetched.
            """, tunable_type=ParticipantType, default=ParticipantType.Object), 'resurrect': Tunable(description="""
            If checked, all Ghost traits are removed from the created Sim
            and its death type is cleared.

            If unchecked, this is a simple spawn operation.
            """, tunable_type=bool, default=True)}

    def get_sim_infos_and_positions(self, resolver, household):
        use_fgl = True
        stored_sim_info_object = resolver.get_participant(self.sim_info_subject)
        if stored_sim_info_object is None:
            return ()
        sim_info = stored_sim_info_object.get_stored_sim_info()
        if sim_info is None:
            return ()
        return ((sim_info, stored_sim_info_object.position, None, use_fgl),)

    def do_pre_spawn_behavior(self, sim_info, resolver, household, reason=HouseholdChangeOrigin.UNKNOWN):
        super().do_pre_spawn_behavior(sim_info, resolver, household, reason=reason)
        if self.resurrect:
            sims.ghost.Ghost.remove_ghost_from_sim(sim_info)

class _MassObjectResurrection(_BaseSimInfoSource):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant of the interaction that will have sims resurrected
            around their position.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'radius': TunableDistanceSquared(description="""
            The distance around a participant that will resurrect all of the
            dead sim objects.
            """, default=1), 'tag': TunableEnumEntry(description="""
            Tag the delineates an object that we want to resurrect sims
            from.
            """, tunable_type=Tag, default=Tag.INVALID)}

    def get_sim_infos_and_positions(self, resolver, household):
        use_fgl = True
        sim_infos_and_positions = []
        participant = resolver.get_participant(self.participant)
        position = participant.position
        for obj in services.object_manager().get_objects_with_tag_gen(self.tag):
            obj_position = obj.position
            distance_from_pos = obj_position - position
            if distance_from_pos.magnitude_squared() > self.radius:
                continue
            sim_info = obj.get_stored_sim_info()
            if sim_info is None:
                continue
            sim_infos_and_positions.append((sim_info, obj_position, None, use_fgl))
        return tuple(sim_infos_and_positions)

    def do_pre_spawn_behavior(self, sim_info, resolver, household, reason=HouseholdChangeOrigin.UNKNOWN):
        super().do_pre_spawn_behavior(sim_info, resolver, household, reason=reason)
        sims.ghost.Ghost.remove_ghost_from_sim(sim_info)

class _SlotSpawningSimInfoSource(_BaseSimInfoSource):

    class _SlotByName(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'slot_name': Tunable(description="""
                The exact name of a slot on the parent object.
                """, tunable_type=str, default='_ctnm_')}

        def get_slot_type_and_hash(self):
            return (None, sims4.hash_util.hash32(self.slot_name))

    class _SlotByType(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'slot_type': TunableReference(description="""
                A particular slot type in which the should spawn.
                """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE))}

        def get_slot_type_and_hash(self):
            return (self.slot_type, None)

    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant that is a sim that will be cloned
            Note: MUST be a sim. Use create object - clone object for non-sim objects.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'sim_spawn_slot': TunableVariant(description="""
            The slot on the parent object where the sim should spawn. This
            may be either the exact name of a bone on the parent object or a
            slot type, in which case the first empty slot of the specified type
            will be used. If None is chosen, then the sim will at or near
            the interaction target's location.
            """, by_name=_SlotByName.TunableFactory(), by_type=_SlotByType.TunableFactory()), 'spawn_location_participant': TunableEnumEntry(description="""
            The participant used for finding where to spawn the Sim.  Typically you want to leave this as object.

            Special cases include:
            - For self-interactions, Object will resolve to None.  This can be set to Actor if you want to spawn
            near the Sim running the interaction.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Object)}

    def __init__(self, sim_spawn_slot=None, **kwargs):
        super().__init__(sim_spawn_slot=sim_spawn_slot, **kwargs)
        self._slot_type = None
        self._bone_name_hash = None
        if sim_spawn_slot is not None:
            (self._slot_type, self._bone_name_hash) = sim_spawn_slot.get_slot_type_and_hash()

    def _get_position_and_location(self, spawning_object, resolver):
        (position, location) = (None, None)
        if self._slot_type is not None:
            for runtime_slot in spawning_object.get_runtime_slots_gen(slot_types={self._slot_type}, bone_name_hash=self._bone_name_hash):
                location = runtime_slot.location
        elif self._bone_name_hash is not None:
            runtime_slot = RuntimeSlot(spawning_object, self._bone_name_hash, EMPTY_SET, False)
            if runtime_slot is not None:
                location = runtime_slot.location
        else:
            location = spawning_object.location
        if location is not None:
            location = sims4.math.Location(location.world_transform, spawning_object.routing_surface, slot_hash=location.slot_hash)
            position = location.transform.translation
        return (position, location)

    def _get_spawning_object(self, resolver):
        spawning_object = resolver.get_participant(self.spawn_location_participant)
        if spawning_object is not None and spawning_object.is_sim:
            spawning_object = spawning_object.get_sim_instance()
        return spawning_object

class _CloneSimInfoSource(_SlotSpawningSimInfoSource):
    FACTORY_TUNABLES = {'force_fgl': Tunable(description="""
            Normally, FGL will only be invoked if no spawning position is found.  Use this tunable to force
            FGL to run. e.g. Cloning spell uses caster Sim's position as a spawning position.  In that case,
            we still want to force FGL so the clone spawns near that Sim rather than directly on top of the Sim. 
            """, tunable_type=bool, default=False), 'first_name_generation': TunableCloneSimInfoNameGeneratorVariant(description="""
            How the clone's first name is generated
            """, default='random'), 'last_name_generation': TunableCloneSimInfoNameGeneratorVariant(description="""
            How the clone's last name is generated
            """, default='from_source')}

    def _ensure_parental_lineage_exists(self, source_sim_info, clone_sim_info):
        clone_sim_info.genealogy.set_parent_of_parentless_siblings(source_sim_info)

    def _create_clone_sim_info(self, source_sim_info, resolver, household):
        first_name = self.first_name_generation.get_first_name(source_sim_info)
        last_name = self.last_name_generation.get_last_name(source_sim_info)
        sim_creator = SimCreator(gender=source_sim_info.gender, age=source_sim_info.age, first_name=first_name, last_name=last_name, traits=source_sim_info.trait_tracker.equipped_traits)
        (sim_info_list, _) = SimSpawner.create_sim_infos((sim_creator,), household=household, account=source_sim_info.account, generate_deterministic_sim=True, creation_source='cloning', skip_adding_to_household=True)
        clone_sim_info = sim_info_list[0]
        source_sim_proto = source_sim_info.save_sim(for_cloning=True)
        clone_sim_id = clone_sim_info.sim_id
        clone_first_name = clone_sim_info._base.first_name
        clone_last_name = clone_sim_info._base.last_name
        clone_breed_name = clone_sim_info._base.breed_name
        clone_first_name_key = clone_sim_info._base.first_name_key
        clone_last_name_key = clone_sim_info._base.last_name_key
        clone_full_name_key = clone_sim_info._base.full_name_key
        clone_breed_name_key = clone_sim_info._base.breed_name_key
        clone_sim_info.load_sim_info(source_sim_proto, is_clone=True, default_lod=SimInfoLODLevel.FULL)
        clone_sim_info.sim_id = clone_sim_id
        clone_sim_info._base.first_name = clone_first_name
        clone_sim_info._base.last_name = clone_last_name
        clone_sim_info._base.breed_name = clone_breed_name
        clone_sim_info._base.first_name_key = clone_first_name_key
        clone_sim_info._base.last_name_key = clone_last_name_key
        clone_sim_info._base.full_name_key = clone_full_name_key
        clone_sim_info._base.breed_name_key = clone_breed_name_key
        clone_sim_info._household_id = household.id
        if not self._try_add_sim_info_to_household(clone_sim_info, resolver, household, skip_household_check=True, reason=HouseholdChangeOrigin.CLONING):
            return
        source_trait_tracker = source_sim_info.trait_tracker
        clone_trait_tracker = clone_sim_info.trait_tracker
        for trait in clone_trait_tracker.personality_traits:
            if not source_trait_tracker.has_trait(trait):
                clone_sim_info.remove_trait(trait)
        for trait in clone_trait_tracker.gender_option_traits:
            if not source_trait_tracker.has_trait(trait):
                clone_sim_info.remove_trait(trait)
        correct_aspiration_trait = clone_sim_info.primary_aspiration.primary_trait
        for trait in tuple(clone_trait_tracker.aspiration_traits):
            if trait is not correct_aspiration_trait:
                clone_sim_info.remove_trait(trait)
        source_sim_info.relationship_tracker.create_relationship(clone_sim_info.sim_id)
        source_sim_info.relationship_tracker.add_relationship_score(clone_sim_info.sim_id, 1)
        self._ensure_parental_lineage_exists(source_sim_info, clone_sim_info)
        clone_sim_info.set_default_data()
        family_tree_service = services.family_tree_service()
        family_tree_service.set_genealogy_bits([clone_sim_info])
        clone_sim_info.save_sim()
        household.save_data()
        if not household.is_active_household:
            clone_sim_info.request_lod(SimInfoLODLevel.BASE)
        clone_sim_info.resend_physical_attributes()
        clone_sim_info.relationship_tracker.clean_and_send_remaining_relationship_info()
        return clone_sim_info

    def do_pre_spawn_behavior(self, sim_info, resolver, household, reason=HouseholdChangeOrigin.UNKNOWN):
        pass

    def get_sim_infos_and_positions(self, resolver, household):
        use_fgl = False
        sim_info = resolver.get_participant(self.participant)
        clone_sim_info = self._create_clone_sim_info(sim_info, resolver, household)
        if clone_sim_info is None:
            return ()
        (position, location) = (None, None)
        spawning_object = self._get_spawning_object(resolver)
        if spawning_object is not None:
            (position, location) = self._get_position_and_location(spawning_object, resolver)
            use_fgl = self.force_fgl or position is None
        return ((clone_sim_info, position, location, use_fgl),)

    def do_post_spawn_behavior(self, sim_info, resolver, client_manager):
        super().do_post_spawn_behavior(sim_info, resolver, client_manager)
        sim_info.commodity_tracker.set_all_commodities_to_best_value(visible_only=True)

class _SimFilterSimInfoSource(_SlotSpawningSimInfoSource):
    FACTORY_TUNABLES = {'filter': TunableReference(description="""
            Sim filter that is used to create or find a Sim that matches
            this filter request.
            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))}

    def get_sim_filter_gsi_name(self):
        return str(self)

    def get_sim_infos_and_positions(self, resolver, household):
        use_fgl = True
        sim_info = resolver.get_participant(self.participant)
        filter_result = services.sim_filter_service().submit_matching_filter(sim_filter=self.filter, requesting_sim_info=sim_info, allow_yielding=False, gsi_source_fn=self.get_sim_filter_gsi_name)
        if not filter_result:
            return ()
        (position, location) = (None, None)
        spawning_object = self._get_spawning_object(resolver)
        if spawning_object is not None:
            (position, location) = self._get_position_and_location(spawning_object, resolver)
            use_fgl = position is None
        return ((filter_result[0].sim_info, position, location, use_fgl),)

class _SimTemplateSimInfoSource(_SlotSpawningSimInfoSource):
    FACTORY_TUNABLES = {'template': TunableReference(description="""
            The template to use.
            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE), class_restrictions=('TunableSimTemplate',)), 'force_fgl': Tunable(description=""" 
            If checked, find the first good location from the spawn location participant.
            """, tunable_type=bool, default=False)}

    def get_sim_infos_and_positions(self, resolver, household):
        sim_creator = self.template.sim_creator
        (sim_info_list, _) = SimSpawner.create_sim_infos((sim_creator,), sim_name_type=sim_creator.sim_name_type, creation_source='filter: Creation: {}'.format(self.template.__name__), household=household)
        self.template.add_template_data_to_sim(sim_info_list[0], sim_creator=sim_creator)
        (position, location) = (None, None)
        use_fgl = False
        spawning_object = self._get_spawning_object(resolver)
        if spawning_object is not None:
            (position, location) = self._get_position_and_location(spawning_object, resolver)
            use_fgl = self.force_fgl or position is None
        return ((sim_info_list[0], position, location, use_fgl),)

class _GenalogySetAsChild(HasTunableSingletonFactory):

    def __call__(self, actor_sim_info, created_sim_info):
        created_sim_info.last_name = SimSpawner.get_last_name(actor_sim_info.last_name, created_sim_info.gender, created_sim_info.species)
        parent_a = actor_sim_info
        parent_b = services.sim_info_manager().get(parent_a.spouse_sim_id)
        for relation_sim_id in created_sim_info.get_family_sim_ids_gen():
            relation_info = services.sim_info_manager().get(relation_sim_id)
            relation_info.relationship_tracker.destroy_relationship(created_sim_info.sim_id)
        created_sim_info.relationship_tracker.destroy_all_relationships()
        created_sim_info.genealogy.clear_parent_relations()
        PregnancyTracker.initialize_sim_info(created_sim_info, parent_a, parent_b)

class _GenalogySetAsSecretChild(_GenalogySetAsChild):

    def __call__(self, actor_sim_info, created_sim_info):
        super(_GenalogySetAsSecretChild, self).__call__(actor_sim_info, created_sim_info)
        ft_forgery_service = services.family_tree_forgery_service()
        if ft_forgery_service is None:
            return
        ft_forgery_service.apply_secret_child_forgery(created_sim_info.sim_id, actor_sim_info.sim_id, None, actor_sim_info.spouse_sim_id)

class SimCreationElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'sim_info_source': TunableVariant(description="""
            The source of the sim_info and position data for the sims to be
            created.
            """, targeted=_TargetedObjectResurrection.TunableFactory(), mass_object=_MassObjectResurrection.TunableFactory(), clone_a_sim=_CloneSimInfoSource.TunableFactory(), sim_filter=_SimFilterSimInfoSource.TunableFactory(), sim_template=_SimTemplateSimInfoSource.TunableFactory(), default='targeted'), 'household_option': TunableVariant(description="""
            The household that the created sim should be put into.
            """, active_household=_ActiveHouseholdFactory(), participant_household=_ParticipantHouseholdFactory(), no_household=_NoHousheoldFactory(), hidden_household=_HiddenHouseholdFactory(), new_household=_NewHouseholdFactory(), default='participant_household'), 'spawn_action': TunableSpawnActionVariant(description="""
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
            """, set_as_child=_GenalogySetAsChild.TunableFactory(), locked_args={'no_action': None}, default='no_action'), 'pre_spawn_loot': TunableList(description="""
            List of loot actions to apply to the created sim info before it is
            spawned.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))}

    def _apply_relationship_bits(self, actor_sim_info, created_sim_info):
        for rel_bit in self.relationship_bits_to_add:
            actor_sim_info.relationship_tracker.add_relationship_bit(created_sim_info.sim_id, rel_bit, force_add=True)

    def _do_behavior(self):
        resolver = self.interaction.get_resolver()
        target_participant = resolver.get_participant(self.sim_info_source.participant)
        household = self.household_option(self.interaction)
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

