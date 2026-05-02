# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.game_object import GameObject
import itertools
from crafting.crafting_tunable import CraftingTuning
from protocolbuffers import SimObjectAttributes_pb2 as protocols
import alarms
import caches
import clock
import collections
import enum
import event_testing
import gsi_handlers
import objects
import operator
import placement
import random
import services
import sims4.log
import weakref
from animation.awareness.awareness_tuning import AwarenessSourceRequest
from animation.focus.focus_score import TunableFocusScoreVariant
from animation.tunable_animation_overrides import TunableAnimationObjectOverrides
from audio.object_voice_actor_state import SetObjectVoiceActorState
from audio.primitive import TunablePlayAudio
from autonomy.autonomy_modifier import TunableAutonomyModifier, AutonomyModifier
from broadcasters.broadcaster_request import BroadcasterRequest
from broadcasters.environment_score.environment_score_state import EnvironmentScoreState
from collections import defaultdict
from crafting.change_painting_state import ChangePaintingState
from drama_scheduler.drama_node_tests import FestivalRunningTest, NextFestivalTest
from element_utils import CleanupType, build_element
from element_utils import build_critical_section_with_finally
from event_testing import test_events
from event_testing.resolver import SingleObjectResolver, DoubleObjectResolver
from event_testing.tests import TunableTestSet
from graph_algos import topological_sort
from interactions import ParticipantType
from interactions.base.picker_tunables import TunableBuffWeightMultipliers
from interactions.utils.audio import ApplyAudioEffect
from interactions.utils.display_mixin import get_display_mixin
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.loot_ops import LockDoor, UnlockDoor
from interactions.utils.periodic_loot_op import PeriodicLootOperation
from interactions.utils.success_chance import SuccessChance
from interactions.utils.tunable_icon import TunableIcon
from objects import TunableVisibilityState, TunableGeometryState, TunableMaterialState, TunableMaterialVariant, PaintingState, PuzzleState, TunableModelSuiteStateIndex
from objects.client_object_mixin import ClientObjectMixin
from objects.collection_manager import ObjectCollectionData
from objects.components import Component, componentmethod, componentmethod_with_fallback, ComponentPriority
from objects.components.needs_state_value import NeedsStateValue
from objects.components.state_change import StateChange
from objects.components.state_references import TunableStateValueReference, TunablePackSafeStateValueReference, TunableStateTypeReference
from objects.components.types import STATE_COMPONENT, CANVAS_COMPONENT, FLOWING_PUDDLE_COMPONENT, VIDEO_COMPONENT, LIGHTING_COMPONENT, FOOTPRINT_COMPONENT, MANNEQUIN_COMPONENT, FOCUS_COMPONENT, STEREO_COMPONENT
from objects.components.video import RESOURCE_TYPE_VP6
from objects.fire.set_fire_state import SetFireState
from objects.glow import Glow
from objects.helpers.user_footprint_helper import UserFootprintHelper
from objects.hovertip import TooltipFieldsComplete
from objects.mixins import InstancedSuperAffordanceProviderMixin
from objects.object_enums import ResetReason
from objects.object_telemetry import send_state_change_telemetry
from objects.set_slots_state import SetSlotsState
from objects.visibility.visibility_enums import VisibilityFlags
from objects.wind.wind_tuning import WindSpeedEffect
from routing import SurfaceType
from routing.route_events.route_event_provider import RouteEventProviderRequest
from routing.walkstyle.walkstyle_request import WalkStyleRequest
from server.live_drag_operations import LiveDragStateOperation
from sims import household_utilities
from sims.household_utilities.utility_operations import UtilityModifierState
from sims.suntan.suntan_tuning import ChangeTanLevel
from sims4.callback_utils import CallableList
from sims4.localization import TunableLocalizedString
from sims4.math import MAX_FLOAT
from sims4.random import random_chance, weighted_random_item
from sims4.resources import Types
from sims4.tuning.instances import TuningBlueprintBase, TunedInstanceMetaclass, TuningClassMixin
from sims4.tuning.tunable import TunableEnumEntry, TunableVariant, Tunable, OptionalTunable, TunableTuple, TunableMapping, TunableReference, TunableInterval, TunableList, TunableResourceKey, HasTunableFactory, TunableRange, TunableFactory, HasTunableSingletonFactory, AutoFactoryInit, TunableColor, TunableSimMinute, TunablePercent, TunableSet, TunableEnumFlags, TunablePackSafeReference
from sims4.tuning.tunable_hash import TunableStringHash32
from sims4.unified_keys_dict import UnifiedKeysDict
from sims4.utils import classproperty, Result, strformatter, blueprintmethod, blueprintproperty
from singletons import DEFAULT, UNSET
from situations.situation_guest_list import SituationGuestList
from snippets import TunableColorSnippet
from statistics.statistic_ops import ObjectStatisticChangeOp, TunableStatisticChange, StatisticOperation
from tag import TunableTags
from tunable_multiplier import TunableMultiplier
from tunable_utils.tunable_model import TunableModelOrDefault
from vfx import PlayMultipleEffects, PlayEffect
from vfx.vfx_state import PlayEffectState
from sims4.tuning.tunable_base import GroupNames
DEFAULT_SCALE = 1
logger = sims4.log.Logger('StateComponent')

def get_supported_state(definition):
    state_component_tuning = definition.cls._components.state
    if state_component_tuning is None:
        return
    supported_states = set()
    tuning_states = set()
    for state in state_component_tuning.states:
        tuning_states.add(state.default_value)
    for tuned_state_value in tuning_states:
        if hasattr(tuned_state_value, 'state'):
            supported_states.add(tuned_state_value.state)
        else:
            state_from_list = None
            for weighted_state in tuned_state_value:
                state_value = weighted_state.state
                if state_from_list is None:
                    state_from_list = state_value.state
                    supported_states.add(state_value.state)
                elif state_from_list != state_value.state:
                    logger.error("Random state value {} on object {}, does'nt match the other states inside the random list.", state_value, definition, owner='camilogarcia')
    return supported_states

class OptionalTunableClientStateChangeItem(OptionalTunable):

    def __init__(self, tunable, **kwargs):
        super().__init__(disabled_value=UNSET, disabled_name='leave_unchanged', enabled_name='apply_new_value', tunable=tunable, **kwargs)

class OptionalTunableClientStateChangeItemWithDisable(OptionalTunable):

    def __init__(self, tunable, tunable_disabled_name=None, tunable_enabled_name=None, **kwargs):
        if tunable_disabled_name is None:
            tunable_disabled_name = 'No {}'.format(tunable)
        if tunable_enabled_name is None:
            tunable_enabled_name = str(tunable)
        super().__init__(disabled_value=UNSET, disabled_name='leave_unchanged', enabled_name='apply_new_value', tunable=OptionalTunable(tunable=tunable, disabled_name=tunable_disabled_name, enabled_name=tunable_enabled_name), **kwargs)

class _StatisticStateModifierValue:

    @classmethod
    def is_valid_modifier(cls, modifier):
        raise NotImplementedError

class _ModifierValueWithMultipliers(HasTunableSingletonFactory, AutoFactoryInit, _StatisticStateModifierValue):
    FACTORY_TUNABLES = {'value': TunableMultiplier.TunableFactory(description="""
            A base value and a list of multipliers to add to the modifier. 
            """)}

    @classmethod
    def is_valid_modifier(cls, modifier):
        if modifier.value.base_value == 0:
            return False
        return True

    def __call__(self, obj):
        resolver = SingleObjectResolver(obj)
        return self.value.get_multiplier(resolver)

class _BasicModifierValue(HasTunableSingletonFactory, AutoFactoryInit, _StatisticStateModifierValue):
    FACTORY_TUNABLES = {'value': Tunable(description="""
            A basic float that will be added to the modifier.
            """, tunable_type=float, default=0)}

    @classmethod
    def is_valid_modifier(cls, modifier):
        if modifier.value == 0:
            return False
        return True

    def __call__(self, obj):
        return self.value

class _TileCountModifierValue(HasTunableSingletonFactory, AutoFactoryInit, _StatisticStateModifierValue):
    FACTORY_TUNABLES = {'multiplier': Tunable(description="""
            A multiplier to the tile count.
            """, tunable_type=float, default=1)}

    @classmethod
    def is_valid_modifier(cls, modifier):
        if modifier.multiplier == 0:
            return False
        return True

    def __call__(self, obj):
        lot = services.active_lot()
        return lot.tile_count*self.multiplier

class StatisticModifierList(HasTunableFactory, AutoFactoryInit):

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, periodic_statistic_change=None, lot_statistic_modifiers=(), lot_level_statistic_modifiers=(), **kwargs):

        def error_str(type, stat):
            return str("A {} modifier is tuned with a zero value for stat {} on {}. This doesn't do anything. The correct way to reset a stat modifier from a different state value is to tune 'apply new value' under autonomy modifiers and set the value as 'no statistic to apply'.".format(type, stat, instance_class))

        if periodic_statistic_change is not None:
            operations = periodic_statistic_change.operations
            if not operations:
                return
            for stat_op in operations:
                if stat_op.get_value() == 0:
                    logger.error(error_str('periodic stat change', stat_op.stat))
        for lot_modifier in lot_statistic_modifiers:
            modifier = lot_modifier.modifier
            if not modifier.is_valid_modifier(modifier):
                logger.error(error_str('lot statistic modifier', lot_modifier.statistic))
        for lot_level_modifier in lot_level_statistic_modifiers:
            modifier = lot_level_modifier.modifier
            if not modifier.is_valid_modifier(modifier):
                logger.error(error_str('lot level statistic modifier', lot_level_modifier.statistic))

    FACTORY_TUNABLES = {'autonomy_modifiers': TunableList(description="""
            List of possible Modifiers that may happen when a statistic gets 
            hit, this will modify the objects statistics behavior.
            """, tunable=TunableAutonomyModifier(locked_args={'relationship_multipliers': None})), 'periodic_statistic_change': TunableTuple(description="""
            The stat change apply on the target within the state value.
            """, interval=TunableSimMinute(description="""
                The number of sim minutes in between each application of the tuned operations.
                Note: This operation sets an alarm, which has performance implications,
                so please see a GPE before setting to a number lower than 5 mins.
                """, default=60), operations=TunableList(tunable=ObjectStatisticChangeOp.TunableFactory())), 'lot_statistic_modifiers': TunableList(description="""
            A list of continuous statistic modifiers to apply on the lot.
            """, tunable=TunableTuple(statistic=TunableReference(description="""
                    The statistic to be modified by the state.
                    """, manager=services.get_instance_manager(Types.STATISTIC), pack_safe=True), modifier=TunableVariant(description="""
                    The value to add to the modifier. Can be negative.
                    """, basic_value=_BasicModifierValue.TunableFactory(description="""
                        A basic float that will be added to the modifier.
                        """), tile_count=_TileCountModifierValue.TunableFactory(description="""
                        Modify the statistic based on the tile count of the lot.  If the user enters build buy we will
                        not recalculate this value.
                        """), multipliers=_ModifierValueWithMultipliers.TunableFactory(description="""
                        A base value and a list of multipliers to add to the modifier. 
                        """), default='basic_value'))), 'lot_level_statistic_modifiers': TunableList(description="""
            A list of continuous statistic modifiers to apply on the object's
            lot level.
            """, tunable=TunableTuple(statistic=TunableReference(description="""
                    The statistic to be modified by the state.
                    """, manager=services.get_instance_manager(Types.STATISTIC), pack_safe=True), modifier=TunableVariant(description="""
                    The value to add to the modifier. Can be negative.
                    """, basic_value=_BasicModifierValue.TunableFactory(description="""
                        A basic float that will be added to the modifier.
                        """), multipliers=_ModifierValueWithMultipliers.TunableFactory(description="""
                        A base value and a list of multipliers to add to the modifier. 
                        """), default='basic_value'))), 'verify_tunable_callback': _verify_tunable_callback}

    def __init__(self, target, **kwargs):
        super().__init__(**kwargs)
        self.target = target
        self.handles = []
        self.lot_handles = []
        self.lot_level_handles = []
        self._alarm_handle = None
        self._operations_on_alarm = []

    def start(self):
        self.target.add_statistic_component()
        for modifier in self.autonomy_modifiers:
            self.handles.append(self.target.add_statistic_modifier(modifier))
        self._start_statistic_gains()
        self._start_lot_statistic_gains()
        self._start_lot_level_statistic_gains()

    def stop(self, *_, **__):
        self.target.add_statistic_component()
        for handle in self.handles:
            self.target.remove_statistic_modifier(handle)
        self._end_statistic_gains()
        if self.lot_handles:
            lot = services.active_lot()
            for lot_handle in self.lot_handles:
                lot.remove_statistic_modifier(lot_handle)
        if self.lot_level_handles:
            lot = services.active_lot()
            lot_level = lot.get_lot_level_instance(self.target.routing_surface.secondary_id)
            if lot_level is not None:
                for handle in self.lot_level_handles:
                    lot_level.remove_statistic_modifier(handle)

    def _start_lot_level_statistic_gains(self):
        if not self.lot_level_statistic_modifiers:
            return
        lot = services.active_lot()
        lot_level = lot.get_lot_level_instance(self.target.routing_surface.secondary_id)
        if lot_level is None:
            return
        modifiers_to_apply = defaultdict(float)
        for modifier in self.lot_level_statistic_modifiers:
            modifiers_to_apply[modifier.statistic] += modifier.modifier(self.target)
        lot_level.add_statistic_component()
        for (statistic, modifier_value) in modifiers_to_apply.items():
            if modifier_value == 0:
                continue
            modifier = AutonomyModifier(statistic_modifiers={statistic: modifier_value})
            self.lot_level_handles.append(lot_level.add_statistic_modifier(modifier))

    def _start_lot_statistic_gains(self):
        if not self.lot_statistic_modifiers:
            return
        lot = services.active_lot()
        modifiers_to_apply = defaultdict(float)
        for modifier in self.lot_statistic_modifiers:
            modifiers_to_apply[modifier.statistic] += modifier.modifier(self.target)
        lot.add_statistic_component()
        for (statistic, modifier_value) in modifiers_to_apply.items():
            if modifier_value == 0:
                continue
            autonomy_modifier = AutonomyModifier(statistic_modifiers={statistic: modifier_value})
            self.lot_handles.append(lot.add_statistic_modifier(autonomy_modifier))

    def _start_statistic_gains(self):
        periodic_mods = {}
        interval = self.periodic_statistic_change.interval
        operations = self.periodic_statistic_change.operations
        inv_interval = 1/interval
        if operations:
            for stat_op in operations:
                stat = stat_op.stat
                if stat is not None and stat.continuous:
                    if stat not in periodic_mods.keys():
                        periodic_mods[stat] = 0
                    mod_per_sec = stat_op.get_value()*inv_interval
                    periodic_mods[stat] += mod_per_sec
                else:
                    self._operations_on_alarm.append(stat_op)
        auto_mod = AutonomyModifier(statistic_modifiers=periodic_mods)
        handle = self.target.add_statistic_modifier(auto_mod)
        self.handles.append(handle)
        time_span = clock.interval_in_sim_minutes(interval)
        if self._operations_on_alarm:
            self._alarm_handle = alarms.add_alarm(self, time_span, self._do_gain, repeating=True)
        return True

    def _end_statistic_gains(self):
        if self._alarm_handle is not None:
            alarms.cancel_alarm(self._alarm_handle)
            self._alarm_handle = None

    def _do_gain(self, _):
        for statistic_op in self._operations_on_alarm:
            statistic_op.apply_to_object(self.target)

class LotStatisticModifierList(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'statistic_changes': TunableList(description="""
            statistic changes to apply to lot when state gets set
            """, tunable=ObjectStatisticChangeOp.TunableFactory())}

    def __init__(self, target, **kwargs):
        super().__init__(**kwargs)
        self.target = target

    def start(self):
        current_zone = services.current_zone()
        lot = current_zone.lot
        lot.add_statistic_component()
        for statistic_op in self.statistic_changes:
            statistic_op.apply_to_object(lot)

    def stop(self, *_, **__):
        current_zone = services.current_zone()
        lot = current_zone.lot
        lot.add_statistic_component()
        for statistic_op in self.statistic_changes:
            statistic_op.remove_from_object(lot)

