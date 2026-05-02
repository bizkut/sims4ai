# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from family_tree.family_tree_service import FamilyTreeService
    from typing import *
from contextlib import contextmanager
from protocolbuffers import Commodities_pb2
from protocolbuffers.Consts_pb2 import MSG_SIM_MOOD_UPDATE
from buffs.tunable import TunableBuffReference
from event_testing.resolver import SingleSimResolver
from event_testing.test_events import TestEvent
from interactions.interaction_finisher import FinishingType
from interactions.utils.death import DeathTracker
from objects.components.state_references import TunableStateValueReference
from objects.game_object import GameObject
from objects.set_location_element import TunableTransform
from objects.system import create_object
from sims.baby.baby_tuning import BabyTuning
from sims.baby.baby_utils import replace_bassinet
from sims.sim_info_lod import SimInfoLODLevel
from sims.sim_info_mixin import HasSimInfoBasicMixin
from sims4.geometry import QtCircle
from sims4.math import Location
from sims4.tuning.tunable import TunableReference, TunableList, TunableMapping, TunableEnumEntry, TunableTuple, AutoFactoryInit, HasTunableSingletonFactory, OptionalTunable, Tunable
from sims4.utils import constproperty
from tag import Tag
from ui.ui_dialog_notification import UiDialogNotification, TunableUiDialogNotificationSnippet
from vfx import PlayEffect
import build_buy
import camera
import distributor
import distributor.ops
import placement
import services
import sims4
import tag
logger = sims4.log.Logger('Baby')

class _BabyRemovalMoment(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'notification': OptionalTunable(description="""
            If enabled, specify a notification to show when this moment is
            executed.
            """, tunable=TunableUiDialogNotificationSnippet(description="""
                The notification to show when this moment is executed.
                """)), 'vfx': OptionalTunable(description="""
            If enabled, play a visual effect when this moment is executed.
            """, tunable=PlayEffect.TunableFactory(description="""
                The visual effect to play when this moment is executed.
                """)), 'buff': OptionalTunable(description="""
            If enabled, specify a buff to apply to the baby's immediate family
            when this moment is executed.
            """, tunable=TunableBuffReference(description="""
                The buff to be applied to the baby's immediate family when this
                moment is executed.
                """)), 'empty_state': TunableStateValueReference(description="""
            The state to set on the empty bassinet after this moment is
            executed. This should control any reaction broadcasters that we
            might want to happen when this baby is no longer present.
            """, allow_none=True)}

    def execute_removal_moment(self, baby):
        baby.is_being_removed = True
        sim_info = baby.sim_info
        if self.notification is not None:
            dialog = self.notification(sim_info, SingleSimResolver(sim_info))
            dialog.show_dialog()
        if self.vfx is not None:
            vfx = self.vfx(baby)
            vfx.start()
        camera.focus_on_sim(baby, follow=False)
        sim_info_manager = services.sim_info_manager()
        if self.buff is not None:
            family_tree_service = services.family_tree_service()
            if family_tree_service is not None:
                for member_info in family_tree_service.get_immediate_family_sim_infos_gen(sim_info.id):
                    if member_info.lod != SimInfoLODLevel.MINIMUM:
                        member_info.add_buff_from_op(self.buff.buff_type, self.buff.buff_reason)
        baby.cancel_interactions_running_on_object(FinishingType.TARGET_DELETED, cancel_reason_msg='Baby is being removed.')
        empty_bassinet = replace_bassinet(sim_info, safe_destroy=True)
        if self.empty_state is not None:
            empty_bassinet.set_state(self.empty_state.state, self.empty_state)
        client = sim_info.client
        if client is not None:
            client.set_next_sim_or_none(only_if_this_active_sim_info=sim_info)
            client.selectable_sims.remove_selectable_sim_info(sim_info)
        sim_info.inject_into_inactive_zone(DeathTracker.DEATH_ZONE_ID, start_away_actions=False, skip_instanced_check=True, skip_daycare=True)
        sim_info.household.remove_sim_info(sim_info, destroy_if_empty_household=True)
        sim_info.transfer_to_hidden_household()
        sim_info.request_lod(SimInfoLODLevel.MINIMUM)