class StateSituationRequest(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'situations_to_create': TunableList(description="""
            A list of situations that will be created while the object is in
            this state.
            """, tunable=TunableTuple(situation=TunableReference(description="""
                    A situation that will be created when this state is set.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION)), invite_only=Tunable(description="""
                    If this situation should use an invite only guest list or
                    not.
                    """, tunable_type=bool, default=True)))}

    def __init__(self, target, **kwargs):
        super().__init__(**kwargs)
        self.target = target
        self._situation_ids = []

    def start(self):
        situation_manager = services.get_zone_situation_manager()
        if situation_manager is None:
            return
        for situation_info in self.situations_to_create:
            situation = situation_info.situation
            guest_list = situation.get_predefined_guest_list()
            if guest_list is None:
                guest_list = SituationGuestList(invite_only=situation_info.invite_only)
            situation_id = situation_manager.create_situation(situation_type=situation, guest_list=guest_list, user_facing=False)
            if situation_id is not None:
                situation_manager.disable_save_to_situation_manager(situation_id)
                self._situation_ids.append(situation_id)

    def stop(self, *_, **__):
        situation_manager = services.get_zone_situation_manager()
        if situation_manager is None:
            return
        for situation_id in self._situation_ids:
            situation_manager.destroy_situation_by_id(situation_id)

class UiMetadataList(HasTunableFactory, AutoFactoryInit, NeedsStateValue):
    FACTORY_TUNABLES = {'data': TunableMapping(description='\n        ', key_type=str, value_type=TunableVariant(other_value=TunableVariant(default='integral', boolean=Tunable(bool, False), string=TunableLocalizedString(), integral=Tunable(int, 0), icon=TunableIcon(), color=TunableColor()), state_value=TunableVariant(default='value', locked_args={'display_name': 'display_name', 'display_description': 'display_description', 'icon': 'icon', 'value': 'value'})))}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = target
        self.handles = []

    def start(self):
        if self.target.state_component.hovertip_requested:
            for (name, value) in self.data.items():
                if isinstance(value, str):
                    value = getattr(self.state_value, value)
                handle = self.target.add_ui_metadata(name, value)
                self.handles.append(handle)
            self.target.update_ui_metadata()

    def stop(self, *_, **__):
        if self.target.state_component.hovertip_requested:
            while self.handles:
                self.target.remove_ui_metadata(self.handles.pop())
            self.target.update_ui_metadata()

class ObjectReplacementOperation(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'new_object': OptionalTunable(description="""
            A reference to the type of object which will be created in this
            object's place.
            """, tunable=TunableReference(manager=services.definition_manager())), 'destroy_original_object': Tunable(description="""
            If checked, the original object will be destroyed.  If
            unchecked, the original object will be left around.
            """, tunable_type=bool, default=True), 'transfer_sim_ownership': Tunable(description="""
            If checked, when ownership is enabled on both objects, 
            transfer the sim that is the owner to the new object.
            """, tunable_type=bool, default=False), 'check_for_collection': Tunable(description="""
            If checked, if the new object is a collectable and is now owned
            by the active household, update the household collection.
            (Only necessary if the resulting object will not be moved into inventory.)
            """, tunable_type=bool, default=False), 'use_fgl': Tunable(description="""
            If enabled, use fgl to place the subject near the target. Otherwise,
            try to place the object directly at the target's location. 
            """, tunable_type=bool, default=True)}
    RESULT_REPLACEMENT_FAILED = Result(True, 'Replacement failed.')
    RESULT_OBJECT_ALREADY_DESTROYED = Result(True, 'Replacement skipped because object already destroyed and replaced.')
    RESULT_OBJECT_DESTROYED = Result(False, 'Object destroyed.')
    DESTRUCTION_WITH_REPLACEMENT_CAUSE = 'Object replacement state operation'

    def __call__(self, target):
        if self.new_object is None:
            if not self.destroy_original_object:
                return self.RESULT_REPLACEMENT_FAILED
            if target.in_use:
                target.transient = True
                return self.RESULT_OBJECT_DESTROYED
            target.destroy(source=self, cause='Object replacement state operation, new_object is None', fade_duration=ClientObjectMixin.FADE_DURATION)
            return self.RESULT_OBJECT_DESTROYED
        obj_reset_cause = services.get_reset_and_delete_service().get_reset_cause_string(target)
        if obj_reset_cause == self.DESTRUCTION_WITH_REPLACEMENT_CAUSE:
            return self.RESULT_OBJECT_ALREADY_DESTROYED
        new_location = None
        if self.use_fgl:
            if target.parent_slot is not None:
                result = target.parent_slot.is_valid_for_placement(definition=self.new_object, objects_to_ignore=(target,))
                if result:
                    new_location = target.location
                else:
                    logger.warn('Slotted object {} in location {} is creating new object {}, but the new object is not valid for placement in the slot. Will attempt FGL search near the parent. {}', target, target.location, self.new_object, result.reason, owner='hbabaran')
            if new_location is None:
                target_location = target.location
                target_routing_surface = target_location.routing_surface
                if target_routing_surface is None:
                    if target.parent_slot is not None and target.parent.location.routing_surface is not None:
                        target_location = target.parent.location
                        target_routing_surface = target.parent.location.routing_surface
                    else:
                        logger.error('Object {} in location {} is creating new object {}, but we have no routingsurface on which to place it.', target, target_location, self.new_object, owner='hbabaran')
                        return self.RESULT_REPLACEMENT_FAILED
                search_flags = placement.FGLSearchFlag.STAY_IN_CONNECTED_CONNECTIVITY_GROUP | placement.FGLSearchFlag.CALCULATE_RESULT_TERRAIN_HEIGHTS | placement.FGLSearchFlag.DONE_ON_MAX_RESULTS | placement.FGLSearchFlag.ALLOW_GOALS_IN_SIM_POSITIONS
                starting_location = placement.create_starting_location(location=target_location)
                fgl_context = placement.create_fgl_context_for_object(starting_location, self.new_object, search_flags=search_flags, ignored_object_ids=(target.id,))
                (new_position, new_orientation, _) = fgl_context.find_good_location()
                if new_position is None or new_orientation is None:
                    logger.warn('No good location found for the object {} attempting to replace object {}.', self.new_object, target, owner='tastle')
                    return self.RESULT_REPLACEMENT_FAILED
                new_location = sims4.math.Location(sims4.math.Transform(new_position, new_orientation), target_routing_surface)
        else:
            new_location = target.location
        created_obj = objects.system.create_object(self.new_object)
        if created_obj is None:
            logger.error('State change attempted to replace object {} with a new object {}, but failed to create the new object.', target, self.definition, owner='tastle')
            return self.RESULT_REPLACEMENT_FAILED
        household_owner_id = target.get_household_owner_id()
        if household_owner_id:
            created_obj.set_household_owner_id(household_owner_id)
        if self.check_for_collection and created_obj.collectable_component is not None:
            created_obj.collectable_component.add_to_collection_tracker()
        if self.transfer_sim_ownership and target.ownable_component is not None and created_obj.ownable_component is not None:
            sim_owner_id = target.ownable_component.get_sim_owner_id()
            if sim_owner_id is not None:
                created_obj.ownable_component.update_sim_ownership(sim_owner_id)
                if created_obj.tooltip_component is not None:
                    created_obj.update_object_tooltip()
        created_obj.set_location(new_location)
        if target.inventoryitem_component is not None:
            target_owner = target.inventoryitem_component.inventory_owner
            if target_owner is not None:
                if created_obj.inventoryitem_component is None:
                    logger.error('Trying to replace item in inventory {} but new item {} lacks inventory item component', target, created_obj)
                    return self.RESULT_REPLACEMENT_FAILED
                target_owner_inventory = target_owner.inventory_component
                inventory_add_success = target_owner_inventory.player_try_add_object(created_obj)
                if not inventory_add_success:
                    logger.error('Trying to replace item in inventory {} but new item {} unable to be placed in inventory', target, created_obj)
                    return self.RESULT_REPLACEMENT_FAILED
        target.on_object_replaced(created_obj, self.destroy_original_object)
        if self.destroy_original_object:
            target.remove_from_client()
            if target.self_or_part_in_use:
                target.transient = True
            else:
                target.destroy(source=self, cause=self.DESTRUCTION_WITH_REPLACEMENT_CAUSE)
        return self.RESULT_OBJECT_DESTROYED

class ScaleOperation(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'scale': Tunable(description="""
            A scale to apply.
            """, tunable_type=float, default=1)}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = target

    def start(self):
        self.target.scale = self.scale

    def stop(self, *_, **__):
        self.target.scale = DEFAULT_SCALE

class GeometryStateOverrideOperation(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'geometry_state_overrides': TunableList(description="""
            A list of geometry state override operations to apply.
            """, tunable=TunableTuple(original_geometry_state=Tunable(description="""
                    The geometry state that is to be overridden.
                    """, tunable_type=str, default=''), override_geometry_state=Tunable(description="""
                    The geometry state to override original_geometry_state with.
                    """, tunable_type=str, default='')))}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = target

    def start(self):
        for geometry_state_override in self.geometry_state_overrides:
            self.target.add_geometry_state_override(geometry_state_override.original_geometry_state, geometry_state_override.override_geometry_state)

    def stop(self, *_, **__):
        for geometry_state_override in self.geometry_state_overrides:
            self.target.remove_geometry_state_override(geometry_state_override.original_geometry_state)

class ToggleFootprintOperation(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'toggles': TunableList(description="""
            List of footprints to toggle.
            """, tunable=TunableTuple(enable=Tunable(description="""
                    If checked, we turn on the tuned footprint when entering
                    the state changes. If not checked, we turn off the tuned
                    footprint when entering the state.
                    """, tunable_type=bool, default=False), footprint_hash=TunableStringHash32(description="""
                    Name of the footprint to toggle.
                    """), push_sims=Tunable(description="""
                    If enabled, Sims will be pushed from this footprint when
                    it is turned on.
                    """, tunable_type=bool, default=True), is_placement_footprint=Tunable(description="""
                    Indicates whether tuned footprint is a placement footprint. Toggling a placement footprint here
                    will take priority over other systems.
                    """, tunable_type=bool, default=False)))}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = target
        self.footprints_enabled = False

    def start(self):
        footprint_component = self.target.get_component(FOOTPRINT_COMPONENT)
        if footprint_component is None:
            logger.error('Attempt to toggle a footprint on a target ({}) with no footprint component.', self.target, owner='nbaker')
            return
        if footprint_component.footprints_enabled:
            self.footprints_enabled = True
            enabled_footprints = set()
            for toggle in self.toggles:
                footprint_component.start_toggle_footprint(toggle.enable, toggle.footprint_hash, toggle.is_placement_footprint)
                if toggle.enable and toggle.push_sims:
                    enabled_footprints.add(toggle.footprint_hash)
            self._try_push_sims(enabled_footprints)

    def stop(self, *_, **__):
        if self.footprints_enabled:
            footprint_component = self.target.get_component(FOOTPRINT_COMPONENT)
            if footprint_component is None:
                logger.error('Attempt to toggle a footprint on a target ({}) with no footprint component.', self.target, owner='nbaker')
                return
            enabled_footprints = set()
            for toggle in self.toggles:
                footprint_component.stop_toggle_footprint(toggle.enable, toggle.footprint_hash, toggle.is_placement_footprint)
                if not toggle.enable and toggle.push_sims:
                    enabled_footprints.add(toggle.footprint_hash)
            self._try_push_sims(enabled_footprints)

    def _try_push_sims(self, footprint_name_hashes):
        if not footprint_name_hashes:
            return
        compound_polygon = self.target.get_polygon_from_footprint_name_hashes(footprint_name_hashes)
        if compound_polygon is not None:
            UserFootprintHelper.force_move_sims_in_polygon(compound_polygon, self.target.routing_surface)

class ValueIncreaseFactory(AutoFactoryInit, HasTunableFactory):
    FACTORY_TUNABLES = {'apply_depreciation': Tunable(description="""
                Whether or not to apply initial depreciation when
                this value change is applied.
                
                Example: if you are replacing an object that is
                burned we want to make the value worth the full
                value of the object again, but you also need to
                apply the initial depreciation as if it was 
                purchased from buy mode.
                """, tunable_type=bool, default=False)}

    def apply_new_value(self, target, value_change):
        target.state_component.state_based_value_mod += value_change

    def restore_value(self, target, value_change):
        target.state_component.state_based_value_mod -= value_change

    @staticmethod
    def get_value_delta(value_change):
        return value_change

class ValueDecreaseFactory(AutoFactoryInit, HasTunableFactory):
    FACTORY_TUNABLES = {'covered_by_insurance': Tunable(description="""
            If checked it means that the user will be awarded an insurance
            payment for the value lost. Currently this only happens with
            fire insurance and there is seperate tuning in the fire service
            for how much of the reduction is awarded as part of the insurance.
            
            NOTE: There is a tunable percent of the value that get's tuned here
            that actually gets added to the insurance tally. That tuning
            exists on services.fire_service. The name of the tunable is
            Fire Insurance Claim Percentage.                     
            """, tunable_type=bool, default=True)}

    def apply_new_value(self, target, value_change):
        initial_value = target.current_value
        target.state_component.state_based_value_mod -= value_change
        if self.covered_by_insurance:
            fire_service = services.get_fire_service()
            if fire_service is not None:
                fire_service.increment_insurance_claim(initial_value - target.current_value, target)

    def restore_value(self, target, value_change):
        initial_value = target.current_value
        target.state_component.state_based_value_mod += value_change
        if self.covered_by_insurance:
            fire_service = services.get_fire_service()
            if fire_service is not None:
                fire_service.increment_insurance_claim(initial_value - target.current_value, target)

    @staticmethod
    def get_value_delta(value_change):
        return -value_change

class ObjectValueChangeOperation(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'value_change_type': TunableVariant(decrease_value=ValueDecreaseFactory.TunableFactory(), increase_value=ValueIncreaseFactory.TunableFactory(), default='decrease_value'), 'change_percentage': TunablePercent(description="""
            A percentage of the catalog value to modify the current value of 
            the target. It will either decrease or increase the value of the 
            object based on the setting of reduce_value.
            """, default=100, maximum=None)}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._target = target

    def start(self):
        self._delta = self.value_change_type().apply_new_value(self._target, self.change_percentage)

    def stop(self, *_, **__):
        self.value_change_type().restore_value(self._target, self.change_percentage)

    def get_value_delta(self, value_change):
        return self.value_change_type().get_value_delta(value_change)

class StateComponentManagedDistributables:

    def __init__(self):
        self._distributables_map = {}
        self._client_state_suppressors = set()

    def cleanup(self):
        while self._distributables_map:
            (state, distributable) = self._distributables_map.popitem()
            logger.debug('Cleanup: {}', state)
            distributable.stop(immediate=True)

    def _can_apply_client_state(self, target, attr_name, state_owner):
        in_inventory = target.is_in_inventory()
        if in_inventory and attr_name in StateChangeOperation.INVENTORY_AFFECTED_DISTRIBUTABLES:
            forward_to_owner = target.inventoryitem_component.forward_client_state_change_to_inventory_owner
            if forward_to_owner:
                if attr_name not in forward_to_owner:
                    return False
                elif self._client_state_suppressors and state_owner not in self._client_state_suppressors:
                    return False
            else:
                return False
        elif self._client_state_suppressors and state_owner not in self._client_state_suppressors:
            return False
        return True

    def apply(self, target, attr_name, state, state_value, attr_value, immediate=False, post_load_distributable_only=False, **kwargs):
        state_owner = state.overridden_by or state
        distributable_key = (attr_name, state_owner)
        if distributable_key in self._distributables_map:
            self._distributables_map[distributable_key].stop(immediate=immediate)
            del self._distributables_map[distributable_key]
        if attr_value is not None:
            distributable = attr_value(target, **kwargs)
            logger.debug('    {} = {}', attr_name, distributable)
            if isinstance(distributable, Result):
                return distributable
            if isinstance(distributable, NeedsStateValue):
                distributable.set_distributable_manager(self)
                distributable.set_state_value(state_value)
            if self._can_apply_client_state(target, attr_name, state_owner):
                distributable.start()
            self._distributables_map[distributable_key] = distributable
        else:
            logger.debug('    {} = None', attr_name)

    def stop_inventory_distributables(self):
        for (distributable_key, distributable) in self._distributables_map.items():
            (attr_name, _) = distributable_key
            if attr_name in StateChangeOperation.INVENTORY_AFFECTED_DISTRIBUTABLES:
                distributable.stop(immediate=True)

    def restart_inventory_distributables(self):
        for (distributable_key, distributable) in self._distributables_map.items():
            (attr_name, _) = distributable_key
            if attr_name in StateChangeOperation.INVENTORY_AFFECTED_DISTRIBUTABLES:
                distributable.start()

    def restart_model_swap_distributables(self, target:'GameObject') -> 'None':
        for (distributable_key, distributable) in self._distributables_map.items():
            (attr_name, state_owner) = distributable_key
            if attr_name in StateChangeOperation.MODEL_SWAP_AFFECTED_DISTRIBUTABLES and self._can_apply_client_state(target, attr_name, state_owner):
                distributable.stop()
                distributable.start()

    def add_client_state_suppressor(self, suppressor):
        if not self._client_state_suppressors:
            for (distributable_key, distributable) in self._distributables_map.items():
                (_, state_owner) = distributable_key
                if state_owner not in self._client_state_suppressors and state_owner is not suppressor:
                    distributable.stop(immediate=True)
        self._client_state_suppressors.add(suppressor)

    def remove_client_state_suppressor(self, suppressor):
        self._client_state_suppressors.discard(suppressor)
        if not self._client_state_suppressors:
            for distributable in self._distributables_map.values():
                distributable.start()

    @property
    def has_client_state_supressors(self):
        return bool(self._client_state_suppressors)

    def get_distributable(self, attr_name, state):
        distributable_key = (attr_name, state)
        if distributable_key in self._distributables_map:
            return self._distributables_map[distributable_key]

class StateChangeOperation(HasTunableSingletonFactory):
    FACTORY_TUNABLES = {'tint': OptionalTunableClientStateChangeItem(tunable=TunableColorSnippet(description='A tint to apply')), 'opacity': OptionalTunableClientStateChangeItem(tunable=TunableRange(float, 1, 0, 1, description='An opacity to apply')), 'scale': OptionalTunableClientStateChangeItem(tunable=ScaleOperation.TunableFactory()), 'visibility': OptionalTunableClientStateChangeItem(tunable=TunableVisibilityState(description='A visibility state to apply')), 'visibility_flags': OptionalTunableClientStateChangeItem(description="""
            If specified, apply visibility flag overrides for this object. For
            example, control whether or not the object is reflected in mirrors
            and water.
            """, tunable=OptionalTunable(tunable=TunableEnumFlags(enum_type=VisibilityFlags, allow_no_flags=True), disabled_name='No_Flags')), StateChange.MODEL_SUITE_STATE_INDEX: OptionalTunableClientStateChangeItem(description="""
            For object definitions that use a suite of models (each w/ its own
            model, rig, slots, slot resources, and footprint), switch the index
            used in the suite.
            """, tunable=TunableModelSuiteStateIndex(description='Index to use.')), 'geometry_state': OptionalTunableClientStateChangeItem(tunable=TunableGeometryState(description='A geometry state to apply')), StateChange.GEOMETRY_STATE_OVERRIDE: OptionalTunableClientStateChangeItem(description="""
            Apply a geometry state override to the object.
            """, tunable=GeometryStateOverrideOperation.TunableFactory()), 'material_state': OptionalTunableClientStateChangeItem(tunable=TunableMaterialState(description='A material state to apply')), 'model': OptionalTunableClientStateChangeItem(tunable=TunableModelOrDefault(description='A model state to apply')), 'material_variant': OptionalTunableClientStateChangeItem(tunable=TunableMaterialVariant('materialVariantName', description='A material variant to apply')), 'pregnancy_progress': OptionalTunableClientStateChangeItem(tunable=TunableRange(float, 0, 0, 1, description='A pregnancy progress value to apply')), 'multicolor': OptionalTunableClientStateChangeItem(tunable=TunableList(description="""
                List of colors to be applied to the object. 
                Currently only 3 colors are supported by the multicolor shader
                and the order of these matter, so apply in the same order
                as the layers are setup (this can been seen in medator or 
                contact your modeler).
                If tuning RGB values, the Alpha will be ignored.
                """, tunable=TunableColorSnippet(description="""
                    Color to be applied. 
                    """), maxlength=3)), StateChange.ENVIRONMENT_SCORE: OptionalTunableClientStateChangeItem(tunable=EnvironmentScoreState.TunableFactory()), StateChange.PAINTING_REVEAL_LEVEL: OptionalTunableClientStateChangeItem(tunable=TunableRange(description="""
                A canvas reveal level to apply.  Smaller values show less of
                the final canvas.  The maximum value fully reveals the
                canvas. NOTE: Painting reveal levels cannot be greater than 5.
                """, tunable_type=int, default=PaintingState.REVEAL_LEVEL_MIN, minimum=PaintingState.REVEAL_LEVEL_MIN, maximum=PuzzleState.REVEAL_LEVEL_MAX)), StateChange.PAINTING_STATE: OptionalTunableClientStateChangeItem(description="""
            Change the entire painting state.
            """, tunable=ChangePaintingState.TunableFactory()), StateChange.FLOWING_PUDDLE_ENABLED: OptionalTunableClientStateChangeItem(tunable=Tunable(bool, False, description='If True, this object will start spawning puddles based on its PuddleSpawningComponentTuning.')), StateChange.VFX: OptionalTunableClientStateChangeItemWithDisable(description="""
            Play one or more visual effects.
            """, tunable=TunableVariant(description="""
                Define the type of visual effect to play.
                """, single_effect=PlayEffect.TunableFactory(), multiple_effects=PlayMultipleEffects.TunableFactory(), default='single_effect'), tunable_disabled_name='no_vfx', tunable_enabled_name='start_vfx'), StateChange.VFX_STATE: OptionalTunableClientStateChangeItem(description="""
            Define a visual effect state on any visual effects controlled by
            this state.
            """, tunable=PlayEffectState.TunableFactory()), StateChange.GLOW: OptionalTunableClientStateChangeItemWithDisable(tunable=Glow.TunableFactory(), tunable_disabled_name='no_glow', tunable_enabled_name='start_glow'), StateChange.AUDIO_STATE: OptionalTunableClientStateChangeItemWithDisable(tunable=TunablePlayAudio(description='An audio state to apply'), tunable_disabled_name='no_audio', tunable_enabled_name='start_audio'), StateChange.AUDIO_EFFECT_STATE: OptionalTunableClientStateChangeItemWithDisable(description="""
            A way to apply An audio effect (.effectx) to the object when state changes
            """, tunable=ApplyAudioEffect.TunableFactory(), tunable_disabled_name='no_audio_effect', tunable_enabled_name='start_audio_effect'), StateChange.VIDEO_STATE: OptionalTunableClientStateChangeItem(tunable=OptionalTunable(disabled_name='no_video', enabled_name='start_video', tunable=TunableTuple(description="""
                    List of clip names and append behavior.
                    """, clip_list=TunableList(TunableResourceKey(None, resource_types=[RESOURCE_TYPE_VP6])), append_clip=Tunable(description="""
                        If enabled clip list will be appended to previous 
                        playing clip instead of interrupting the existing 
                        playlist.
                        This should be tuned when the clips should have a 
                        smoother transition like a credits scene on a movie.
                        """, tunable_type=bool, default=False), loop_last=Tunable(description="""
                        If enabled, the clip will loop. Otherwise, it's played
                        once and stop on last frame.
                        """, tunable_type=bool, default=True)))), StateChange.VIDEO_STATE_LOOPING: OptionalTunableClientStateChangeItemWithDisable(tunable=TunableResourceKey(None, resource_types=[sims4.resources.Types.PLAYLIST]), tunable_disabled_name='no_video', tunable_enabled_name='start_video'), 'transient': OptionalTunableClientStateChangeItem(tunable=Tunable(bool, False, description='This is what the objects transient value is set to')), StateChange.AUTONOMY_MODIFIERS: OptionalTunableClientStateChangeItemWithDisable(tunable=StatisticModifierList.TunableFactory(), tunable_disabled_name='no_statistic_to_apply', tunable_enabled_name='apply_statistic_modifiers'), StateChange.AWARENESS: OptionalTunableClientStateChangeItemWithDisable(tunable=AwarenessSourceRequest.TunableFactory(), tunable_disabled_name='no_awareness', tunable_enabled_name='start_awareness'), StateChange.BROADCASTER: OptionalTunableClientStateChangeItem(tunable=OptionalTunable(tunable=BroadcasterRequest.TunableFactory(locked_args={'participant': None, 'offset_time': None}), disabled_name='no_broadcaster', enabled_name='start_broadcaster')), StateChange.ROUTE_EVENT: OptionalTunableClientStateChangeItem(tunable=OptionalTunable(tunable=RouteEventProviderRequest.TunableFactory(locked_args={'participant': None}))), StateChange.WALKSTYLE: OptionalTunableClientStateChangeItem(tunable=OptionalTunable(tunable=WalkStyleRequest.TunableFactory(), disabled_name='no_request', enabled_name='request_walkstyle')), StateChange.REPLACE_OBJECT: OptionalTunable(disabled_value=UNSET, tunable=ObjectReplacementOperation.TunableFactory()), StateChange.TOGGLE_FOOTPRINT: OptionalTunableClientStateChangeItem(tunable=ToggleFootprintOperation.TunableFactory()), StateChange.UI_METADATA: OptionalTunableClientStateChangeItem(tunable=UiMetadataList.TunableFactory()), StateChange.LIGHT_DIMMER_STATE: OptionalTunableClientStateChangeItem(tunable=TunableRange(float, 0, 0, 1, description='A dimmer value to apply')), StateChange.LIGHT_MATERIAL_STATE: OptionalTunableClientStateChangeItem(description="""
            Override the material states to apply on the object when its light
            is on or off.
            """, tunable=TunableTuple(material_state_on=TunableVariant(description="""
                    If specified, override the material state for this light
                    when the object is on.
                    """, apply_new_value=Tunable(description="""
                        The material state for this light when the object is on.
                        """, tunable_type=str, default='lightson'), locked_args={'set_to_default': DEFAULT, 'leave_unchanged': None}, default='leave_unchanged'), material_state_off=TunableVariant(description="""
                    If specified, override the material state for this light
                    when the object is off.
                    """, apply_new_value=Tunable(description="""
                        The material state for this light when the object is
                        off.
                        """, tunable_type=str, default='lightsoff'), locked_args={'set_to_default': DEFAULT, 'leave_unchanged': None}, default='leave_unchanged'))), StateChange.LIGHT_HAUNTED_STATE: OptionalTunableClientStateChangeItem(tunable=Tunable(tunable_type=bool, default=True, description='Whether the light should be flickering.')), StateChange.LOT_MODIFIERS: OptionalTunableClientStateChangeItemWithDisable(tunable=LotStatisticModifierList.TunableFactory(), tunable_disabled_name='no_modifiers', tunable_enabled_name='apply_modifiers'), StateChange.SINGED: OptionalTunableClientStateChangeItem(tunable=Tunable(tunable_type=bool, default=True)), StateChange.WIND_SPEED_LEVEL: OptionalTunableClientStateChangeItem(tunable=WindSpeedEffect.TunableFactory()), StateChange.GRUBBY: OptionalTunableClientStateChangeItem(tunable=Tunable(tunable_type=bool, default=True)), StateChange.DYED: OptionalTunableClientStateChangeItem(tunable=Tunable(tunable_type=bool, default=True)), StateChange.MESSY_FACE: OptionalTunableClientStateChangeItem(tunable=Tunable(tunable_type=bool, default=True)), StateChange.TAN_LEVEL: OptionalTunableClientStateChangeItem(tunable=ChangeTanLevel.TunableFactory()), StateChange.SCRATCHED: OptionalTunableClientStateChangeItem(description="""
            Change the state of this object appearing scratched.
            """, tunable=Tunable(tunable_type=bool, default=True)), StateChange.CHANGE_VALUE: OptionalTunable(disabled_value=UNSET, tunable=ObjectValueChangeOperation.TunableFactory()), StateChange.MANNEQUIN_POSE: OptionalTunableClientStateChangeItem(tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ANIMATION), class_restrictions=('ObjectPose',))), StateChange.UTILITY_MODIFIERS: OptionalTunableClientStateChangeItem(tunable=UtilityModifierState.TunableFactory()), StateChange.LIVE_DRAG: OptionalTunableClientStateChangeItem(tunable=LiveDragStateOperation.TunableFactory()), StateChange.FOCUS_SCORE: OptionalTunableClientStateChangeItem(tunable=TunableFocusScoreVariant()), StateChange.PERIODIC_LOOT: OptionalTunableClientStateChangeItem(tunable=PeriodicLootOperation.TunableFactory()), StateChange.SITUATION: OptionalTunableClientStateChangeItem(description="""
            Create situations while this state is active.
            """, tunable=StateSituationRequest.TunableFactory()), StateChange.SET_FIRE: OptionalTunableClientStateChangeItem(tunable=SetFireState.TunableFactory()), StateChange.VOICE_ACTOR: OptionalTunableClientStateChangeItem(tunable=SetObjectVoiceActorState.TunableFactory()), StateChange.SLOTS: OptionalTunableClientStateChangeItem(tunable=SetSlotsState.TunableFactory()), StateChange.HSV_COLOR_SHIFT: OptionalTunableClientStateChangeItem(tunable=TunableColorSnippet(description='HSV color shift to apply'))}
    CUSTOM_DISTRIBUTABLE_CHANGES = (StateChange.AUDIO_EFFECT_STATE, StateChange.AUDIO_STATE, StateChange.AUTONOMY_MODIFIERS, StateChange.AWARENESS, StateChange.BROADCASTER, StateChange.ENVIRONMENT_SCORE, StateChange.REPLACE_OBJECT, StateChange.TOGGLE_FOOTPRINT, StateChange.UI_METADATA, StateChange.VFX, StateChange.VFX_STATE, StateChange.LOT_MODIFIERS, StateChange.CHANGE_VALUE, StateChange.GEOMETRY_STATE_OVERRIDE, StateChange.MODEL_SUITE_STATE_INDEX, StateChange.UTILITY_MODIFIERS, StateChange.PAINTING_STATE, StateChange.LIVE_DRAG, StateChange.WALKSTYLE, StateChange.PERIODIC_LOOT, StateChange.GLOW, StateChange.SITUATION, StateChange.TAN_LEVEL, StateChange.ROUTE_EVENT, StateChange.SET_FIRE, StateChange.SCALE, StateChange.VOICE_ACTOR, StateChange.SLOTS)
    POST_LOAD_ENABLED_DISTRIBUTABLES = (StateChange.AUDIO_EFFECT_STATE, StateChange.AUDIO_STATE, StateChange.REPLACE_OBJECT, StateChange.TOGGLE_FOOTPRINT, StateChange.VFX, StateChange.VFX_STATE, StateChange.GEOMETRY_STATE_OVERRIDE, StateChange.MODEL_SUITE_STATE_INDEX, StateChange.PAINTING_STATE, StateChange.GLOW, StateChange.SCALE, StateChange.VOICE_ACTOR, StateChange.SLOTS)
    INVENTORY_AFFECTED_DISTRIBUTABLES = (StateChange.AUDIO_EFFECT_STATE, StateChange.AUDIO_STATE, StateChange.VFX, StateChange.GLOW)
    MODEL_SWAP_AFFECTED_DISTRIBUTABLES = (StateChange.VFX,)
    USE_COMPONENT_FOR = {StateChange.PAINTING_REVEAL_LEVEL: CANVAS_COMPONENT.instance_attr, StateChange.FLOWING_PUDDLE_ENABLED: FLOWING_PUDDLE_COMPONENT.instance_attr, StateChange.VIDEO_STATE: VIDEO_COMPONENT.instance_attr, StateChange.VIDEO_STATE_LOOPING: VIDEO_COMPONENT.instance_attr, StateChange.LIGHT_DIMMER_STATE: LIGHTING_COMPONENT.instance_attr, StateChange.LIGHT_MATERIAL_STATE: LIGHTING_COMPONENT.instance_attr, StateChange.LIGHT_HAUNTED_STATE: LIGHTING_COMPONENT.instance_attr, StateChange.MANNEQUIN_POSE: MANNEQUIN_COMPONENT.instance_attr, StateChange.FOCUS_SCORE: FOCUS_COMPONENT.instance_attr}

    def __init__(self, **ops_tuning):
        self.ops = UnifiedKeysDict(ops_tuning, 'StateChangeOperation')
        self._pruned_unset_ops = False

    def apply(self, target, custom_distributables, state, state_value, immediate=False, post_load_distributable_only=False, attr_args_dict=None):
        if not self._pruned_unset_ops:
            self.ops = {k: v for (k, v) in self.ops.items() if v is not UNSET}
            self._pruned_unset_ops = True
        for (attr_name, attr_value) in self.ops.items():
            if attr_name in self.CUSTOM_DISTRIBUTABLE_CHANGES:
                if post_load_distributable_only and attr_name not in self.POST_LOAD_ENABLED_DISTRIBUTABLES:
                    continue
                apply_args = {}
                if attr_args_dict is not None and attr_name in attr_args_dict:
                    apply_args = attr_args_dict[attr_name]
                result = custom_distributables.apply(target, attr_name, state, state_value, attr_value, immediate=immediate, **apply_args)
                if result is not None and not result:
                    return result
                    if attr_name in self.USE_COMPONENT_FOR:
                        component_name = self.USE_COMPONENT_FOR[attr_name]
                        attr_target = getattr(target, component_name)
                        logger.debug('    {}.{} = {}', component_name, attr_name, attr_value)
                    else:
                        attr_target = target
                        logger.debug('    {} = {}', attr_name, attr_value)
                    if attr_target is not None:
                        setattr(attr_target, attr_name, attr_value)
            else:
                if attr_name in self.USE_COMPONENT_FOR:
                    component_name = self.USE_COMPONENT_FOR[attr_name]
                    attr_target = getattr(target, component_name)
                    logger.debug('    {}.{} = {}', component_name, attr_name, attr_value)
                else:
                    attr_target = target
                    logger.debug('    {} = {}', attr_name, attr_value)
                if attr_target is not None:
                    setattr(attr_target, attr_name, attr_value)
        return True

class ObjectStateMetaclass(TunedInstanceMetaclass):

    def __repr__(self):
        return self.__name__

ObjectStateValueDisplayMixin = get_display_mixin(has_description=True, has_icon=True, for_tuning_blueprint=True)

class TunableClientStateTestedOverrides(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'tests': TunableTestSet(description="""
            A set of tests that must pass for this override to apply.
            """), 'state_change_op': StateChangeOperation.TunableFactory(), 'test_parent_if_slotted': Tunable(description="""
            If enabled, this test will apply to the object's parent object
            when it is slotted.
            """, tunable_type=bool, default=True)}

class ObjectStateValue(ObjectStateValueDisplayMixin, InstancedSuperAffordanceProviderMixin, TuningClassMixin, metaclass=ObjectStateMetaclass, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE)):
    INSTANCE_TUNABLES = {'value': TunableVariant(locked_args={'unordered': None}, boolean=Tunable(bool, True), integral=Tunable(int, 0), decimal=Tunable(float, 0)), 'anim_overrides': OptionalTunable(TunableAnimationObjectOverrides(description="""
            Tunable class to contain param/vfx/props overrides
            """)), 'new_client_state': StateChangeOperation.TunableFactory(description="""
            Operations to perform on any object that ends up at this state
            value.
            """), 'tested_client_state_overrides': TunableList(description="""
            A list of tested overrides for this client state. 
            """, display_name='New Client State Tested Overrides', tunable=TunableClientStateTestedOverrides.TunableFactory()), 'allowances': TunableTuple(description="""
            A tuple of allowances for this state.
            """, allow_in_carry=Tunable(description="""
                If checked, this state can be enabled when this object is being
                carried, if unchecked, this state can never be enabled when
                this object is being carried.
                """, tunable_type=bool, default=True), allow_out_of_carry=Tunable(description="""
                If checked, this state can be enabled when this object is not
                being carried, if unchecked, this state can never be enabled
                when this object is not being carried.
                """, tunable_type=bool, default=True), allow_inside=Tunable(description="""
                If checked, this state can be enabled when this object is
                inside, if unchecked, this state can never be enabled when this
                object is inside.
                """, tunable_type=bool, default=True), allow_outside=Tunable(description="""
                If checked, this state can be enabled when this object is
                outside, if unchecked, this state can never be enabled when
                this object is outside.
                """, tunable_type=bool, default=True), allow_on_natural_ground=Tunable(description="""
                If checked, this state can be enabled when this object is on
                natural ground, if unchecked, this state can never be enabled
                when this object is on natural ground.
                """, tunable_type=bool, default=True), allow_off_natural_ground=Tunable(description="""
                If checked, this state can be enabled when this object is not
                on natural ground, if unchecked, this state can never be
                enabled when this object is not on natural ground.
                """, tunable_type=bool, default=True)), 'buff_weight_multipliers': TunableBuffWeightMultipliers(), 'remove_from_crafting_cache': Tunable(description="""
            If True, this state will cause the object to be removed from the crafting cache.
            This should be set if you plan to test out crafting interactions while in this 
            state.  For example, when the stove breaks, it is no longer available for the Sim 
            to craft with.  Marking this as True for that state will show all recipes that 
            require the stove as grayed out in the picker.
            """, tunable_type=bool, default=False), 'crafting_types': OptionalTunable(description="""
            If enabled, contains a list of crafting types that an object with
            this state value supports. This is useful for recipes that require
            an upgraded object to craft them.
            
            Example: Espresso Machine can only craft the prework shot when the
            object has been upgraded. The upgraded state will add a new
            upgraded crafting type that is required by the recipe.
            """, tunable=TunableList(description="""
                A list of crafting types that are added to the object with this
                state.
                """, tunable=TunableReference(description="""
                    This specifies the crafting object type that the object
                    satisfies.
                    """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE), class_restrictions=('CraftingObjectType',)))), 'force_add_state': Tunable(description="""
            If True, this stateValue will always be added to an object when 
            set_state is called.  If False, this stateValue will only be set
            on the object if it already has a state value for that state.
            """, tunable_type=bool, default=False), 'send_telemetry_on_state_change': Tunable(description="""
            If True, we will send telemetry when an object transitions to this state value.
            This defaults to false to mitigate telemetry spam.
            """, tunable_type=bool, default=False), 'visual_icon_state': Tunable(description="""
            name of the state value
            """, tunable_type=str, default='', allow_empty=True, tuning_group=GroupNames.UI)}
    state = None

    @blueprintmethod
    def calculate_autonomy_weight(self, sim):
        total_weight = 1
        for (buff, weight) in self.buff_weight_multipliers.items():
            if sim.has_buff(buff):
                total_weight *= weight
        return total_weight

class CommodityBasedObjectStateValue(ObjectStateValue):
    REMOVE_INSTANCE_TUNABLES = ('value',)
    INSTANCE_TUNABLES = {'range': TunableInterval(description="""
            The commodity range this state maps to. The ranges between the commodity
            values must have some overlap in order for the state to transition properly.
            For instance, let's say you have two states, DIRTY and CLEAN. If you set the
            DIRTY state to have a range between 0 and 20, and you set CLEAN state to have
            a range of 21 to 100, the states will not change properly because of the void
            created (between 20 and 21). At the very least, the lower bounds of one needs
            to be the same as the upper bound for the next (i.e. DIRTY from 0 to 20 and
            CLEAN from 20 to 100).
            """, tunable_type=float, default_lower=0, default_upper=0), 'default_value': OptionalTunable(Tunable(description="""
                default commodity value when set to this state.
                If disabled use average of range""", tunable_type=float, default=0), disabled_name='use_range_average', enabled_name='use_default_value')}

    @blueprintmethod
    def _tuning_loaded_callback(self):
        value = (self.range.lower_bound + self.range.upper_bound)/2
        if self.default_value is None:
            self.value = value
        else:
            self.value = self.default_value
        ninety_percent_interval = 0.9*(self.range.upper_bound - self.range.lower_bound)
        self.low_value = value - ninety_percent_interval/2
        self.high_value = value + ninety_percent_interval/2

class ChannelBasedObjectStateValue(ObjectStateValue):
    INSTANCE_SUBCLASSES_ONLY = True
    INSTANCE_TUNABLES = {'show_in_picker': Tunable(bool, True, description='If True than this channel will not be displayed to be chosen in the channel picker dialog.')}

    @blueprintmethod
    def activate_channel(self, *args, **kwargs):
        raise NotImplementedError

    @blueprintmethod
    def test_channel(self, target, context):
        raise NotImplementedError

class VideoChannel(ChannelBasedObjectStateValue):
    INSTANCE_TUNABLES = {'affordance': TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), allow_none=True)}

    @blueprintmethod
    def activate_channel(self, interaction=None, push_affordances=True):
        if not push_affordances:
            return
        if not self.affordance:
            return
        target_object = interaction.target
        push_affordance = interaction.generate_continuation_affordance(self.affordance)
        context = interaction.context.clone_for_continuation(interaction)
        for aop in push_affordance.potential_interactions(target_object, context):
            aop.test_and_execute(context)

    @blueprintmethod
    def test_channel(self, target, context):
        return self.affordance.test(target=target, context=context)

class AudioChannel(ChannelBasedObjectStateValue):
    INSTANCE_TUNABLES = {}

    @blueprintmethod
    def get_provided_super_affordances_gen(self):
        yield from super().get_provided_super_affordances_gen()

    @blueprintmethod
    def activate_channel(self, interaction=None, push_affordances=False, **kwargs):
        if push_affordances:
            self.push_listen_affordance(interaction, interaction.context)
        elif interaction.target is not None:
            current_state = interaction.target.get_state(self.state)
            if current_state is not self.state:
                stereo_component = interaction.target.get_component(STEREO_COMPONENT)
                if stereo_component is None:
                    logger.error('object {} being used as stereo but has no stereo component', self, owner='thomaskenney')
                    return
                audio_state_args = {'immediate_audio': stereo_component.immediate, 'play_on_active_sim_only': stereo_component.play_on_active_sim_only}
                attr_args_dict = {'audio_state': audio_state_args}
                interaction.target.set_state(self.state, self, attr_args_dict=attr_args_dict)

    @blueprintmethod
    def push_listen_affordance(self, interaction, context):
        stereo_component = interaction.target.get_component(STEREO_COMPONENT)
        if stereo_component is None:
            logger.error('object {} being used as stereo but has no stereo component', self, owner='thomaskenney')
            return
        for listen_affordance in stereo_component.listen_affordances:
            listen_affordance = interaction.generate_continuation_affordance(listen_affordance)
            for aop in listen_affordance.potential_interactions(interaction.target, context, required_station=self, off_state=stereo_component.off_state):
                result = aop.test_and_execute(context)
                if result:
                    return

    @blueprintmethod
    def on_interaction_canceled_from_state_change(self, interaction):
        continuation_context = interaction.context.clone_for_continuation(interaction)
        stereo_component = interaction.target.get_component(STEREO_COMPONENT)
        if stereo_component is None or not stereo_component.is_stereo_turned_on():
            return
        self.push_listen_affordance(interaction, continuation_context)

    @blueprintmethod
    def test_channel(self, target, context):
        stereo_component = target.get_component(STEREO_COMPONENT)
        if stereo_component is None:
            logger.error('object {} being used as stereo but has no stereo component', self, owner='thomaskenney')
            return False
        for listen_affordance in stereo_component.listen_affordances:
            if listen_affordance.test(target=target, context=context):
                return True
        return False

class TestedStateValueReference(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'tested_states': TunableList(description="""
            The first test that passes will have its state applied.
            """, tunable=TunableTuple(tests=event_testing.tests.TunableTestSet(), state=TunableStateValueReference(pack_safe=True))), 'fallback_state': OptionalTunable(description="""
            If all tests fail, this state will be applied.
            """, tunable=TunableStateValueReference(pack_safe=True))}

class ObjectState(ObjectStateValueDisplayMixin, TuningClassMixin, metaclass=ObjectStateMetaclass, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE)):
    INSTANCE_TUNABLES = {'overridden_by': OptionalTunable(TunableReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')), '_values': TunableList(TunableStateValueReference(reload_dependent=True, pack_safe=True)), 'persists_across_gallery': Tunable(description="""
            Check only if this state should be persisted when the object is 
            downloaded from the gallery.  If its unchecked and the object 
            comes from the gallery it will go to its default state.
            Additionally any state with a linked stat needs to have that 
            linked stat also marked as gallery persisted.
            i.e. Most states like dirty and broken are not meant to be saved 
            on the gallery, only states like crafted_quality or
            ingredient quality should be saved.
            Switching on this bit has performance implications when downloading 
            a lot from the gallery. Please discuss with a GPE when setting this 
            tunable.
            """, tunable_type=bool, default=False), 'sync_tags': TunableTags(description="""
            If any tags are tuned, this state's value will be synchronized 
            between all objects placed in the zone with at least one of the
            tuned tags. 
            """, filter_prefixes=('Func',)), 'failed_to_load_state_value': OptionalTunable(description="""
            When loading states, if there is a load error of a
            state value not found, by default it will always reset
            to the default state value.  But if this is enabled, 
            it will be set to a custom state. 
            """, tunable=TunableStateValueReference(description="""
                A state value to be set on state load failure.
                """), disabled_name='use_default_state', enabled_name='set_state')}
    _sorted_values = None
    linked_stat = None
    lot_based = None

    @blueprintproperty
    def values(self):
        if not self._sorted_values:
            if not self._values or any(v.value is None for v in self._values):
                self._sorted_values = self._values
            else:
                self._sorted_values = tuple(sorted(self._values, key=operator.attrgetter('value')))
        return self._sorted_values

    @blueprintmethod
    def _tuning_loaded_callback(self):
        for value in self._values:
            value.state = self

    @blueprintmethod
    def _verify_tuning_callback(self):
        if self.linked_stat is not None and self.persists_across_gallery != self.linked_stat.persists_across_gallery_for_state:
            logger.error('State {} and its linked statistic {} are not consistent on their gallery persistance', self, self.linked_stat, owner='camilogarcia')

class CommodityBasedObjectState(ObjectState):
    INSTANCE_TUNABLES = {'linked_stat': TunableReference(description="""
            The statistic to link to the state.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), '_values': TunableList(tunable=TunableStateValueReference(class_restrictions=CommodityBasedObjectStateValue), unique_entries=True, minlength=1), 'lot_based': Tunable(description="""
            Whether the state should check the linked stat on the active lot
            instead of on the object itself.
            """, tunable_type=bool, default=False)}

    @blueprintmethod
    def get_value(self, statistic_value):
        for state_value in self._values:
            if statistic_value >= state_value.range.lower_bound:
                upper_bound = state_value.range.upper_bound
                if upper_bound == self.linked_stat.max_value:
                    statisfy_upper = statistic_value <= upper_bound
                else:
                    statisfy_upper = statistic_value < upper_bound
                if statisfy_upper:
                    return state_value

    @blueprintmethod
    def _verify_statistic_range_coverage(self):
        stat_lower_bound = self.linked_stat.min_value
        for state in self.values:
            if state.range.lower_bound > stat_lower_bound:
                return strformatter('There is no coverage between {} and {}.', stat_lower_bound, state.range.lower_bound)
            if state.range.upper_bound >= self.linked_stat.max_value:
                return
            if state.range.upper_bound > stat_lower_bound:
                stat_lower_bound = state.range.upper_bound
        return strformatter('There is no coverage after {}.', stat_lower_bound)

    @blueprintmethod
    def _verify_tuning_callback(self):
        super()._verify_tuning_callback()
        if not self.linked_stat.use_stat_value_on_initialization and self.linked_stat.get_initial_value() != 0 and self.linked_stat.initial_value_range is None:
            logger.error('{} has a linked stat {} that has initial tuning but Use Stat Value On Init is not checked.', self, self.linked_stat, owner='rmccord')
        coverage_error_msg = self._verify_statistic_range_coverage()
        if coverage_error_msg is not None:
            logger.info('{}: There is a range coverage error for linked stat {}: {}', self, self.linked_stat.__name__, coverage_error_msg)

class StateComponent(Component, component_name=STATE_COMPONENT, persistence_key=protocols.PersistenceMaster.PersistableData.StateComponent, persistence_priority=ComponentPriority.PRIORITY_STATE, allow_dynamic=True):
    BROKEN_STATE_SET = TunableSet(description="""
        A set of state values that an object can be considered as broken (not usable) in the game.
        """, tunable=TunableStateValueReference())
    NON_SELLABLE_STATES = TunableSet(description="""
        A set of state values specifying that an object cannot be sold.
        """, tunable=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), allow_none=True)
    _on_state_changed = None

    def __init__(self, owner, *, states=(), state_triggers=(), unique_state_changes=None, delinquency_state_changes=None, timed_state_triggers=None, overlapping_slot_states=None):
        super().__init__(owner)
        self._state_reset_values = {}
        self._state_reset_if_time_passes_values = {}
        self._commodity_states = {}
        self._client_states = {}
        self._client_states_overrides = {}
        self._tested_states_on_add = {}
        self._tested_states_post_load = {}
        self._tested_states_on_location_changed = {}
        self._tested_states_on_reset = {}
        self._tested_states_on_save = {}
        self._applied_tested_states_on_bb_save = set()
        self._active_timed_triggers = {}
        self._stat_listeners = collections.defaultdict(list)
        self._state_triggers = state_triggers
        self._custom_distributables = StateComponentManagedDistributables()
        self._state_trigger_enabled = True
        self._unique_state_changes = unique_state_changes
        self._delinquency_state_changes = delinquency_state_changes
        self._timed_state_triggers = timed_state_triggers
        self._state_based_value_mod = 1.0
        self.overlapping_slot_states = overlapping_slot_states
        self.hovertip_requested = False
        self._active_dynamic_timed_state_triggers = []
        self.states_before_delinquency_dict = None
        self._slot_owner = None
        state_dict = {}
        for state_info in states:
            default_value = state_info.default_value
            if default_value is None:
                logger.error('State {} on object {} attempting to load with an invalid default_value {}.', state_info, owner, default_value, owner='tastle')
            else:
                if not isinstance(default_value, ObjectStateValue):
                    if len(default_value) == 0:
                        continue
                    default_value = weighted_random_item([(entry.weight, entry.state) for entry in default_value])
                    if default_value is None:
                        logger.error('State {} on object {} has un-tuned entries in its randomized default_value tuning.', state_info, owner, owner='tastle')
                    else:
                        state = default_value.state
                        state_dict[state] = default_value
                        if state_info.reset_to_default:
                            self._state_reset_values[state] = default_value
                        if state_info.reset_on_load_if_time_passes:
                            self._state_reset_if_time_passes_values[state] = default_value
                        self._client_states[state] = state_info.client_states
                        self._client_states_overrides[state] = state_info.client_states_overrides
                        if state_info.tested_states_on_add is not None:
                            self._tested_states_on_add[state] = state_info.tested_states_on_add
                        if state_info.tested_states_post_load is not None:
                            self._tested_states_post_load[state] = state_info.tested_states_post_load
                        if state_info.tested_states_on_location_changed is not None:
                            self._tested_states_on_location_changed[state] = state_info.tested_states_on_location_changed
                        if state_info.tested_states_on_reset is not None:
                            self._tested_states_on_reset[state] = state_info.tested_states_on_reset
                        if state_info.tested_states_on_save is not None:
                            self._tested_states_on_save[state] = state_info.tested_states_on_save
                        if state_info.apply_tested_states_on_bb_save:
                            self._applied_tested_states_on_bb_save.add(state)
                        self._do_first_time_state_added_actions(state)
                state = default_value.state
                state_dict[state] = default_value
                if state_info.reset_to_default:
                    self._state_reset_values[state] = default_value
                if state_info.reset_on_load_if_time_passes:
                    self._state_reset_if_time_passes_values[state] = default_value
                self._client_states[state] = state_info.client_states
                self._client_states_overrides[state] = state_info.client_states_overrides
                if state_info.tested_states_on_add is not None:
                    self._tested_states_on_add[state] = state_info.tested_states_on_add
                if state_info.tested_states_post_load is not None:
                    self._tested_states_post_load[state] = state_info.tested_states_post_load
                if state_info.tested_states_on_location_changed is not None:
                    self._tested_states_on_location_changed[state] = state_info.tested_states_on_location_changed
                if state_info.tested_states_on_reset is not None:
                    self._tested_states_on_reset[state] = state_info.tested_states_on_reset
                if state_info.tested_states_on_save is not None:
                    self._tested_states_on_save[state] = state_info.tested_states_on_save
                if state_info.apply_tested_states_on_bb_save:
                    self._applied_tested_states_on_bb_save.add(state)
                self._do_first_time_state_added_actions(state)
        if any(s.overridden_by is not None for s in state_dict):
            self._states = collections.OrderedDict()
            sorted_state_list = topological_sort(state_dict, lambda s: (s.overridden_by,), maintain_order=True)
        else:
            self._states = dict()
            sorted_state_list = state_dict
        self._states.update((state, state_dict[state]) for state in sorted_state_list)
        if unique_state_changes is not None:
            self._verify_unique_state_changes()

    def on_add(self):
        zone = services.current_zone()
        if zone is None:
            return
        if not zone.is_zone_running:
            return
        self._apply_tested_states_on_add()
        if isinstance(self.owner, ClientObjectMixin):
            self.owner.register_for_on_model_changed_callback(self._on_model_changed)

    def on_location_changed(self, old_location):
        if not self._tested_states_on_location_changed:
            return
        zone = services.current_zone()
        if zone is None:
            return
        if not zone.is_zone_running:
            return
        if self.owner.routing_component is not None and self.owner.routing_component.is_moving:
            return
        self._apply_tested_states_on_location_changed()

    def on_finalize_load(self):
        self._apply_tested_states_on_add()
        self._apply_tested_states_on_location_changed()
        self._apply_tested_states_post_load()
        if not self.apply_delinquent_states(from_load=True):
            self.clear_delinquent_states(from_load=True)
        if isinstance(self.owner, ClientObjectMixin):
            self.owner.register_for_on_model_changed_callback(self._on_model_changed)

    def apply_delinquent_states(self, utility=None, from_load=False):
        if self._delinquency_state_changes is None:
            return False
        if not services.utilities_manager().is_affected_object(self.owner):
            return False
        household = services.owning_household_of_active_lot()
        if household is None:
            return False
        for (state_utility, state_list) in self._delinquency_state_changes.items():
            if utility is not None:
                if state_utility is not utility:
                    continue
            elif household.bills_manager.is_utility_delinquent(state_utility):
                continue
            for state_value in state_list:
                self.apply_delinquent_state(state_utility, state_value, from_load=from_load)
        return True

    def apply_delinquent_state(self, utility, state_value, from_load=False):
        if self.state_value_active(state_value):
            return
        if self.states_before_delinquency_dict is None:
            self.states_before_delinquency_dict = defaultdict(list)
        self.states_before_delinquency_dict[utility].append(self.get_state(state_value.state))
        self.set_state(state_value.state, state_value, from_init=from_load, immediate=from_load)

    def clear_delinquent_states(self, utility=None, from_load=False):
        if not self.states_before_delinquency_dict:
            return
        if utility is None:
            for old_states in self.states_before_delinquency_dict.values():
                for old_state in old_states:
                    self.set_state(old_state.state, old_state, from_init=from_load, immediate=from_load)
            self.states_before_delinquency_dict = None
        else:
            for old_state in self.states_before_delinquency_dict.pop(utility, ()):
                self.set_state(old_state.state, old_state, from_init=from_load, immediate=from_load)
            if not self.states_before_delinquency_dict:
                self.states_before_delinquency_dict = None

    def _do_first_time_state_added_actions(self, state):
        if state.linked_stat is not None:
            self._commodity_states[state.linked_stat] = state

    def _apply_tested_states(self, tested_states_items:'Dict[TuningBlueprintBase, TestedStateValueReference]') -> 'None':
        resolver = SingleObjectResolver(self.owner)
        for (state, value) in tested_states_items:
            test_passed = False
            for tested_state in value.tested_states:
                if tested_state.tests.run_tests(resolver):
                    self.set_state(state, tested_state.state)
                    test_passed = True
                    break
            if not test_passed and value.fallback_state is not None:
                self.set_state(state, value.fallback_state)

    def _apply_tested_states_on_add(self) -> 'None':
        tested_states_items = self._tested_states_on_add.items()
        self._apply_tested_states(tested_states_items)

    def _apply_tested_states_post_load(self) -> 'None':
        tested_states_items = self._tested_states_post_load.items()
        self._apply_tested_states(tested_states_items)

    def _apply_tested_states_on_location_changed(self) -> 'None':
        tested_states_items = self._tested_states_on_location_changed.items()
        self._apply_tested_states(tested_states_items)

    def _get_tracker(self, state):
        if state.lot_based:
            current_zone = services.current_zone()
            lot = current_zone.lot
            return lot.get_tracker(state.linked_stat)
        else:
            return self.owner.get_tracker(state.linked_stat)

    def pre_add(self, *_, **__):
        for (state, value) in self.items():
            if state.linked_stat is not None:
                tracker = self._get_tracker(state)
                add = state.linked_stat.added_by_default(min_range=value.range.lower_bound, max_range=value.range.upper_bound)
                linked_stat = tracker.get_statistic(state.linked_stat, add=add)
                if linked_stat is not None:
                    linked_stat.state_backed = True
                if state.linked_stat.use_stat_value_on_initialization:
                    self.set_state_from_stat(state, linked_stat, preferred_value=value, force_update=True)
                else:
                    self.set_state(state, value, from_init=True)
            else:
                self.set_state(state, value, from_init=True)

    def on_remove_from_client(self, *_, **__):
        self._cleanup_client_state()

    def on_remove(self, *_, **__):
        if self.owner.is_sim or not services.current_zone().is_zone_shutting_down:
            self._cleanup_client_state()
            for state in self._commodity_states.values():
                stat_listeners = self._stat_listeners.get(state)
                if stat_listeners is not None:
                    tracker = self._get_tracker(state)
                    for listener in stat_listeners:
                        tracker.remove_listener(listener)
        for listeners in self._stat_listeners.values():
            listeners.clear()
        self._stat_listeners.clear()
        for timed_trigger in self._active_timed_triggers.values():
            timed_trigger.stop_active_alarm()
        self._active_timed_triggers = {}
        for timed_trigger in self._active_dynamic_timed_state_triggers:
            timed_trigger.stop_active_alarm()
        self._active_dynamic_timed_state_triggers = []
        if isinstance(self.owner, ClientObjectMixin):
            self.owner.unregister_for_on_model_changed_callback(self._on_model_changed)

    def on_post_load(self, *_, **__):
        if services.zone_spin_up_service().is_finished:
            self._apply_tested_states_post_load()
        (all_state_triggers, specific_state_triggers) = self._get_categorized_triggers()
        for (state, value) in self.items():
            self.owner.on_state_changed(state, value, value, False)
            if self._on_state_changed:
                self._on_state_changed(self.owner, state, value, value)
            for state_trigger in all_state_triggers:
                state_trigger.trigger_state(self.owner, value, value)
            self._apply_client_state(state, value, post_load_distributable_only=True)
        for state_trigger in specific_state_triggers:
            for at_state in state_trigger.at_states:
                try:
                    value = self.get_state(at_state)
                    state_trigger.trigger_state(self.owner, value, value)
                except KeyError:
                    pass

    def _get_categorized_triggers(self) -> 'Tuple[List[StateTrigger], List[StateTrigger]]':
        all_state_triggers = list()
        specific_state_triggers = list()
        if not self._state_trigger_enabled:
            return (all_state_triggers, specific_state_triggers)
        for state_trigger in self._state_triggers:
            if state_trigger.trigger_operation == StateTriggerOperation.NONE:
                all_state_triggers.append(state_trigger)
            else:
                specific_state_triggers.append(state_trigger)
        return (all_state_triggers, specific_state_triggers)

    def _persist_accross_gallery(self, state):
        if self.owner.is_downloaded and not state.persists_across_gallery:
            return True
        return False

    def component_reset(self, reset_reason):
        if reset_reason == ResetReason.BEING_DESTROYED:
            return
        if not self.owner.valid_for_distribution:
            return
        self.reset_states_to_default()

    @componentmethod
    def reset_states_to_default(self):
        resolver = SingleObjectResolver(self.owner)
        tested_new_values = {}
        for (state, value) in self._tested_states_on_reset.items():
            for tested_state in value.tested_states:
                if tested_state.tests.run_tests(resolver):
                    tested_new_values[state] = tested_state.state
                    break
        for (state, value) in self.items():
            new_value = self._state_reset_values.get(state, value)
            new_value = tested_new_values.get(state, new_value)
            if new_value != value:
                self.set_state(state, new_value)
            else:
                self._trigger_on_state_changed(state, value, new_value)

    def reset_state_to_default(self, fallback_state):
        state = fallback_state.state
        value = self._states[state]
        new_value = self._state_reset_values.get(state, None)
        if state in self._tested_states_on_reset:
            resolver = SingleObjectResolver(self.owner)
            tested_value = self._tested_states_on_reset[state]
            for tested_state in tested_value.tested_states:
                if tested_state.tests.run_tests(resolver):
                    new_value = tested_state.state
                    break
        if new_value is None:
            new_value = fallback_state
        if new_value is not None:
            if new_value is not value:
                self.set_state(state, new_value)
            else:
                self._trigger_on_state_changed(state, value, new_value)

    def pre_parent_change(self, parent):
        if self.enter_carry_state is None and parent is not None and parent.is_sim:
            for value in self.values():
                if not value.allowances.allow_in_carry:
                    logger.error('Attempting to pick up object {} when its current state value {} is not compatible with carry.', self, value, owner='tastle')
        elif self.exit_carry_state is None:
            if parent is None or not parent.is_sim:
                for value in self.values():
                    if not value.allowances.allow_out_of_carry:
                        logger.error('Attempting to put down object {} when its current state value {} is not compatible with put down.', self, value, owner='tastle')

    def on_parent_change(self, parent):
        if parent is not None and parent.is_sim:
            enter_carry_state = self.enter_carry_state
            if enter_carry_state is not None:
                self.set_state(enter_carry_state.state, enter_carry_state)
        elif parent is None or not parent.is_sim:
            exit_carry_state = self.exit_carry_state
            if exit_carry_state is not None:
                self.set_state(exit_carry_state.state, exit_carry_state)

    @componentmethod_with_fallback(DEFAULT)
    def _set_placed_outside(self):
        outside_placement_state = self.outside_placement_state
        if outside_placement_state is not None:
            self.set_state(outside_placement_state.state, outside_placement_state)

    @componentmethod_with_fallback(DEFAULT)
    def _set_placed_inside(self):
        inside_placement_state = self.inside_placement_state
        if inside_placement_state is not None:
            self.set_state(inside_placement_state.state, inside_placement_state)

    @componentmethod_with_fallback(DEFAULT)
    def _set_placed_on_natural_ground(self) -> 'None':
        if self.is_natural_ground_switch_locked:
            return
        on_natural_ground_placement_state = self.on_natural_ground_placement_state
        if on_natural_ground_placement_state is not None:
            self.set_state(on_natural_ground_placement_state.state, on_natural_ground_placement_state)

    @componentmethod_with_fallback(DEFAULT)
    def _set_placed_off_natural_ground(self) -> 'None':
        if self.is_natural_ground_switch_locked:
            return
        off_natural_ground_placement_state = self.off_natural_ground_placement_state
        if off_natural_ground_placement_state is not None:
            self.set_state(off_natural_ground_placement_state.state, off_natural_ground_placement_state)

    @componentmethod_with_fallback(DEFAULT)
    def on_placed_in_slot(self, new_slot_owner:'GameObject') -> 'None':
        self._slot_owner = new_slot_owner
        if self._unique_state_changes:
            resolver = DoubleObjectResolver(self.owner, new_slot_owner)
            for state_tuning in self._unique_state_changes.slot_placement:
                if state_tuning.tests.run_tests(resolver):
                    self.set_state(state_tuning.state.state, state_tuning.state)
        for (state, value) in self.items():
            self._apply_client_state(state, value)

    @componentmethod_with_fallback(DEFAULT)
    def on_removed_from_slot(self, new_slot_owner:'GameObject') -> 'None':
        self._slot_owner = None
        if self._unique_state_changes:
            resolver = DoubleObjectResolver(self.owner, new_slot_owner)
            for state_tuning in self._unique_state_changes.slot_removal:
                if state_tuning.tests.run_tests(resolver):
                    self.set_state(state_tuning.state.state, state_tuning.state)
        for (state, value) in self.items():
            self._apply_client_state(state, value)

    def _on_model_changed(self, owner:'GameObject', old_model_key:'sims4.resources.Key', new_model_key:'sims4.resources.Key') -> 'None':
        self._custom_distributables.restart_model_swap_distributables(owner)

    @componentmethod_with_fallback(DEFAULT)
    def _surface_type_changed(self):
        if self._unique_state_changes is not None and self._unique_state_changes.surface_type_placement_states is not None:
            if self.owner.location.routing_surface is None:
                surface_type = SurfaceType.SURFACETYPE_WORLD
            else:
                surface_type = self.owner.location.routing_surface.type
            state_to_change = self._unique_state_changes.surface_type_placement_states.get(surface_type, None)
            if state_to_change is not None:
                self.set_state(state_to_change.state, state_to_change)

    def on_added_to_inventory(self):
        self._custom_distributables.stop_inventory_distributables()

    def on_removed_from_inventory(self):
        self._custom_distributables.restart_inventory_distributables()

    def component_super_affordances_gen(self, **kwargs):
        for state_value in self.values():
            yield from state_value.get_provided_super_affordances_gen()

    @componentmethod
    def add_state_changed_callback(self, callback):
        if not self._on_state_changed:
            self._on_state_changed = CallableList()
        self._on_state_changed.append(callback)

    @componentmethod
    def remove_state_changed_callback(self, callback):
        self._on_state_changed.remove(callback)
        if not self._on_state_changed:
            del self._on_state_changed

    @property
    def enter_carry_state(self):
        if self._unique_state_changes is not None:
            return self._unique_state_changes.enter_carry_state

    @property
    def exit_carry_state(self):
        if self._unique_state_changes is not None:
            return self._unique_state_changes.exit_carry_state

    @property
    def outside_placement_state(self):
        if self._unique_state_changes is not None:
            return self._unique_state_changes.outside_placement_state

    @property
    def inside_placement_state(self):
        if self._unique_state_changes is not None:
            return self._unique_state_changes.inside_placement_state

    @property
    def on_natural_ground_placement_state(self):
        if self._unique_state_changes is not None:
            return self._unique_state_changes.on_natural_ground_placement_state

    @property
    def off_natural_ground_placement_state(self):
        if self._unique_state_changes is not None:
            return self._unique_state_changes.off_natural_ground_placement_state

    @property
    def natural_ground_placement_lock(self) -> 'Optional[ObjectStateValue]':
        if self._unique_state_changes is not None:
            return self._unique_state_changes.natural_ground_placement_lock

    @property
    def is_natural_ground_switch_locked(self) -> 'bool':
        natural_ground_lock_state_value = self.natural_ground_placement_lock
        if natural_ground_lock_state_value is not None:
            return self.state_value_active(natural_ground_lock_state_value)
        return False

    def enable_natural_ground_switch_lock(self) -> 'None':
        natural_ground_lock_state_value = self.natural_ground_placement_lock
        if natural_ground_lock_state_value is None:
            logger.warn('Attempting to set natural_ground_placement_lock for {} when it has not been declared.', self.owner, owner='myakubek')
            return
        self.set_state(natural_ground_lock_state_value.state, natural_ground_lock_state_value)

    @property
    def delinquency_state_changes(self):
        return self._delinquency_state_changes

    def keys(self):
        return self._states.keys()

    def items(self):
        return self._states.items()

    def values(self):
        return self._states.values()

    @componentmethod
    def get_client_states(self, state):
        return self._client_states[state].keys()

    @componentmethod_with_fallback(lambda state: False)
    def has_state(self, state):
        return state in self._states

    @componentmethod_with_fallback(lambda *_, **__: False)
    def state_value_active(self, state_value):
        return state_value is self._states.get(state_value.state)

    @componentmethod
    def get_state(self, state):
        return self._states[state]

    @componentmethod_with_fallback(lambda : None)
    def get_object_rarity_string(self):
        if not self.has_state(ObjectCollectionData.COLLECTED_RARITY_STATE):
            return
        rarity = ObjectCollectionData.COLLECTION_RARITY_MAPPING[self.get_state(ObjectCollectionData.COLLECTED_RARITY_STATE)].text_value
        return rarity

    @componentmethod_with_fallback(lambda : None)
    def get_object_quality_string(self):
        if not self.has_state(CraftingTuning.QUALITY_STATE):
            return
        quality = CraftingTuning.QUALITY_STATE_VALUE_MAP[self.get_state(CraftingTuning.QUALITY_STATE)].state_string
        return quality

    @componentmethod
    def does_state_reset_on_load(self, state):
        return state in self._state_reset_if_time_passes_values

    @componentmethod
    def copy_state_values(self, other_object, state_list=DEFAULT):
        if other_object.has_component(STATE_COMPONENT):
            state_list = self._states.keys() if state_list is DEFAULT else state_list
            for state in list(state_list):
                if other_object.has_state(state):
                    state_value = other_object.get_state(state)
                    self.set_state(state, state_value)

    @componentmethod
    def is_object_usable(self):
        for state_value in StateComponent.BROKEN_STATE_SET:
            if self.state_value_active(state_value):
                return False
        return True

    @property
    def state_based_value_mod(self):
        return self._state_based_value_mod

    @componentmethod
    def is_sell_disabled(self) -> 'bool':
        for state_value in StateComponent.NON_SELLABLE_STATES:
            if state_value is not None and self.state_value_active(state_value):
                return True
        return False

    @componentmethod_with_fallback(lambda : None)
    def is_sell_disabled_from_component(self):
        return self.is_sell_disabled()

    @state_based_value_mod.setter
    def state_based_value_mod(self, value):
        self._state_based_value_mod = value
        update_tooltip = self.owner.get_tooltip_field(TooltipFieldsComplete.simoleon_value) is not None
        self.owner.update_current_value(update_tooltip)

    def _verify_unique_state_changes(self) -> 'None':
        enter_carry_state = self.enter_carry_state
        exit_carry_state = self.exit_carry_state
        outside_placement_state = self.outside_placement_state
        inside_placement_state = self.inside_placement_state
        on_natural_ground_placement_state = self.on_natural_ground_placement_state
        off_natural_ground_placement_state = self.off_natural_ground_placement_state
        natural_ground_placement_lock = self.natural_ground_placement_lock
        if enter_carry_state is not None:
            if not enter_carry_state.allowances.allow_in_carry:
                logger.error('Attempting to set enter_carry_state for {} to state value {} which is not compatible with carry. Please fix in tuning.', self.owner, enter_carry_state, owner='tastle')
                self._unique_state_changes.enter_carry_state = None
        if exit_carry_state is not None:
            if not exit_carry_state.allowances.allow_out_of_carry:
                logger.error('Attempting to set exit_carry_state for {} to state value {} which is not compatible with carry. Please fix in tuning.', self.owner, exit_carry_state, owner='tastle')
                self._unique_state_changes.exit_carry_state = None
        if outside_placement_state is not None:
            if not outside_placement_state.allowances.allow_outside:
                logger.error('Attempting to set outside_placement_state for {} to state value {} which is not compatible with outside placement. Please fix in tuning.', self.owner, outside_placement_state, owner='tastle')
                self._unique_state_changes.outside_placement_state = None
        if inside_placement_state is not None:
            if not inside_placement_state.allowances.allow_inside:
                logger.error('Attempting to set inside_placement_state for {} to state value {} which is not compatible with inside placement. Please fix in tuning.', self.owner, inside_placement_state, owner='tastle')
                self._unique_state_changes.inside_placement_state = None
        if on_natural_ground_placement_state is not None:
            if not on_natural_ground_placement_state.allowances.allow_on_natural_ground:
                logger.error('Attempting to set on_natural_ground_placement_state for {} to state value {} which is not compatible with placement on natural ground. Please fix in tuning.', self.owner, on_natural_ground_placement_state, owner='tastle')
                self._unique_state_changes.on_natural_ground_placement_state = None
        if off_natural_ground_placement_state is not None:
            if not off_natural_ground_placement_state.allowances.allow_off_natural_ground:
                logger.error('Attempting to set off_natural_ground_placement_state for {} to state value {} which is not compatible with placement off of natural ground. Please fix in tuning.', self.owner, off_natural_ground_placement_state, owner='tastle')
                self._unique_state_changes.off_natural_ground_placement_state = None
        if natural_ground_placement_lock is not None:
            if not (on_natural_ground_placement_state and off_natural_ground_placement_state):
                logger.error('Attempting to set natural_ground_placement_lock for {} to state value {} when natural ground placement states have not been declared. Please fix in tuning.', self.owner, natural_ground_placement_lock, owner='myakubek')
                self._unique_state_changes.natural_ground_placement_lock = None
            natural_ground_lock_state = natural_ground_placement_lock.state
            if self.has_state(natural_ground_lock_state) is False:
                logger.error('Attempting to set natural_ground_placement_lock for {} to state value {} when the object does not have the corresponding state {} set up. Please fix in tuning.', self.owner, natural_ground_placement_lock, natural_ground_lock_state, owner='myakubek')
                self._unique_state_changes.natural_ground_placement_lock = None

    def _check_allowances(self, new_value, from_load=False):
        if self.owner.manager is None:
            return True
        owner_parent = self.owner.parent
        if not new_value.allowances.allow_in_carry and owner_parent is not None and owner_parent.is_sim:
            logger.error('Attempting to set the state of object {}, currently being carried by {} to state value {}, which is not allowed to be set during carry.', self.owner, owner_parent, new_value, owner='tastle')
            return False
        if not new_value.allowances.allow_out_of_carry and owner_parent is None:
            logger.error('Attempting to set the state of object {}, currently not being carried to state value {}, which is not allowed to be set outside of carry.', self.owner, new_value, owner='tastle')
            return False
        is_outside = self.owner.is_outside
        if not new_value.allowances.allow_outside and is_outside and is_outside is not None:
            logger.error('Attempting to set the state of object {}, currently outside to state value {}, which is not allowed to be set outside.', self.owner, new_value, owner='tastle')
            return False
        if not new_value.allowances.allow_inside and not is_outside and is_outside is not None:
            logger.error('Attempting to set the state of object {}, currently inside to state value {}, which is not allowed to be set inside.', self.owner, new_value, owner='tastle')
            return False
        if not from_load:
            is_on_natural_ground = self.owner.is_on_natural_ground()
            if is_on_natural_ground is None:
                return True
            if not new_value.allowances.allow_on_natural_ground and is_on_natural_ground and is_on_natural_ground is not None:
                logger.error('Attempting to set the state of object {}, currently on natural ground to state value {}, which is not allowed to be set on natural ground.', self.owner, new_value, owner='tastle')
                return False
            elif not new_value.allowances.allow_off_natural_ground and not is_on_natural_ground and is_on_natural_ground is not None:
                logger.error('Attempting to set the state of object {}, currently not on natural ground to state value {}, which is not allowed to be set when not on natural ground.', self.owner, new_value, owner='tastle')
                return False
        return True

    @componentmethod
    def set_dynamic_timed_state(self, op, delay):
        self._active_dynamic_timed_state_triggers.append(TimedStateChange(self, self.owner, None, [op], delay))

    @componentmethod
    def set_state_dynamically(self, state, new_value, seed_value, **kwargs):
        if state not in self._states:
            if state.overridden_by is not None:
                logger.error('It is unsupported to dynamically set a state that specifies overridden_by')
            self._states[state] = seed_value
        self.set_state(state, new_value, **kwargs)

    @componentmethod
    def set_state(self, state, new_value, from_stat=False, from_init=False, from_load=False, immediate=False, force_update=False, from_sync=False, **kwargs):
        if not from_sync:
            if from_init or from_load:
                synced_objects = services.object_manager().get_objects_matching_tags(state.sync_tags, match_any=True).difference([self.owner])
                if synced_objects:
                    obj = next(iter(synced_objects))
                    new_value = obj.get_state(state)
                    from_sync = True
        if not (state.sync_tags and self._check_allowances(new_value, from_load=from_load)):
            return
        value_force_added = False
        if state not in self._states:
            if new_value.force_add_state:
                self._states[state] = new_value
                self._do_first_time_state_added_actions(state)
                value_force_added = True
            else:
                state_name = state.__name__ if state is not None else '<None>'
                logger.warn("Attempting to set the value {} of the '{}' state on object {}, but the object's definition ({}) isn't tuned to have that state, and force_add_state is false.", new_value, state_name, self.owner, self.owner.definition.name)
                return
        old_value = self._states[state]
        if not from_init:
            if new_value == old_value and not (not force_update and not value_force_added):
                return
            self._states[state] = new_value
            if not from_stat and not from_load:
                stat_type = state.linked_stat
                if stat_type in self._commodity_states:
                    tracker = self._get_tracker(state)
                    if self.owner.is_stat_type_locked(stat_type):
                        return
            if new_value != old_value or value_force_added:
                current_zone_id = services.current_zone_id()
                if current_zone_id is not None:
                    services.get_event_manager().process_events_for_household(test_events.TestEvent.ObjectStateChange, household=services.owning_household_of_active_lot(), custom_keys=(new_value,), changed_object=self.owner)
        logger.debug('State change: {} -> {} ({})', old_value, new_value, 'from_init' if from_init else 'from_stat' if from_stat else 'normal')
        self._states[state] = new_value
        if not from_load and new_value.send_telemetry_on_state_change:
            current_zone = services.current_zone()
            if current_zone is not None and current_zone.is_zone_running:
                send_state_change_telemetry(self.owner, old_value, new_value, from_init, from_stat, from_sync)
        if new_value.super_affordances or old_value.super_affordances:
            affordance_provider = new_value if new_value.super_affordances else old_value
            self.owner.update_component_commodity_flags(affordance_provider=affordance_provider)
        if not from_stat or from_init:
            self._set_stat_to_value(state, new_value, from_init=from_init)
        self._trigger_on_state_changed(state, old_value, new_value, immediate=immediate, from_init=from_init, **kwargs)
        caches.clear_all_caches()
        if state.sync_tags:
            if not from_load:
                synced_objects = services.object_manager().get_objects_matching_tags(state.sync_tags, match_any=True).difference([self.owner])
                if synced_objects:
                    for obj in synced_objects:
                        obj.set_state(state, new_value, immediate=immediate, force_update=force_update, from_sync=True)

    @componentmethod
    def get_state_value_from_stat_type(self, stat_type):
        for (state, value) in self.items():
            linked_stat = getattr(state, 'linked_stat', None)
            if linked_stat is not None and linked_stat is stat_type:
                return value

    @property
    def state_trigger_enabled(self):
        return self._state_trigger_enabled

    @state_trigger_enabled.setter
    def state_trigger_enabled(self, value):
        self._state_trigger_enabled = value

    def _trigger_on_state_changed(self, state, old_value, new_value, immediate=False, from_init=False, from_creation=False, **kwargs):
        if not self._apply_client_state(state, new_value, immediate=immediate, **kwargs):
            return
        owner_id = self.owner.id
        if self.owner.is_in_inventory():
            manager = services.inventory_manager()
        elif self.owner.is_social_group:
            manager = services.social_group_manager()
        else:
            manager = services.object_manager()
        self._add_stat_listener(state, new_value)
        self.owner.on_state_changed(state, old_value, new_value, from_init)
        if hasattr(self.owner, 'parts') and self.owner.parts:
            for part in self.owner.parts:
                if new_value in part.disabling_states:
                    part.add_disabling_state(new_value)
                if old_value != new_value and old_value in part.disabling_states:
                    part.remove_disabling_state(old_value)
        timed_state_trigger_on_load = False
        process_timed_state_triggers = True if self._timed_state_triggers is not None and new_value in self._timed_state_triggers else False
        if process_timed_state_triggers:
            timed_state_trigger_on_load = self._timed_state_triggers[new_value].trigger_on_load
        if owner_id not in manager and not from_creation:
            if timed_state_trigger_on_load:
                if old_value in self._active_timed_triggers:
                    self._active_timed_triggers[old_value].stop_active_alarm()
                    del self._active_timed_triggers[old_value]
                if new_value in self._active_timed_triggers:
                    logger.error("adding TimedStateChange for {} from {} on load when it's already there.", new_value, old_value)
                    self._active_timed_triggers[new_value].stop_active_alarm()
                    del self._active_timed_triggers[new_value]
                self._active_timed_triggers[new_value] = TimedStateChange(self, self.owner, new_value, self._timed_state_triggers[new_value].ops)
            return
        if self._on_state_changed:
            self._on_state_changed(self.owner, state, old_value, new_value)
        if old_value in self._active_timed_triggers:
            self._active_timed_triggers[old_value].stop_active_alarm()
            del self._active_timed_triggers[old_value]
        if process_timed_state_triggers:
            if new_value in self._active_timed_triggers:
                logger.error("adding TimedStateChange for {} from {} when it's already there.", new_value, old_value)
                self._active_timed_triggers[new_value].stop_active_alarm()
                del self._active_timed_triggers[new_value]
            self._active_timed_triggers[new_value] = TimedStateChange(self, self.owner, new_value, self._timed_state_triggers[new_value].ops)
        if self._state_trigger_enabled:
            for state_trigger in self._state_triggers:
                state_trigger.trigger_state(self.owner, old_value, new_value, immediate=immediate)
                if self.owner.state_component is None:
                    break

    def disable_timed_state_trigger(self, timed_state, timed_state_change):
        if timed_state is None:
            if timed_state_change in self._active_dynamic_timed_state_triggers:
                self._active_dynamic_timed_state_triggers.remove(timed_state_change)
                return
            logger.error('Dynamic timed state change {} finished its alarm but was not set as active for object {}', timed_state_change, self.owner, owner='amwu')
            return
        if timed_state in self._active_timed_triggers:
            del self._active_timed_triggers[timed_state]
            return
        logger.error('Timed state {} finished its alarm but was not set as active for object {}', timed_state, self.owner, owner='camilogarcia')

    def is_state_timed_trigger_active(self, active_state, timed_state_change):
        return self._active_timed_triggers.get(active_state) is timed_state_change or timed_state_change in self._active_dynamic_timed_state_triggers

    def _get_values_for_state(self, state):
        if state in self._states:
            return state.values

    def _clear_stat_listeners(self, tracker, stat_listeners):
        if stat_listeners:
            for listener in stat_listeners:
                tracker.remove_listener(listener)
            del stat_listeners[:]

    def _add_stat_listener(self, state, new_value):
        stat_type = state.linked_stat
        if stat_type in self._commodity_states:
            value_list = self._get_values_for_state(state)
            tracker = self._get_tracker(state)
            stat_listeners = self._stat_listeners[state]
            self._clear_stat_listeners(tracker, stat_listeners)
            if not tracker.has_statistic(stat_type) and stat_type.added_by_default():
                tracker.add_statistic(stat_type)
            lower_value = None
            upper_value = None
            value_index = value_list.index(new_value)
            if value_index > 0:
                lower_value = value_list[value_index - 1]
            if value_index < len(value_list) - 1:
                upper_value = value_list[value_index + 1]

            def add_listener(preferred_value, threshold):
                listener = None

                def callback(stat_type):
                    if listener is not None:
                        tracker.remove_listener(listener)
                        if listener in stat_listeners:
                            stat_listeners.remove(listener)
                    self.set_state_from_stat(state, stat_type, preferred_value=preferred_value)

                listener = tracker.create_and_add_listener(stat_type, threshold, callback)
                if listener is not None:
                    stat_listeners.append(listener)

            if lower_value is not None:
                threshold = sims4.math.Threshold()
                threshold.value = new_value.range.lower_bound
                threshold.comparison = operator.lt
                add_listener(lower_value, threshold)
            if upper_value is not None:
                threshold = sims4.math.Threshold()
                threshold.value = new_value.range.upper_bound
                threshold.comparison = operator.gt
                add_listener(upper_value, threshold)

    def _set_stat_to_value(self, state, state_value, from_init=False):
        stat_type = state.linked_stat
        if stat_type in self._commodity_states:
            tracker = self._get_tracker(state)
            self._clear_stat_listeners(tracker, self._stat_listeners[state])
            tracker.set_value(stat_type, state_value.value, add=True, from_init=from_init)
            return True

    @staticmethod
    def get_state_from_stat_value(state, stat_value, preferred_value=None):
        min_d = MAX_FLOAT
        new_value = None
        for value in state.values:
            if value.range.lower_bound <= stat_value <= value.range.upper_bound:
                if value is preferred_value:
                    new_value = value
                    break
                d = abs(stat_value - value.value)
                if d < min_d:
                    min_d = d
                    new_value = value
        if new_value is None:
            for value in state.values:
                d = abs(stat_value - value.value)
                if d < min_d:
                    min_d = d
                    new_value = value
            logger.warn("{}: State values don't have full coverage of the commodity range. {} has no corresponding state value.  Falling back to closest option, {}.", state, stat_value, new_value)
        return new_value

    @staticmethod
    def get_state_from_stat(obj, state, stat=DEFAULT, preferred_value=None):
        if stat is DEFAULT:
            stat = state.linked_stat
        stat_type = stat.stat_type
        tracker = obj.get_tracker(stat_type)
        stat_value = tracker.get_value(stat_type)
        return StateComponent.get_state_from_stat_value(state, stat_value, preferred_value)

    def set_state_from_stat(self, state, stat, preferred_value=None, from_init=False, **kwargs):
        if state.lot_based:
            current_zone = services.current_zone()
            target = current_zone.lot
        else:
            target = self.owner
        if stat is None:
            stat = state.linked_stat
        new_value = self.get_state_from_stat(target, state, stat, preferred_value)
        if new_value is None:
            tracker = self._get_tracker(state)
            stat_value = tracker.get_value(stat)
            logger.warn('Statistic change {} with value {} does not correspond to a {} state', stat, stat_value, state)
        if self.owner.state_component is None:
            self.owner.add_component(StateComponent(self.owner))
        logger.debug('Statistic change triggering state change: {} --> {}', stat, new_value)
        self.set_state(state, new_value, from_stat=True, from_init=from_init, **kwargs)

    def _get_overridden_client_states(self, overrides_list:'List[TunableClientStateTestedOverrides]') -> 'List[StateChangeOperation]':
        obj_resolver = SingleObjectResolver(self.owner)
        passed_overrides_list = []
        for override in overrides_list:
            should_test_parent = override.test_parent_if_slotted and self._slot_owner
            resolver = SingleObjectResolver(self._slot_owner) if should_test_parent else obj_resolver
            if override.tests.run_tests(resolver):
                passed_overrides_list.append(override.state_change_op)
        return passed_overrides_list

    def _client_states_gen(self, value:'ObjectStateValue') -> 'StateChangeOperation':
        overridden_states = self._get_overridden_client_states(value.tested_client_state_overrides)
        if overridden_states:
            yield from overridden_states
        else:
            yield value.new_client_state
        used_overridden = False
        if value.state in self._client_states_overrides and value in self._client_states_overrides[value.state]:
            overridden_states = self._get_overridden_client_states(self._client_states_overrides[value.state][value])
            if overridden_states:
                used_overridden = True
                yield from overridden_states
        if value.state in self._client_states and not used_overridden:
            client_states_for_state = self._client_states[value.state]
            if value in client_states_for_state:
                new_client_state = client_states_for_state[value]
                if new_client_state is not None:
                    yield new_client_state

    @componentmethod
    def get_component_managed_state_distributable(self, attr_name, state):
        return self._custom_distributables.get_distributable(attr_name, state)

    def _apply_client_state(self, state, value, immediate=False, post_load_distributable_only=False, **kwargs):
        target = self.owner if not self.owner.is_social_group else self.owner.anchor
        for new_client_state in self._client_states_gen(value):
            result = new_client_state.apply(target, self._custom_distributables, state, value, immediate=immediate, post_load_distributable_only=post_load_distributable_only, **kwargs)
            if not result:
                return result
        if state.overridden_by is not None and self.has_state(state.overridden_by):
            self._apply_client_state(state.overridden_by, self.get_state(state.overridden_by), immediate=immediate)
        return True

    def _cleanup_client_state(self):
        self._custom_distributables.cleanup()

    def component_anim_overrides_gen(self):
        for state_value in self._states.values():
            if state_value.anim_overrides is not None:
                yield state_value.anim_overrides

    def on_hovertip_requested(self):
        if not self.hovertip_requested:
            self.hovertip_requested = True
            return_val = False
            for state in self.keys():
                distributeable = self._custom_distributables.get_distributable('ui_metadata', state)
                if distributeable is not None:
                    return_val = True
                    distributeable.start()
            return return_val
        return False

    @componentmethod
    def add_client_state_suppressor(self, suppressor):
        self._custom_distributables.add_client_state_suppressor(suppressor)
        self.owner.on_client_suppressor_added()

    @componentmethod
    def remove_client_state_suppressor(self, suppressor):
        self._custom_distributables.remove_client_state_suppressor(suppressor)
        self.owner.on_client_suppressor_removed(self._custom_distributables.has_client_state_supressors)

    def handle_overlapping_slots(self, child, location=None, new_parent=None):
        if child.is_prop:
            return
        slot_types = set(self.overlapping_slot_states.keys())
        if self.owner is child:
            if location is None:
                return
            parent = location.parent
        else:
            parent = self.owner.parent
        runtime_slots = list(parent.get_runtime_slots_gen(slot_types=slot_types, bone_name_hash=None))
        parenting = location is not None
        for slot in runtime_slots:
            if not parenting:
                if slot.slot_name_hash == child.location.slot_hash:
                    break
            elif slot.slot_name_hash == location.slot_hash:
                break
        else:
            slot = None
        if slot is not None:
            for slot_type in slot.slot_types:
                state_tuning = self.overlapping_slot_states.get(slot_type, None)
                if state_tuning is None:
                    continue
                if parenting:
                    self.set_state(state_tuning.state_value_reference, state_tuning.state_to_apply_on_parent)
                elif new_parent is UNSET:
                    self.set_state(state_tuning.state_value_reference, state_tuning.state_to_apply_on_deletion)
                elif new_parent is not None and new_parent.is_sim:
                    self.set_state(state_tuning.state_value_reference, state_tuning.state_to_apply_on_unparent_by_sim)
                else:
                    self.set_state(state_tuning.state_value_reference, state_tuning.state_to_apply_on_unparent)

    def _save_state_data(self, from_bb:'bool'=False):
        states_data = []
        states_before_delinquency_data = []

        def save_state_and_value(state, value):
            save = protocols.StateComponentState()
            new_value = self._state_reset_if_time_passes_values.get(state, value)
            if state in self._tested_states_on_save:
                resolver = SingleObjectResolver(self.owner)
                tested_value = self._tested_states_on_save[state]
                for tested_state in tested_value.tested_states:
                    if tested_state.tests.run_tests(resolver):
                        new_value = tested_state.state
                        if from_bb and state in self._applied_tested_states_on_bb_save:
                            self.set_state(state, new_value)
                        break
            save.state_name_hash = state.guid64
            save.value_name_hash = new_value.guid64
            return save

        for (state, value) in self._states.items():
            save = save_state_and_value(state, value)
            states_data.append(save)
            logger.info('[PERSISTENCE]: state {}({}).', state, value)
        if self.states_before_delinquency_dict:
            for states in self.states_before_delinquency_dict.values():
                for state in states:
                    save = save_state_and_value(state.state, state)
                    states_before_delinquency_data.append(save)
                    logger.info('[PERSISTENCE]: state before delinquency{}({}).', state.state, state)
        return (states_data, states_before_delinquency_data)

    def save(self, persistence_master_message, from_bb:'bool'=False, **kwargs):
        persistable_data = protocols.PersistenceMaster.PersistableData()
        persistable_data.type = protocols.PersistenceMaster.PersistableData.StateComponent
        state_save = persistable_data.Extensions[protocols.PersistableStateComponent.persistable_data]
        logger.info('[PERSISTENCE]: ----Start saving state component of {0}.', self.owner)
        (states_data, states_before_delinquency_data) = self._save_state_data(from_bb=from_bb)
        state_save.states.extend(states_data)
        state_save.states_before_delinquency.extend(states_before_delinquency_data)
        persistence_master_message.data.extend([persistable_data])
        logger.info('[PERSISTENCE]: ----End saving state component of {0}.', self.owner)

    def _get_delinquent_utility_from_state_value(self, state_value):
        if self._delinquency_state_changes is None:
            return
        for (utility, state_value_list) in self._delinquency_state_changes.items():
            for delinquency_state_value in state_value_list:
                if delinquency_state_value.state is state_value.state:
                    return utility

    def _load_state_and_value(self, state_info):
        object_state_manager = services.get_instance_manager(sims4.resources.Types.OBJECT_STATE)
        state = object_state_manager.get(state_info.state_name_hash)
        if state is None:
            logger.info('Trying to load unavailable OBJECT_STATE resource: {}', state_info.state_name_hash)
            return (None, None)
        value = object_state_manager.get(state_info.value_name_hash)
        if value is None:
            if state.failed_to_load_state_value is None:
                logger.warn("Attempting to load an invalid object state value on {0}. Likely means out of date tuning was persisted. Leaving state '{1}' set to default.", self.owner, state.__name__)
                return (None, None)
            value = state.failed_to_load_state_value
        if state not in self._states:
            logger.warn("Loading a state {} that is valid but not part of the Object Component. Likely means out dated tuning for {}'s state component was persisted.", str(state), self.owner)
            linked_stat = state.linked_stat
            if linked_stat is not None:
                tracker = self.owner.get_tracker(linked_stat)
                if tracker is not None:
                    if tracker.statistics_to_skip_load is None:
                        tracker.statistics_to_skip_load = set()
                    tracker.statistics_to_skip_load.add(linked_stat)
            return (None, None)
        return (state, value)

    def load(self, state_component_message):
        state_component_data = state_component_message.Extensions[protocols.PersistableStateComponent.persistable_data]
        logger.info('[PERSISTENCE]: ----Start loading state component of {0}.', self.owner)
        for state_info in state_component_data.states:
            (state, value) = self._load_state_and_value(state_info)
            if not state is None:
                if value is None:
                    continue
                if self._persist_accross_gallery(state):
                    continue
                logger.info('[PERSISTENCE]: {}({}).', state, value)
                self.set_state(state, value, from_load=True)
        if state_component_data.states_before_delinquency:
            for state_info in state_component_data.states_before_delinquency:
                (state, value) = self._load_state_and_value(state_info)
                if not state is None:
                    if value is None:
                        continue
                    utility = self._get_delinquent_utility_from_state_value(value)
                    if utility is None:
                        continue
                    logger.info('[PERSISTENCE]: {}({}).', state, value)
                    if self.states_before_delinquency_dict is None:
                        self.states_before_delinquency_dict = defaultdict(list)
                    self.states_before_delinquency_dict[utility].append(value)
        logger.info('[PERSISTENCE]: ----End loading state component of {0}.', self.owner)

    @classmethod
    def on_failed_to_load_component(cls, owner, persistable_data):
        state_component_data = persistable_data.Extensions[protocols.PersistableStateComponent.persistable_data]
        object_state_manager = services.get_instance_manager(sims4.resources.Types.OBJECT_STATE)
        for state_info in itertools.chain(state_component_data.states, state_component_data.states_before_delinquency):
            state = object_state_manager.get(state_info.state_name_hash)
            if state is None:
                continue
            linked_stat = state.linked_stat
            if linked_stat is None:
                continue
            tracker = owner.get_tracker(linked_stat)
            if tracker.statistics_to_skip_load is None:
                tracker.statistics_to_skip_load = set()
            tracker.statistics_to_skip_load.add(linked_stat)

class StateTriggerOperation(enum.Int):
    AND = 0
    OR = 1
    NONE = 2

class TunableStateTriggerTestVariant(TunableVariant):

    def __init__(self, description='A single tunable test.', **kwargs):
        super().__init__(object_criteria=objects.object_tests.ObjectCriteriaTest.TunableFactory(locked_args={'tooltip': None}), festival_running=FestivalRunningTest.TunableFactory(locked_args={'tooltip': None}), next_festival=NextFestivalTest.TunableFactory(locked_args={'tooltip': None}), description=description, **kwargs)

class TunableStateTriggerTestSet(event_testing.tests.TestListLoadingMixin):
    DEFAULT_LIST = event_testing.tests.TestList()

    def __init__(self, description=None, **kwargs):
        if description is None:
            description = 'A list of tests.  All tests must succeed to pass the TestSet.'
        super().__init__(description=description, tunable=TunableStateTriggerTestVariant(), **kwargs)

class TimedStateChangeOp(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'states_to_trigger': TunableList(description="""
            List of states to trigger.
            """, tunable=TunableStateValueReference(pack_safe=True)), 'random_states_to_trigger': TunableList(description="""
            List of randomly weighted states to trigger.  Only one will be selected and entries
            that fail their tests will not be eligible for selection.
            """, tunable=TunableTuple(weight=Tunable(tunable_type=int, default=1), tests=TunableTestSet(), state_value=TunableStateValueReference())), 'loot_list': TunableList(description="""
            A list of loot operations to apply when a state change is triggered.
            Note:   Loot will only be applied IF
            there are any tuned states_to_trigger OR 
            at least one entry in random_states_to_trigger passes its tests
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'trigger_tests': TunableTuple(description="""
            After this trigger is activated, these tests will run before any loot or state transitions
            are processed.  Failing these tests will either skip to the next tuned trigger or cause
            the current trigger to be rescheduled if tuned to do so.
            """, tests=TunableTestSet(), reschedule_on_failure=Tunable(description="""
                If tuned to true, this trigger will reschedule on test failure instead of skipping
                to the next trigger.
                """, tunable_type=bool, default=False))}

class _StateTriggerLootActions(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, lock_door=LockDoor.TunableFactory(lock_data_options={'requires_sim_subject': False}, locked_args={'advertise': False, 'chance': SuccessChance.ONE, 'subject': ParticipantType.Object, 'subject_filter_tests': None}), unlock_door=UnlockDoor.TunableFactory(locked_args={'advertise': False, 'chance': SuccessChance.ONE, 'subject': ParticipantType.Object, 'subject_filter_tests': None}), **kwargs)

class StateTrigger(HasTunableSingletonFactory, AutoFactoryInit):

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value):
        if value.set_random_state is None and value.set_states is None and not (not value.statistic_operations and not (value.set_on_children is None and not value.loot_actions)):
            logger.error('Object {} has trigger state values at states {} that does nothing.', instance_class, value.at_states, owner='trevor')
        if any(state_value.state.linked_stat in value.statistic_operations for state_value in value.at_states if state_value is not None):
            logger.error('Statistic Operation linked to state this trigger is listening for. This could cause circular triggers.')

    FACTORY_TUNABLES = {'set_states': OptionalTunable(description="""
            If enabled it will trigger the states tuned on the list.
            Either this list or set random state needs to be tuned on a state
            trigger.
            """, tunable=TunableList(description="""
                List of states to be applied.
                """, tunable=TunableStateValueReference(pack_safe=True), minlength=1), enabled_name='Set_state_list', disabled_name='No_state_list'), 'at_states': TunableList(TunablePackSafeStateValueReference(), allow_none=True), 'set_random_state': OptionalTunable(description="""
            If enabled it will trigger a random state value out of the possible
            weighted list.
            This can be combined with set_state so either or both of them 
            can apply on a state triggered. 
            If a chance of nothing happening is desired you can tune an empty 
            field on the trigger_random_state list. 
            """, tunable=TunableList(description="""
                List of weighted states to be triggered.
                """, tunable=TunableTuple(description="""
                    Pairs of states and weights to be randomly selected.
                    """, weight=Tunable(description="""
                        """, tunable_type=int, default=1), tests=TunableStateTriggerTestSet(), state_value=TunableStateValueReference())), disabled_name='No_random_states', enabled_name='Trigger_random_state'), 'prohibited_states': TunableList(description="""
            List of prohibited states. If the object has one of this state,
            it will not trigger the target state.
            """, tunable=TunableStateValueReference(description="""
                Prohibited state.
                """, pack_safe=True)), 'loot_actions': TunableList(description="""
            A list of Loot Actions to apply to the object on this State Trigger.
            If you need a new loot added to this list, consult your GPE partner.
            """, tunable=_StateTriggerLootActions()), 'statistic_operations': TunableList(description="""
            A list of statistic operations that will be applied when the
            trigger is thrown. 
            
            BEWARE: if a State being applied above is linked to a stat in this
            list, they may collide, and the statistic here will take precedent.
            Also, if a state this trigger is listening to is linked to a stat
            tuned here, then it's possible this will get in a circular loop
            forever. Please be smart about how you use this power.
            """, tunable=TunableStatisticChange(description="""
                A statistic change operation.
                """, locked_args={'advertise': False, 'chance': SuccessChance.ONE, 'tests': None, 'subject': ParticipantType.Object}, statistic_override=StatisticOperation.get_statistic_override(pack_safe=True), include_relationship_ops=False)), 'set_on_children': OptionalTunable(description="""
            If enabled, will apply states and/or stats to children of this
            object.
            """, tunable=TunableTuple(description="""
                Lists of states and stats to apply to children.
                """, set_states=TunableSet(description="""
                    List of States to set on children.
                    """, tunable=TunableStateValueReference(pack_safe=True)), statistic_ops=TunableList(description="""
                    List of statistic ops to apply to children.
                    """, tunable=TunableStatisticChange(description="""
                        A statistic change operation to apply to all chilren of
                        this object.
                        """, locked_args={'advertise': False, 'chance': SuccessChance.ONE, 'tests': None, 'subject': ParticipantType.Object}, include_relationship_ops=False))), enabled_name='set_on_children', disabled_name='leave_children_alone'), 'trigger_operation': TunableEnumEntry(description="""
            The operation to apply on the at_states to decide if we can trigger
            the at_state. 
            AND:  trigger the new state only if the object is in all the listed 
                  states at the same time. 
            OR:   trigger the new state if the object is in any of the listed 
                  states. 
            NONE: trigger the new state only if the object is in none of the 
                  listed states.
            """, tunable_type=StateTriggerOperation, default=StateTriggerOperation.AND), 'trigger_chance': OptionalTunable(TunableRange(description="""
                The chance to trigger the target state when we reach the at_state.""", tunable_type=float, default=100, minimum=0, maximum=100)), 'verify_tunable_callback': _verify_tunable_callback}

    def is_trigger_state_valid(self, owner, at_state, state_to_trigger):
        if at_state is state_to_trigger:
            return False
        if owner.state_component is None:
            logger.exception('{} does not have a state component but we are testing a state trigger value at_state={}, state_to_trigger={}', owner, at_state, state_to_trigger)
            return False
        elif owner.state_component.state_value_active(state_to_trigger):
            return False
        return True

    def trigger_state(self, owner, old_value, at_state, immediate=False):
        if self._check_triggerable(owner, at_state):
            try:
                trigger_states = []
                if self.set_states is not None:
                    for state_to_trigger in self.set_states:
                        if self.is_trigger_state_valid(owner, at_state, state_to_trigger):
                            trigger_states.append(state_to_trigger)
                for state in trigger_states:
                    logger.debug('TriggerState: {}, from {}', state, at_state)
                    owner.set_state(state.state, state, immediate=immediate)
                resolver = SingleObjectResolver(owner)
                if self.set_random_state and old_value is not at_state:
                    weight_pairs = [(data.weight, data.state_value) for data in self.set_random_state if data.tests.run_tests(resolver)]
                    random_state_value = weighted_random_item(weight_pairs)
                    if random_state_value:
                        owner.set_state(random_state_value.state, random_state_value, immediate=immediate)
                for stat_op in self.statistic_operations:
                    stat_op.apply_to_resolver(resolver)
                for loot_action in self.loot_actions:
                    loot_action.apply_to_resolver(resolver)
                if self.set_on_children is not None and owner.children:
                    for child in owner.children:
                        for state in self.set_on_children.set_states:
                            child.set_state(state.state, state, immediate=immediate)
                        child_resolver = SingleObjectResolver(child)
                        for stat_op in self.set_on_children.statistic_ops:
                            stat_op.apply_to_resolver(child_resolver)
            except Exception as e:
                logger.exception('Failed to trigger state. Object: {}, State: {}, Exception: {}', owner, at_state, e)
            except:
                logger.exception('Failed to trigger state. Object: {}, State: {}', owner, at_state)

    def _archive_state_trigger(self, obj, state_value, at_state, source=''):
        if gsi_handlers.state_handlers.state_trigger_archiver.enabled:
            gsi_handlers.state_handlers.archive_state_trigger(obj, state_value, at_state, self.at_states, source=source)

    def _check_triggerable(self, owner, at_state):
        if not self._check_chance():
            return False
        if not self._check_prohibited_states(owner):
            return False
        if self.trigger_operation == StateTriggerOperation.AND:
            return self._check_and(owner, at_state)
        if self.trigger_operation == StateTriggerOperation.OR:
            return self._check_or(owner, at_state)
        elif self.trigger_operation == StateTriggerOperation.NONE:
            return self._check_none(owner, at_state)
        return False

    def _check_and(self, owner, at_state):
        if at_state not in self.at_states:
            return False
        for state_value in self.at_states:
            if state_value is None:
                return False
            if not owner.state_component.state_value_active(state_value):
                return False
        return True

    def _check_or(self, owner, at_state):
        return at_state in self.at_states

    def _check_none(self, owner, at_state):
        if at_state in self.at_states:
            return False
        for state_value in self.at_states:
            if state_value is None:
                continue
            if owner.state_component.state_value_active(state_value):
                return False
        return True

    def _check_chance(self):
        if self.trigger_chance is None:
            return True
        return random_chance(self.trigger_chance)

    def _check_prohibited_states(self, owner):
        return not any(owner.state_component.state_value_active(s) for s in self.prohibited_states)

class TunableStateComponent(TunableFactory):

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, states=None, timed_state_triggers=None, **kwargs):
        if timed_state_triggers is None:
            return

        def _verify_state_value(state_value):
            if state_value is not None:
                if state_value.state is None:
                    logger.error("State value '{}' triggered in the timed state triggers of Object {} has no tuned state.", state_value, instance_class, owner='shipark')
                if state_value.state not in [object_state.default_value.state for object_state in states]:
                    logger.error("Object {} triggers the state '{}' in its timed state triggers but isn't tuned in the states list of the state component.", instance_class, state_value.state, owner='shipark')

        for timed_trigger in timed_state_triggers.values():
            prev_trigger_time = -1
            prev_trigger_time_potential = -1
            for trigger_item in timed_trigger.ops:
                if trigger_item.states_to_trigger is not None:
                    for state_value in trigger_item.states_to_trigger:
                        _verify_state_value(state_value)
                if trigger_item.random_states_to_trigger is not None:
                    for entry in trigger_item.random_states_to_trigger:
                        _verify_state_value(entry.state_value)
                trigger_time = trigger_item.trigger_time
                if trigger_time <= prev_trigger_time:
                    logger.error("Object '{}' has a timed state trigger entry which is tuned to occur at time:({}) which is sooner or equal to the previous entry's time:({}).", instance_class, trigger_time, prev_trigger_time, owner='bnguyen')
                elif trigger_time <= prev_trigger_time_potential:
                    logger.error("Object '{}' has a timed state trigger entry which is tuned to occur at time:({}) which is sooner or equal to the previous entry's max potential time:({}) when accounting for its random time offset.", instance_class, trigger_time, prev_trigger_time_potential, owner='bnguyen')
                prev_trigger_time = trigger_time
                prev_trigger_time_potential = trigger_time + trigger_item.trigger_time_random_offset

    FACTORY_TYPE = StateComponent

    def __init__(self, description='Allow persistent state to be saved for this object.', **kwargs):
        super().__init__(states=TunableList(description="""
                Supported states for this object
                """, tunable=TunableTuple(description="""
                    A supported state for this object
                    """, default_value=TunableVariant(description="""
                        The default value for the state.
                        """, reference=TunableStateValueReference(pack_safe=True), random=TunableList(description="""
                            A weighted list of object states to randomly choose
                            between as the default for this state.
                            """, tunable=TunableTuple(state=TunableStateValueReference(pack_safe=True), weight=Tunable(tunable_type=float, default=1.0))), default='reference'), client_states=TunableMapping(description="""
                        A list of client states. Although ObjectStateValues
                        have their own State Change Operations (Audio effect
                        state, Broadcaster, etc), those operations will be
                        overriden by operations specified here.
                        """, key_type=TunableStateValueReference(description="""
                            A state value
                            """, pack_safe=True), value_type=StateChangeOperation.TunableFactory()), client_states_overrides=TunableMapping(description="""
                        A list of slot-based overrides for client states. 
                        """, key_type=TunableStateValueReference(description="""
                            A state value
                            """, pack_safe=True), value_type=TunableList(description="""
                            A list of possible override conditions for this state.
                            """, tunable=TunableClientStateTestedOverrides.TunableFactory())), reset_to_default=Tunable(description="""
                        If checked, when the object is reset, the state will be
                        reset to the default value. Otherwise, it will keep the
                        current value. This can be overridden by states tuned
                        in tested_states_on_reset.
                        """, tunable_type=bool, default=False), reset_on_load_if_time_passes=Tunable(description="""
                        If checked then the object is saved with the default
                        state rather than the current state.  If we want it
                        to return to this state we need an interaction that
                        is saved to put it back into it.
                        """, tunable_type=bool, default=False), tested_states_on_add=OptionalTunable(description="""
                        The first test that passes will have its state applied.
                        If no tests pass, the fallback state will be applied.
                        This can be used to conditionally apply a state to an
                        object.  For example, the Tree Rabbit Hale needs to 
                        default to the open state when it's on the Slyvan Glade
                        venue.
                        This runs when the object is added to the world.
                        """, tunable=TestedStateValueReference.TunableFactory()), tested_states_post_load=OptionalTunable(description="""
                        The first test that passes will have its state applied.
                        If no tests pass, the fallback state will be applied.
                        This can be used to conditionally apply a state to an
                        object.
                        This will run after the zone is fully loaded. 
                        This test is mostly used for conditionally applying
                        a state after loading in, or when taking the object
                        out of inventory. (The object has to be previously existing,
                        it will not work for newly created objects.)
                        For example, the previously active gnomes in our HH inventory 
                        needs to be reset to the inactive state if we place 
                        them after Harvest Fest ends.
                        """, tunable=TestedStateValueReference.TunableFactory()), tested_states_on_location_changed=OptionalTunable(description="""
                        The first test that passes will have its state applied.
                        If no tests pass, the fallback state will be applied.
                        This can be used to conditionally apply a state to an
                        object.  For example, the boat needs to be set to it's
                        on water state if it is placed on water.
                        This runs when the location of the object changes as
                        long as the object isn't currently routing.
                        """, tunable=TestedStateValueReference.TunableFactory()), tested_states_on_reset=OptionalTunable(description="""
                        This is a set of override states for reset_to_default,
                        run when the owner is reset.
                        
                        The first test that passes will have its state applied.
                        If no tests pass, the fallback state will be applied.
                        This can be used to conditionally apply a state to an
                        object.  For example, if a chicken parented to the coop
                        is moved in B/B, it should be reset to an InCoop state.
                        """, tunable=TestedStateValueReference.TunableFactory(locked_args={'fallback_state': None})), tested_states_on_save=OptionalTunable(description="""
                        This is a set of override states for 
                        reset_on_load_if_time_passes, run when the owner is 
                        saved.
                        
                        The first test that passes will have its state applied.
                        If no tests pass, behavior falls back to the condition
                        in reset_on_load_if_time_passes.
                        This can be used to conditionally apply a state to an
                        object.  For example, if a chicken is in the coop on
                        save, it should be reset to an InCoop state.
                        """, tunable=TestedStateValueReference.TunableFactory(locked_args={'fallback_state': None})), apply_tested_states_on_bb_save=Tunable(description="""
                        If enabled, we will apply results of Tested States On Save
                        and run triggers, client state changes, etc when this state
                        is changed on Build Buy save.
                        Otherwise, we will only distribute the new state.
                        """, tunable_type=bool, default=False))), state_triggers=TunableList(StateTrigger.TunableFactory()), unique_state_changes=OptionalTunable(description="""
                Special cases that will cause state changes to occur.
                """, tunable=TunableTuple(enter_carry_state=TunableStateValueReference(description="""
                        If specified, the object will enter this state when
                        entering carry.
                        """, allow_none=True), exit_carry_state=TunableStateValueReference(description="""
                        If specified, the object will enter this state when
                        exiting carry.
                        """, allow_none=True), outside_placement_state=TunableStateValueReference(description="""
                        If specified, the object will enter this state when
                        being placed outside.
                        """, allow_none=True), inside_placement_state=TunableStateValueReference(description="""
                        If specified, the object will enter this state when
                        being placed inside.
                        """, allow_none=True), on_natural_ground_placement_state=TunableStateValueReference(description="""
                        If specified, the object will enter this state when
                        being placed on natural ground.
                        """, allow_none=True), off_natural_ground_placement_state=TunableStateValueReference(description="""
                        If specified, the object will enter this state when
                        being placed off of natural ground.
                        """, allow_none=True), natural_ground_placement_lock=TunableStateValueReference(description="""
                        If specified, prevent any natural ground placement state change while
                        the object is in the specified state.
                        """, allow_none=True), slot_placement=TunableList(description="""
                        A list of state changes which will be applied, if their
                        tests pass, when this object is slotted to another
                        object. In these tests, Actor is this object and
                        Target/Object is the parent object.
                        """, tunable=TunableTuple(tests=TunableTestSet(), state=TunableStateValueReference())), slot_removal=TunableList(description="""
                        A list of state changes which will be applied, if their
                        tests pass, when this object is removed from a slot on
                        another object. In these tests, Actor is this object and
                        Target/Object is the parent object.
                        """, tunable=TunableTuple(tests=TunableTestSet(), state=TunableStateValueReference())), surface_type_placement_states=TunableMapping(description="""
                        Mapping of surface type to the state that should be
                        enabled when an object is placed on that type of
                        surface.
                        State will not be removed if object is off that
                        surface, to do this the other options on the surface
                        types should be tuned.
                        i.e. Pet Ball should IDLE when placed on POOL routing
                        surface, but should be on state OFF when placed on
                        WORLD or OBJECT surfaces.
                        """, key_type=TunableEnumEntry(SurfaceType, description="""
                            The surface type that will trigger the state 
                            change.
                            """, default=SurfaceType.SURFACETYPE_WORLD), value_type=TunableStateValueReference(description="""
                            State to trigger when the object is placed on the 
                            specified surface type.
                            """)))), delinquency_state_changes=OptionalTunable(TunableMapping(description="""
                A tunable mapping linking a utility to a list of state changes
                to apply to the owning object of this component when that
                utility goes delinquent and is shut off.
                """, key_type=TunableEnumEntry(description="""
                    A utility that will force state changes when it is shut
                    off.
                    """, tunable_type=household_utilities.utility_types.Utilities, default=None), value_type=TunableList(description="""
                    A tunable list of states to apply to the owning object of
                    this component when the mapped utility is shut off.
                    """, tunable=TunableStateValueReference()))), timed_state_triggers=OptionalTunable(description="""
                If enabled, when states in this key mapping get triggered, it
                will trigger states changes at each of the tuned intervals.
                """, tunable=TunableMapping(description="""
                    Map of state when the timed state triggers will be active
                    and the states to trigger, specific trigger times, and
                    the options of whether to trigger on load.
                    """, key_type=TunableStateValueReference(pack_safe=True), value_type=TunableTuple(trigger_on_load=Tunable(description="""
                            If set to True, when the state in the key mapping
                            is set on an object on load the changes are triggered.
                            """, tunable_type=bool, default=False), ops=TunableList(description="""
                            List of multiple states and times when they can be 
                            triggered.
                            """, tunable=TunableTuple(description="""
                                Pair of trigger time and states to trigger when 
                                the time has passed.
                                """, trigger_time=TunableSimMinute(description="""
                                    How many sim minutes past entering the trigger state that this trigger will be
                                    enabled.  Each entry must occur at a later time than the previous, including the 
                                    maximum potential of the random offset time. 
                                    Ex: Entry 1 has a trigger time of 10 and a random offset of 5.  Entry 2 must have a
                                    trigger time of at least 16.
                                    """, default=10, minimum=0), trigger_time_random_offset=TunableSimMinute(description="""
                                    A random time offset to be applied to the trigger time.
                                    Ex: Trigger Time is 5 and the random offset is 3, the trigger would occur in 5-8 sim minutes.
                                    """, default=0, minimum=0), states_to_trigger=TunableList(description="""
                                    List of states to trigger.
                                    """, tunable=TunableStateValueReference(pack_safe=True)), random_states_to_trigger=TunableList(description="""
                                    List of randomly weighted states to trigger.  Only one will be selected and entries
                                    that fail their tests will not be eligible for selection.
                                    """, tunable=TunableTuple(weight=Tunable(tunable_type=int, default=1), tests=TunableTestSet(), state_value=TunableStateValueReference())), loot_list=TunableList(description="""
                                    A list of loot operations to apply when a state change is triggered.
                                    Note:   Loot will only be applied IF
                                            there are any tuned states_to_trigger OR 
                                            at least one entry in random_states_to_trigger passes its tests
                                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), trigger_tests=TunableTuple(description="""
                                    After this trigger is activated, these tests will run before any loot or state transitions
                                    are processed.  Failing these tests will either skip to the next tuned trigger or cause
                                    the current trigger to be rescheduled if tuned to do so.
                                    """, tests=TunableTestSet(), reschedule_on_failure=Tunable(description="""
                                        If tuned to true, this trigger will reschedule on test failure instead of skipping
                                        to the next trigger.
                                        """, tunable_type=bool, default=False))))))), overlapping_slot_states=OptionalTunable(description="""
            A mapping of slots that this object can overlap with when parented to
            an object to the states that need to be applied when another object
            is in one of those slots. When another object is parented to one of 
            the selected slots then this object will apply specific states. When
            an object is removed from an overlapping slot then this object will 
            apply a different set of states.
            """, tunable=TunableMapping(description="""
                A set of slots mapped to a set of states for when an object is
                parented to an overlapping slot and what states to apply when 
                there is or isn't an object in that slot.
                """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE), class_restrictions=('SlotType',)), key_name='slot_type', value_type=TunableTuple(description="""
                    The state value to apply when another object is parented
                    or removed from the parent object in the corresponding
                    slot type.
                    """, state_to_apply_on_parent=TunableStateValueReference(description="""
                        If an object is parented to a slot that overlaps with this
                        object when it is parented to an object, then this is a
                        reference to the states to apply to this object.
                        """), state_to_apply_on_unparent=TunableStateValueReference(description="""
                        If no object is parented to a slot that overlaps with 
                        this object when it is parented to an object, then this is
                        a reference to the states to apply to this object.
                        """), state_to_apply_on_unparent_by_sim=TunableStateValueReference(description="""
                        If an object was parented to an overlapping slot and 
                        that child is unparented and the new parent is a sim
                        then this is that state to apply.
                        """), state_to_apply_on_deletion=TunableStateValueReference(description="""
                        If an object was parented to an overlapping slot and 
                        that child is being deleted.
                        """), state_value_reference=TunableStateTypeReference(description="""
                        This is the state value that we will set to the states 
                        setup for when object are parented to overlapping slots.
                        """)), value_name='overlap data')), description=description, verify_tunable_callback=self._verify_tunable_callback, **kwargs)

def state_change(targets, new_value_beginning=None, new_value_ending=None, xevt_id=None, animation_context=None, criticality=CleanupType.OnCancel, sequence=(), force_update=False, set_at_end_if_no_xevt=True):
    queue = []
    if not targets:
        return sequence
    set_at_beginning = new_value_beginning is not None and new_value_beginning.state is not None
    set_at_ending_or_xevt = new_value_ending is not None and new_value_ending.state is not None
    set_at_ending = set_at_ending_or_xevt and set_at_end_if_no_xevt
    if set_at_beginning:

        def set_beginning_target_refs_states(*_, **__):
            for resolved_target in target_refs:
                resolved_target.set_state(new_value_beginning.state, new_value_beginning, force_update=force_update)

        queue.append(set_beginning_target_refs_states)
    did_set = False
    target_refs = weakref.WeakSet(targets)
    if set_at_ending_or_xevt:

        def set_ending_or_on_xevt_target_refs_states(*_, **__):
            nonlocal did_set
            if not did_set:
                for resolved_target in target_refs:
                    resolved_target.set_state(new_value_ending.state, new_value_ending, force_update=force_update)
                did_set = True

    if set_at_ending_or_xevt and xevt_id is not None:
        queue.append(lambda _: animation_context.register_event_handler(set_ending_or_on_xevt_target_refs_states, handler_id=xevt_id))
    queue.append(sequence)
    if set_at_ending:
        queue.append(set_ending_or_on_xevt_target_refs_states)
    else:
        criticality = CleanupType.NotCritical
    queue = build_element(queue, critical=criticality)
    return queue