class Baby(GameObject, HasSimInfoBasicMixin):
    MAX_PLACEMENT_ATTEMPTS = 8
    BASSINET_EMPTY_STATE = TunableStateValueReference(description="""
        The state value for an empty bassinet.
        """)
    BASSINET_BABY_STATE = TunableStateValueReference(description="""
        The state value for a non-empty bassinet.
        """)
    BASSINET_BABY_TRAIT_STATES = TunableMapping(description="""
        Specify any object states that are determined by the baby's traits. For
        example, tune a state with a geometry state override to handle Alien
        babies having their own geometry state.
        """, key_type=TunableReference(description="""
            A trait that would cause babies to have a specific state..
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), value_type=TunableStateValueReference(description="""
            The state associated with this trait.
            """, pack_safe=True))
    DEFAULT_CORNER_POSTION_TOWARDS_CENTER_SCALE = Tunable(description="""
        This scale specifies how much the default spawn postion of infant
        should be pushed towards center. This applies only if the default 
        position is the corner.
        """, tunable_type=float, default=1.0)
    STATUS_STATE = TunableReference(description="""
        The state defining the overall status of the baby (e.g. happy, crying,
        sleeping). We use this because we need to reapply this state to restart
        animations after a load.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectState',))
    BABY_MOOD_MAPPING = TunableMapping(description="""
        From baby state (happy, crying, sleep) to in game mood.
        """, key_type=TunableStateValueReference(), value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.MOOD), class_restrictions=('Mood',)))
    BABY_AGE_UP = TunableTuple(description="""
        Multiple settings for baby age up moment.
        """, age_up_affordance=TunableReference(description="""
            The affordance to run when baby age up to kid.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions='SuperInteraction'), copy_states=TunableList(description="""
            The list of the state we want to copy from the original baby
            bassinet to the new bassinet to play idle.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')), idle_state_value=TunableReference(description="""
            The state value to apply on the new baby bassinet with the age up
            special idle animation/vfx linked.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), statistics_to_transfer=TunableList(description="""
            On aging up the baby, we will transfer this list of statistics from bassinet object to the aged up
            sim's sim info.
            """, tunable=TunableReference(description="""
                A statistic that will be transferred from the bassinet to the aged up sim's sim info.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), pack_safe=True)), infant_spawn_offset=TunableTransform(description="""
            The offset from the bassinet to the location where we spawn the aged up infant.
            """))
    BABY_PLACEMENT_TAGS = TunableList(description="""
        When trying to place a baby bassinet on the lot, we attempt to place it
        near other objects on the lot. Those objects are determined in priority
        order by this tuned list. It will try to place next to all objects of
        the matching types, before trying to place the baby in the middle of the
        lot, and then finally trying the mailbox. If all FGL placements fail, we
        put the baby into the household inventory.
        """, tunable=TunableEnumEntry(description="""
            Attempt to place the baby near objects with this tag set.
            """, tunable_type=Tag, default=Tag.INVALID))
    REMOVAL_MOMENT_STATES = TunableMapping(description="""
        A mapping of states to removal moments. When the baby is set to
        specified state, then the removal moment will execute and the object
        (and Sim) will be destroyed.
        """, key_type=TunableStateValueReference(description="""
            The state that triggers the removal moment.
            """, pack_safe=True), value_type=_BabyRemovalMoment.TunableFactory(description="""
            The moment that will execute when the specified state is triggered.
            """))
    FAILED_PLACEMENT_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        The notification to show if a baby could not be spawned into the world
        because FGL failed. This is usually due to the player cluttering their
        lot with objects. Token 0 is the baby.
        """)
    DEFAULT_QUADTREE_RADIUS = 0.1

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._sim_info = None
        self.state_component.state_trigger_enabled = False
        self.is_being_removed = False
        self.replacement_bassinet = None
        self._pending_removal_moment = None

    def get_delete_op(self, *args, **kwargs):
        if self.replacement_bassinet is not None:
            return distributor.ops.ObjectReplace(replacement_obj=self.replacement_bassinet)
        return super().get_delete_op(*args, **kwargs)

    def may_reserve(self, *args, **kwargs):
        if self.is_being_removed:
            return False
        return super().may_reserve(*args, **kwargs)

    def set_sim_info(self, sim_info):
        self._sim_info = sim_info
        if self._sim_info is not None:
            self.state_component.state_trigger_enabled = True
            self.enable_baby_state()

    @constproperty
    def is_bassinet():
        return True

    @property
    def sim_info(self):
        return self._sim_info

    @property
    def sim_id(self):
        if self._sim_info is not None:
            return self._sim_info.sim_id
        return self.id

    @property
    def infant_initial_location(self) -> 'Location':
        infant_initial_transform = sims4.math.Transform.concatenate(Baby.BABY_AGE_UP.infant_spawn_offset, self.transform)
        return Location(infant_initial_transform, self.routing_surface)

    def get_age_up_addordance(self):
        return Baby.BABY_AGE_UP.age_up_affordance

    def _transfer_statistics_to_sim_info(self):
        for stat in Baby.BABY_AGE_UP.statistics_to_transfer:
            tracker = self.get_tracker(stat)
            if not tracker is None:
                if not tracker.has_statistic(stat):
                    continue
                value = tracker.get_value(stat)
                self.sim_info.add_statistic(stat, value)

    @contextmanager
    def replacing_for_age_up(self):
        self.is_aging_up_baby = True
        try:
            yield None
        finally:
            self.is_aging_up_baby = False

    def replace_for_age_up(self, interaction=None):
        self._transfer_statistics_to_sim_info()
        self.geometry_state = 'babyOff'
        if interaction is not None:
            interaction.set_target(None)
        new_bassinet = create_object(self.definition)
        new_bassinet.location = self.location
        self.replacement_bassinet = new_bassinet
        new_bassinet.set_sim_info(self.sim_info)
        new_bassinet.copy_state_values(self, state_list=Baby.BABY_AGE_UP.copy_states)
        idle_state_value = Baby.BABY_AGE_UP.idle_state_value
        new_bassinet.set_state(idle_state_value.state, idle_state_value)
        if interaction is not None:
            interaction.set_target(new_bassinet)
        with self.replacing_for_age_up():
            self.destroy(source=self.sim_info, cause='Replacing bassinet for age up.')
        return new_bassinet

    def place_in_good_location(self, position=None, routing_surface=None):
        plex_service = services.get_plex_service()
        is_active_zone_a_plex = plex_service.is_active_zone_a_plex()

        def try_to_place_bassinet(position, routing_surface=None, **kwargs):
            starting_location = placement.create_starting_location(position=position, routing_surface=routing_surface)
            fgl_context = placement.create_fgl_context_for_object(starting_location, self, **kwargs)
            (translation, orientation, _) = fgl_context.find_good_location()
            if translation is not None and orientation is not None:
                if is_active_zone_a_plex and (routing_surface is None or plex_service.get_plex_zone_at_position(translation, routing_surface.secondary_id) is None):
                    return False
                else:
                    self.move_to(translation=translation, orientation=orientation)
                    if routing_surface is not None:
                        self.move_to(routing_surface=routing_surface)
                    return True
            return False

        if position is not None and try_to_place_bassinet(position, routing_surface=routing_surface):
            return True
        lot = services.active_lot()
        for tag in Baby.BABY_PLACEMENT_TAGS:
            for (attempt, obj) in enumerate(services.object_manager().get_objects_with_tag_gen(tag)):
                position = obj.position
                routing_surface = obj.routing_surface
                if lot.is_position_on_lot(position) and try_to_place_bassinet(position, routing_surface=routing_surface, max_distance=10):
                    return
                if attempt >= Baby.MAX_PLACEMENT_ATTEMPTS:
                    break
        position = lot.get_default_position(corner_towards_center_scale=self.DEFAULT_CORNER_POSTION_TOWARDS_CENTER_SCALE)
        if not try_to_place_bassinet(position):
            self.update_ownership(self.sim_info, make_sim_owner=False)
            if not build_buy.move_object_to_household_inventory(self):
                logger.error('Failed to place bassinet in household inventory.', owner='rmccord')
            if self.is_selectable:
                failed_placement_notification = Baby.FAILED_PLACEMENT_NOTIFICATION(self.sim_info, SingleSimResolver(self.sim_info))
                failed_placement_notification.show_dialog()

    def populate_localization_token(self, *args, **kwargs):
        if self.sim_info is not None:
            return self.sim_info.populate_localization_token(*args, **kwargs)
        logger.warn('self.sim_info is None in baby.populate_localization_token', owner='epanero', trigger_breakpoint=True)
        return super().populate_localization_token(*args, **kwargs)

    def enable_baby_state(self):
        if self._sim_info is None:
            return
        self.set_state(self.BASSINET_BABY_STATE.state, self.BASSINET_BABY_STATE)
        status_state = self.get_state(self.STATUS_STATE)
        self.set_state(status_state.state, status_state, force_update=True)
        for (trait, trait_state) in self.BASSINET_BABY_TRAIT_STATES.items():
            if self._sim_info.has_trait(trait):
                self.set_state(trait_state.state, trait_state)
        self._sim_info.Buffs.on_bassinet_ready_to_simulate()
        self._add_location_to_quadtree()

    def empty_baby_state(self):
        self.set_state(self.BASSINET_EMPTY_STATE.state, self.BASSINET_EMPTY_STATE)
        services.sim_quadtree().remove(self.id, placement.ItemType.SIM_POSITION, 0)

    def on_state_changed(self, state, old_value, new_value, from_init):
        super().on_state_changed(state, old_value, new_value, from_init)
        if self._sim_info is not None:
            sim_info_associated_baby = services.object_manager().get(self._sim_info.sim_id)
            if sim_info_associated_baby is None:
                pass
            elif sim_info_associated_baby.age is sim_info_associated_baby.age.BABY:
                if sim_info_associated_baby.id is not self.id:
                    self.baby_cloth = BabyTuning.get_baby_cloth_info(self._sim_info)
                else:
                    baby_skin_tone_op = distributor.ops.SetBabySkinTone((BabyTuning.get_baby_cloth_info(self._sim_info), self._sim_info.sim_id))
                    distributor.system.Distributor.instance().add_op(self._sim_info, baby_skin_tone_op)
                    services.get_event_manager().process_event(TestEvent.NewbornStateChanged, sim_info=self._sim_info, custom_keys=(new_value.guid64,))
        removal_moment = self.REMOVAL_MOMENT_STATES.get(new_value)
        if removal_moment is not None:
            if self._sim_info is not None:
                removal_moment.execute_removal_moment(self)
            else:
                self._pending_removal_moment = removal_moment
            return
        if self.manager is not None and new_value in self.BABY_MOOD_MAPPING:
            mood = self.BABY_MOOD_MAPPING[new_value]
            mood_msg = Commodities_pb2.MoodUpdate()
            mood_msg.sim_id = self.id
            mood_msg.mood_key = mood.guid64
            mood_msg.mood_intensity = 1
            distributor.shared_messages.add_object_message(self, MSG_SIM_MOOD_UPDATE, mood_msg, False)

    def load_object(self, object_data, **kwargs):
        self._sim_info = services.sim_info_manager().get(self.sim_id)
        super().load_object(object_data, **kwargs)
        if self._sim_info is not None:
            services.daycare_service().refresh_daycare_status(self._sim_info)

    def _validate_location(self):
        plex_service = services.get_plex_service()
        if not plex_service.is_active_zone_a_plex():
            return
        if plex_service.get_plex_zone_at_position(self.position, self.level) is not None:
            return
        self.place_in_good_location()

    def on_finalize_load(self):
        sim_info = services.sim_info_manager().get(self.sim_id)
        if sim_info is None or sim_info.household is not services.active_lot().get_household():
            replace_bassinet(sim_info, bassinet=self)
        else:
            self.set_sim_info(sim_info)
            self._validate_location()
            if self._pending_removal_moment is not None:
                self._pending_removal_moment.execute_removal_moment(self)
                self._pending_removal_moment = None
        super().on_finalize_load()

    def _add_location_to_quadtree(self):
        if self._sim_info is None:
            return
        quadtree_geometry = QtCircle(sims4.math.Vector2(self.position.x, self.position.z), self.DEFAULT_QUADTREE_RADIUS)
        services.sim_quadtree().insert(self, self.id, placement.ItemType.SIM_POSITION, quadtree_geometry, self.routing_surface, False, 0)

    def on_location_changed(self, old_location):
        super().on_location_changed(old_location)
        self._add_location_to_quadtree()

    def on_remove(self):
        services.sim_quadtree().remove(self.id, placement.ItemType.SIM_POSITION, 0)
        super().on_remove()