class TunableStateChange(TunableFactory):

    @staticmethod
    def _state_change_at_beginning(new_value, **kwargs):
        return state_change(new_value_beginning=new_value, **kwargs)

    TunableAtBeginning = TunableFactory.create_auto_factory(_state_change_at_beginning, 'TunableAtBeginning', description='Change the state value at the beginning of the sequence.')

    @staticmethod
    def _state_change_at_end(new_value, **kwargs):
        return state_change(new_value_ending=new_value, **kwargs)

    TunableAtEnd = TunableFactory.create_auto_factory(_state_change_at_end, 'TunableAtEnd', description='Change the state value at the end of the sequence.', criticality=TunableEnumEntry(CleanupType, CleanupType.OnCancel, description='The criticality of making the state change.'))
    TunableOnXevt = TunableFactory.create_auto_factory(_state_change_at_end, 'TunableOnXevt', description="""
        Set the new state value in sync with an animation event with a
        particular id.
        """, criticality=TunableEnumEntry(CleanupType, CleanupType.OnCancel, description='The criticality of making the state change.'), xevt_id=Tunable(int, 100, description="An xevt on which to change the state's value."), set_at_end_if_no_xevt=Tunable(description="""
            If True, in the case no matching event occurs in the animation,
            the value will not be set at the end of the sequence.
            """, tunable_type=bool, default=True))

    @staticmethod
    def _single_value(interaction, new_value):
        return new_value

    TunableSingleValue = TunableFactory.create_auto_factory(_single_value, 'TunableSingleValue', new_value=TunableStateValueReference())

    class ValueFromTestList(HasTunableSingletonFactory):

        @classproperty
        def FACTORY_TUNABLES(cls):
            from event_testing.tests import TunableTestVariant
            return {'new_values': TunableList(TunableTuple(test=TunableTestVariant(test_locked_args={'tooltip': None}), value=TunableStateValueReference())), 'fallback_value': OptionalTunable(TunableStateValueReference())}

        def __init__(self, new_values, fallback_value):
            self.new_values = new_values
            self.fallback_value = fallback_value

        def __call__(self, interaction):
            resolver = interaction.get_resolver()
            for new_value in self.new_values:
                if resolver(new_value.test):
                    return new_value.value
            return self.fallback_value

    class ValueFromTestSetList(ValueFromTestList):

        @classproperty
        def FACTORY_TUNABLES(cls):
            from event_testing.tests import TunableTestSet
            return {'new_values': TunableList(TunableTuple(tests=TunableTestSet(), value=TunableStateValueReference()))}

        def __call__(self, interaction):
            resolver = interaction.get_resolver()
            for new_value in self.new_values:
                if new_value.tests.run_tests(resolver):
                    return new_value.value
            return self.fallback_value

    @staticmethod
    def _factory(interaction, state_change_target, timing, new_value, force_update, **kwargs):
        actual_state_change_targets = interaction.get_participants(state_change_target)
        actual_new_value = new_value(interaction)
        return timing(new_value=actual_new_value, targets=actual_state_change_targets, animation_context=interaction.animation_context, force_update=force_update, **kwargs)

    FACTORY_TYPE = _factory

    def __init__(self, description='Change the value of a state on a participant of an interaction.', **kwargs):
        super().__init__(state_change_target=TunableEnumEntry(ParticipantType, ParticipantType.Object, description='Who or what to change the state on.'), timing=TunableVariant(description="When to change the state's value.", immediately=TunableStateChange.TunableAtBeginning(), at_end=TunableStateChange.TunableAtEnd(), on_xevt=TunableStateChange.TunableOnXevt(), default='at_end'), new_value=TunableVariant(description='A new value to set.', single_value=TunableStateChange.TunableSingleValue(), value_from_test_list=TunableStateChange.ValueFromTestList.TunableFactory(), value_from_test_set_list=TunableStateChange.ValueFromTestSetList.TunableFactory(), default='single_value'), force_update=Tunable(description="If checked, force update the state's value.", tunable_type=bool, default=False), description=description, **kwargs)

def transience_change(target, new_value_beginning=None, new_value_ending=None, xevt_id=None, animation_context=None, interaction=None, criticality=CleanupType.OnCancel, sequence=()):
    queue = []
    set_at_beginning = new_value_beginning is not None
    set_at_ending = new_value_ending is not None
    if set_at_ending:
        did_set = False
        target_ref = target.ref()

        def set_ending(*_, **__):
            nonlocal did_set
            if not did_set:
                resolved_target = target_ref()
                if resolved_target is not None:
                    resolved_target.transient = new_value_ending
                did_set = True

        if xevt_id is not None:
            queue.append(lambda _: animation_context.register_event_handler(set_ending, handler_id=xevt_id))

    def set_transience(target, value):
        if target is None:
            logger.error('Trying to set None target as transient in interaction. {}', interaction)
            return
        target.transient = value

    if set_at_beginning:
        queue.append(lambda _: set_transience(target, new_value_beginning))
    queue.append(sequence)
    if set_at_ending:
        queue.append(set_ending)
    else:
        criticality = CleanupType.NotCritical
    queue = build_element(queue, critical=criticality)
    return queue

class TunableTransienceChange(TunableFactory):

    @staticmethod
    def _factory(interaction, who, **kwargs):
        target = interaction.get_participant(who)
        if target is None:
            logger.warn('Trying to change the transience of a non existent object, is this expected?')
            return
        return transience_change(target=target, animation_context=interaction.animation_context, interaction=interaction, **kwargs)

    FACTORY_TYPE = _factory

    def __init__(self, description="Change the transience on the interaction's target.", **kwargs):
        super().__init__(who=TunableEnumEntry(ParticipantType, ParticipantType.Object, description='Who or what to apply this test to'), new_value_beginning=TunableVariant(locked_args={'no_change': None, 'make_transient': True, 'make_permanent': False}, default='no_change', description='A value to set transience to at the beginning (may be None)'), new_value_ending=TunableVariant(locked_args={'no_change': None, 'make_transient': True, 'make_permanent': False}, default='no_change', description='A value to set transience to at the beginning (may be None)'), xevt_id=OptionalTunable(Tunable(int, 100, description="An xevt on which to change the state's value to new_value_ending")), criticality=TunableEnumEntry(CleanupType, CleanupType.NotCritical, description='The criticality of making these state changes.'), description=description, **kwargs)

def filter_on_state_changed_callback(callback, filter_state):

    def callback_filter(target, state, old_value, new_value):
        if state != filter_state:
            return
        return callback(target, state, old_value, new_value)

    return callback_filter

def with_on_state_changed(target, filter_state, callback, *sequence):
    if filter_state is not None:
        callback = filter_on_state_changed_callback(callback, filter_state)

    def add_fn(_):
        target.add_state_changed_callback(callback)

    def remove_fn(_):
        target.remove_state_changed_callback(callback)

    return build_critical_section_with_finally(add_fn, sequence, remove_fn)

class TimedStateChange:

    def __init__(self, state, owner, active_state, timed_triggers, trigger_time_override=None):
        self._state = state
        self._owner = owner
        self._active_state = active_state
        self._timed_triggers = timed_triggers
        self._trigger_index = -1
        self._final_trigger_time_archive = {}
        self._trigger_time_override = trigger_time_override
        self._try_schedule_next_trigger_alarm()

    def __repr__(self):
        return 'TimedStateChange for statevalue {} on {}'.format(self._active_state, self._owner)

    def _archive_timed_state_trigger(self, obj, state_value, at_state, status_type=None, rescheduled=None):
        if gsi_handlers.state_handlers.timed_state_trigger_archiver.enabled:
            trigger_time = 0
            if 0 <= self._trigger_index < len(self._final_trigger_time_archive):
                trigger_time = self._final_trigger_time_archive[self._trigger_index]
            gsi_handlers.state_handlers.archive_timed_state_trigger(obj, state_value, at_state, trigger_time, status_type, rescheduled)

    def _timed_trigger_callback(self, _):
        trigger = self._timed_triggers[self._trigger_index]
        resolver = SingleObjectResolver(self._owner)
        if not trigger.trigger_tests.tests.run_tests(resolver):
            reschedule_current_trigger = trigger.trigger_tests.reschedule_on_failure
            self._try_schedule_next_trigger_alarm(reschedule_current_trigger)
            return
        apply_loot = False
        states_to_trigger = trigger.states_to_trigger
        if states_to_trigger:
            apply_loot = True
            for state_value in states_to_trigger:
                self._set_state_value(state_value)
        random_states_to_trigger = trigger.random_states_to_trigger
        if random_states_to_trigger:
            weight_pairs = [(entry.weight, entry.state_value) for entry in random_states_to_trigger if entry.tests.run_tests(resolver)]
            if weight_pairs:
                apply_loot = True
                state_value = weighted_random_item(weight_pairs)
                self._set_state_value(state_value)
        if apply_loot:
            for loot_action in trigger.loot_list:
                if self._owner.state_component is None:
                    break
                loot_action.apply_to_resolver(resolver)
        if self._state.is_state_timed_trigger_active(self._active_state, self):
            self._try_schedule_next_trigger_alarm()

    def _set_state_value(self, state_value):
        if state_value is None:
            return
        self._state.set_state(state_value.state, state_value)

    def _try_schedule_next_trigger_alarm(self, reschedule_current_trigger=False):
        if not reschedule_current_trigger:
            self._trigger_index += 1
        if self._trigger_index >= len(self._timed_triggers):
            self._state.disable_timed_state_trigger(self._active_state, self)
        else:
            self._schedule_trigger_alarm()

    def _schedule_trigger_alarm(self):
        trigger = self._timed_triggers[self._trigger_index]
        trigger_time = trigger.trigger_time
        if self._trigger_time_override is not None:
            trigger_time = self._trigger_time_override
        final_trigger_time = trigger_time + random.uniform(0, trigger.trigger_time_random_offset)
        self._final_trigger_time_archive[self._trigger_index] = final_trigger_time
        if self._trigger_index > 0:
            final_trigger_time -= self._final_trigger_time_archive[self._trigger_index - 1]
        interval = clock.interval_in_real_seconds(final_trigger_time)
        self._active_alarm_handle = alarms.add_alarm(self, interval, self._timed_trigger_callback)

    def stop_active_alarm(self):
        self._active_alarm_handle.cancel()

class TunableStateValueVariant(TunableVariant):

    def __init__(self, **kwargs):
        super().__init__(single_value=TunableStateChange.TunableSingleValue(), value_from_test_list=TunableStateChange.ValueFromTestList.TunableFactory(), value_from_test_set_list=TunableStateChange.ValueFromTestSetList.TunableFactory(), default='single_value', **kwargs)

class SetStaggeredStateElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The participant we apply the state change on.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'op': TimedStateChangeOp.TunableFactory(description="""
            State change to run after the staggered delay.
            Please note that this timed state trigger does not persist through save/load.
            """, locked_args={'trigger_time': 0, 'trigger_time_random_offset': 0}), 'delay': TunableSimMinute(description="""
            The amount of time between triggering the tuned state on each subsequent participant. 
            """, default=0, minimum=0)}

    def _do_behavior(self, *args, **kwargs):
        subjects = self.interaction.get_participants(self.subject)
        if subjects is None:
            return
        delay_total = 0
        for subject in subjects:
            if not subject.has_component(STATE_COMPONENT):
                logger.error('Attempting to set state on subject {} without a state component.', subject, owner='amwu')
            else:
                subject.set_dynamic_timed_state(self.op, delay_total)
                delay_total += self.delay

