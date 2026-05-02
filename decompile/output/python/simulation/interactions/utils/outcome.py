# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from interactions.base.interaction import Interaction
    from scheduling import ElementHandle, Timeline
import random
import telemetry_helper
from animation.animation_constants import InteractionAsmType
from animation.animation_utils import flush_all_animations
from animation.locked_params import LockedParamCategory, LockedParamsContext, can_log_asm_parameters
from carry.carry_utils import set_carry_track_param_if_needed
from element_utils import CleanupType
from element_utils import build_element, must_run
from event_testing.test_events import TestEvent
from interactions import ParticipantType, ParticipantTypeResponse, ParticipantTypeResponsePaired, ParticipantTypeSim
from interactions.context import InteractionBucketType, InteractionSource
from interactions.interaction_finisher import FinishingType
from interactions.utils import LootType
from interactions.utils.animation_reference import TunableAnimationReference
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.loot import LootActions, LootOperationList
from interactions.utils.outcome_enums import OutcomeResult
from interactions.utils.success_chance import SuccessChance
from interactions.utils.tunable import TunableContinuation
from interactions.utils.user_cancelable_chain_liability import UserCancelableChainLiability
from objects.components.autonomy import TunableParameterizedAutonomy
from objects.object_enums import PersistenceType
from objects.persistence_groups import PersistenceGroups
from relationships.global_relationship_tuning import RelationshipGlobalTuning
from routing.route_enums import RouteEventType
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory, LocalizationHelperTuning
from sims4.tuning.tunable import TunableFactory, TunableMapping, TunableEnumFlags, TunableList, TunableVariant, TunableTuple, Tunable, TunableSingletonFactory, OptionalTunable, TunableEnumEntry, TunableReference
from singletons import DEFAULT
from tunable_multiplier import TunableMultiplier
from ui.ui_dialog_notification import UiDialogNotification, TunableUiDialogNotificationSnippet
import animation.arb
import element_utils
import elements
import enum
import event_testing
import services
import sims.sim_log
import sims4.log
logger = sims4.log.Logger('Interactions')
TELEMETRY_GROUP_INTERACTION = 'INTR'
TELEMETRY_HOOK_INTERACTION_OUTCOME_RESULT = 'RSLT'
TELEMETRY_FIELD_INTERACTION = 'idix'
TELEMETRY_FIELD_INTERACTION_RESULT_INDEX = 'iidx'
TELEMETRY_FIELD_INTERACTION_SOURCE = 'srce'
TELEMETRY_FIELD_INTERACTION_TARGET = 'itid'
TELEMETRY_FIELD_TARGET_RESULT_INDEX = 'tidx'
TELEMETRY_FIELD_TARGET_NPC_ID = 'npcd'
TELEMETRY_FIELD_INTERACTION_FINISH = 'ifns'
TELEMETRY_FIELD_USER_DIRECTED = 'udir'
TELEMETRY_FIELD_DURATION = 'dura'
TELEMETRY_FIELD_OFF_LOT = 'offl'
TELEMETRY_FIELD_WORLD_ID = 'woid'
TELEMETRY_FIELD_LOT_ID = 'loid'
TELEMETRY_FIELD_KEY_TRAIT_IDS = 'ktrt'
outcome_telemetry_writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_INTERACTION)

class DebugOutcomeStyle(enum.Int, export=False):
    NONE = 0
    AUTO_SUCCEED = 1
    AUTO_FAIL = 2
    ROTATE = 3

with sims4.reload.protected(globals()):
    debug_outcome_style = DebugOutcomeStyle.NONE
    previous_debug_outcome = None
    debug_outcome_index_mapping = None

def update_debug_outcome_index_mapping(interaction, debug_outcome_index):
    global debug_outcome_index_mapping
    if debug_outcome_index_mapping is None:
        debug_outcome_index_mapping = {interaction: debug_outcome_index}
    else:
        debug_outcome_index_mapping[interaction] = debug_outcome_index

def _debug_outcome_result():
    global previous_debug_outcome
    if debug_outcome_style == DebugOutcomeStyle.AUTO_SUCCEED:
        previous_debug_outcome = OutcomeResult.SUCCESS
    elif debug_outcome_style == DebugOutcomeStyle.AUTO_FAIL:
        previous_debug_outcome = OutcomeResult.FAILURE
    elif debug_outcome_style == DebugOutcomeStyle.ROTATE:
        if previous_debug_outcome != OutcomeResult.SUCCESS:
            previous_debug_outcome = OutcomeResult.SUCCESS
        else:
            previous_debug_outcome = OutcomeResult.FAILURE
    return previous_debug_outcome

def _is_debug_outcome_index_cheat_active():
    if debug_outcome_index_mapping is not None:
        return True
    return False

def _is_debug_outcome_style_cheat_active():
    if debug_outcome_style != DebugOutcomeStyle.NONE and debug_outcome_style is not False:
        return True
    return False

def should_prevent_continuations(interaction):
    user_cancel_liability = interaction.get_liability(UserCancelableChainLiability.LIABILITY_TOKEN)
    return user_cancel_liability is not None and user_cancel_liability.was_user_cancel_requested

def build_outcome_actions(interaction, actions, setup_asm_override=DEFAULT):
    push_interaction = None
    if actions.continuation:

        def push_continuation(_):
            if should_prevent_continuations(interaction):
                return True
            return interaction.push_tunable_continuation(actions.continuation, override_interaction_source=actions.override_interaction_source if hasattr(actions, 'override_interaction_source') else None)

        push_interaction = push_continuation
    parameterized_autonomy_gen = None
    if not interaction.user_canceled:

        def parameterized_autonomy_gen(timeline):
            if should_prevent_continuations(interaction):
                return True
                yield
            for (participant_type, request_data) in actions.parameterized_autonomy.items():
                yield from interaction.super_interaction._parameterized_autonomy_helper_gen(timeline, request_data.requests, InteractionBucketType.DEFAULT, participant_type=participant_type, fallback_notification=request_data.fallback_notification, push_on_success_or_fail=request_data.push_on_success_or_fail)

    loot = None
    if actions.loot_list is not None:
        loot_list = list(actions.loot_list)
    else:
        loot_list = []
    if actions.add_target_affordance_loot and interaction.target is not None:
        loot_list.extend(interaction.target.get_affordance_loot_list(interaction))
        if actions.consume_object:
            local_consumable_component = interaction.target.consumable_component
            if local_consumable_component is not None:
                loot_list.extend(local_consumable_component.loot_list)
    if loot_list is not None:
        loot = LootOperationList(interaction.get_resolver(), loot_list)
    has_loot_been_awarded = False

    def on_loot(_):
        nonlocal has_loot_been_awarded
        if not has_loot_been_awarded:
            has_loot_been_awarded = True
            if loot is not None:
                loot.apply_operations()

    def add_route_events(_):
        resolver = interaction.get_resolver()
        if actions.route_events is not None:
            for route_event_tuple in actions.route_events:
                participants = interaction.get_participants(route_event_tuple.participant)
                for participant in participants:
                    if participant is not None and route_event_tuple.route_event is not None and route_event_tuple.route_event.test(resolver):
                        participant.routing_component.route_event_context.add_route_event(RouteEventType.INTERACTION_POST, route_event_tuple.route_event(provider=interaction))

    end_animation = None
    if actions.response is not None:

        def setup_asm_end_animation(asm):
            if can_log_asm_parameters():
                param_context = LockedParamsContext(LockedParamCategory.INTERACTION, str(interaction), 'From interaction intensity parameter')
            else:
                param_context = None
            asm.set_logged_parameter('Intensity', interaction.intensity.name, context=param_context)
            return True

        end_animation = actions.response(interaction, setup_asm_override=setup_asm_override, setup_asm_additional=setup_asm_end_animation)
    if actions.xevt is not None:
        interaction.store_event_handler(on_loot, handler_id=actions.xevt)
    start_animation = None
    set_last_animation_element = None
    if actions.animation_ref is not None:
        start_animation = actions.animation_ref(interaction, setup_asm_override=setup_asm_override)

        def set_last_animation_factory(_):
            interaction.sim.last_animation_factory = actions.animation_ref.factory

        set_last_animation_element = set_last_animation_factory
    social_animation = None
    if actions.social_animation is not None:
        social_group = interaction.social_group or interaction.last_social_group
        if social_group is not None:
            social_animation = social_group.get_social_animation_element(actions.social_animation(interaction, setup_asm_override=setup_asm_override))

    def send_events(_):
        for event_type in actions.events_to_send:
            services.get_event_manager().process_event(event_type, sim_info=interaction.sim.sim_info, interaction=interaction)

    cancel_si_element = None
    if actions.cancel_si:

        def perform_cancel_si(_):
            interaction.cancel_parent_si_for_participant(actions.cancel_si, FinishingType.NATURAL, cancel_reason_msg='Canceled by cancel_si tuning in a child mixer interaction.')

        cancel_si_element = perform_cancel_si

    def allow_outcome():
        if actions.force_outcome_on_exit:
            return True
        elif interaction.allow_outcomes:
            return True
        return False

    sequence = build_element((start_animation, set_last_animation_element, social_animation, end_animation, flush_all_animations, on_loot, add_route_events, push_interaction, send_events, cancel_si_element, parameterized_autonomy_gen), CleanupType.RunAll)
    sequence = build_basic_extra_outcomes(interaction, actions.basic_extras, sequence)
    if actions.animation_ref is not None:
        listeners = list(interaction.get_participants(ParticipantType.Listeners, listener_filtering_enabled=True))
        sequence = interaction.with_listeners(listeners, sequence)
    return elements.ConditionalElement(allow_outcome, sequence, build_element(flush_all_animations))

def build_basic_extra_outcomes(interaction, basic_extras, sequence=()):
    for factory in reversed(basic_extras):
        sequence = factory(interaction, sequence=sequence)
    return build_element(sequence)

class InteractionOutcome:

    @staticmethod
    def tuning_loaded_callback(affordance, field_name, source, outcome):
        if hasattr(affordance, 'register_simoleon_delta_callback'):
            affordance.register_simoleon_delta_callback(outcome.get_simoleon_delta)

    def __init__(self):
        self.interaction_cls_name = None

    @property
    def consumes_object(self):
        return False

    def print_outcome_index(self):
        raise NotImplementedError

    def _telemetry_valid(self, interaction):
        if interaction.sim is None or interaction.provided_posture_type is not None:
            return False
        if not interaction.is_super and not interaction.is_social:
            return False
        if not hasattr(interaction, 'guid64'):
            return False
        return interaction.sim.is_selected

    def build_elements(self, interaction:'Interaction', update_global_outcome_result:'bool'=False, interaction_outcome:'Optional[InteractionOutcome]'=None, send_telemetry:'bool'=True) -> 'Tuple[Generator[ElementHandle]]':

        def _do(timeline:'Timeline') -> 'Generator[ElementHandle]':
            if interaction.global_outcome_result is None:
                self.decide(interaction, update_global_outcome_result=update_global_outcome_result)
            elif interaction.get_result_for_outcome(self) is None:
                self.decide(interaction)
            try:
                if send_telemetry and self._telemetry_valid(interaction):
                    lot_id = services.active_lot_id()
                    is_off_lot = not interaction.sim.intended_position_on_active_lot
                    if interaction_outcome is None:
                        interaction_outcome_index = self._get_outcome_index(interaction)
                        target_outcome_index = -1
                    else:
                        interaction_outcome_index = interaction_outcome._get_outcome_index(interaction)
                        target_outcome_index = self._get_outcome_index(interaction)
                    if interaction.target is not None and interaction.target._persistence == PersistenceType.FULL:
                        is_off_lot = 1 if interaction.target._persistence_group == PersistenceGroups.IN_OPEN_STREET else 0
                    if interaction_outcome_index is None:
                        interaction_outcome_index = -1
                    if target_outcome_index is None:
                        target_outcome_index = -1
                    target_sim_template_id = 0
                    if interaction.target is not None and interaction.target.is_sim:
                        target_sim_template_id = interaction.target.sim_info.sim_template_id
                    relevant_traits = set()
                    for trait_of_interest in RelationshipGlobalTuning.TRAITS_OF_INTEREST:
                        if interaction.sim.has_trait(trait_of_interest):
                            relevant_traits.add(trait_of_interest)
                        elif interaction.target is not None and interaction.target.is_sim and interaction.target.has_trait(trait_of_interest):
                            relevant_traits.add(trait_of_interest)
                    relevant_traits_str = '_'.join(str(relevant_trait.guid64) for relevant_trait in relevant_traits)
                    with telemetry_helper.begin_hook(outcome_telemetry_writer, TELEMETRY_HOOK_INTERACTION_OUTCOME_RESULT, sim=interaction.sim) as hook:
                        hook.write_guid(TELEMETRY_FIELD_INTERACTION, interaction.guid64)
                        hook.write_int(TELEMETRY_FIELD_INTERACTION_RESULT_INDEX, interaction_outcome_index)
                        hook.write_guid(TELEMETRY_FIELD_INTERACTION_TARGET, interaction.target.guid64 if interaction.target is not None else 0)
                        hook.write_int(TELEMETRY_FIELD_TARGET_RESULT_INDEX, target_outcome_index)
                        hook.write_int(TELEMETRY_FIELD_TARGET_NPC_ID, target_sim_template_id)
                        hook.write_enum(TELEMETRY_FIELD_INTERACTION_FINISH, interaction.telemetry_finishing_type)
                        hook.write_bool(TELEMETRY_FIELD_USER_DIRECTED, interaction.is_user_directed)
                        hook.write_float(TELEMETRY_FIELD_DURATION, abs(interaction.consecutive_running_time_span.in_minutes()))
                        hook.write_bool(TELEMETRY_FIELD_OFF_LOT, is_off_lot)
                        hook.write_int(TELEMETRY_FIELD_WORLD_ID, interaction.sim.world_id)
                        hook.write_int(TELEMETRY_FIELD_LOT_ID, lot_id)
                        hook.write_string(TELEMETRY_FIELD_KEY_TRAIT_IDS, relevant_traits_str)
                        hook.write_int(TELEMETRY_FIELD_INTERACTION_SOURCE, interaction.context.source)
            except:
                pass
            yield from element_utils.run_child(timeline, must_run(self._build_elements(interaction)))

        return (_do,)

    def _get_outcome_index(self, interaction):
        pass

    def _build_elements(self, interaction):
        return flush_all_animations

    def decide(self, interaction, update_global_outcome_result=False):
        interaction.store_result_for_outcome(self, OutcomeResult.NONE)
        if update_global_outcome_result:
            interaction.global_outcome_result = OutcomeResult.NONE
        if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
            sims.sim_log.log_interaction_outcome(interaction, self, 'Base Interaction Outcome')

    def _find_debug_outcome_index(self, interaction):
        if debug_outcome_index_mapping is None:
            return
        else:
            debug_outcome_index = debug_outcome_index_mapping.get(interaction.get_interaction_type())
            if debug_outcome_index is not None:
                return int(debug_outcome_index)

    def _get_loot_gen(self):
        while False:
            yield None

    def get_basic_extras_gen(self):
        while False:
            yield None

    def get_reactionlet(self, interaction, **kwargs):
        if interaction.get_result_for_outcome(self) is None:
            self.decide(interaction)
        trait_reactionlet = self._get_trait_reactionlet_override(interaction, kwargs.get('sim'))
        if trait_reactionlet is not None:
            trait_reactionlet = trait_reactionlet(interaction, use_asm_cache=False, enable_auto_exit=False, **kwargs)
            if trait_reactionlet is None:
                logger.error('Reactionlet in outcome {} has invalid selector', self)
            return trait_reactionlet
        else:
            reactionlet = self._get_reactionlet(interaction)
            if reactionlet is not None:
                reactionlet = reactionlet(interaction, use_asm_cache=False, enable_auto_exit=False, **kwargs)
                if reactionlet is None:
                    logger.error('Reactionlet in outcome {} has invalid selector', self)
                return reactionlet

    def _get_trait_reactionlet_override(self, interaction, sim):
        if interaction is None or sim is None:
            return
        for trait in sim.sim_info.get_traits():
            if trait.reactionlet_overrides is not None:
                for (affordance, override) in trait.reactionlet_overrides.override_map.items():
                    if affordance is interaction.affordance:
                        return override
                return trait.reactionlet_overrides.default_override

    def _get_reactionlet(self, interaction):
        pass

    def _get_response(self, interaction):
        pass

    @property
    def associated_skill(self):
        pass

    def _get_associated_skill(self, actions):
        for loot in self._get_loot_gen():
            if loot is None:
                logger.warn('[Tuning] {} has empty item in Outcome/Actions/Loot List', self.interaction_cls_name)
            else:
                for (loot_op, _) in loot.get_loot_ops_gen():
                    if loot_op is None:
                        logger.warn('[Tuning] {} has empty item in Outcome/Actions/Loot List/{}', self.interaction_cls_name, loot)
                    elif loot_op.loot_type == LootType.SKILL:
                        stat = loot_op.stat
                        if stat.is_skill:
                            return stat

    def get_simoleon_delta(self, interaction, target=DEFAULT, context=DEFAULT, **interaction_parameters):
        max_value = 0
        max_funds_category = None
        for loot_list in self._get_loot_gen():
            value = 0
            for actions in loot_list:
                if actions is not None:
                    (funds_delta, funds_category) = actions.get_simoleon_delta(interaction, target, context, **interaction_parameters)
                    if funds_category is not None:
                        max_funds_category = funds_category
                    value += funds_delta
            if abs(value) > abs(max_value):
                max_value = value
        return (max_value, max_funds_category)

    @property
    def has_content(self):
        return True

    def get_loot_list(self):
        loot_list = []
        for loot in self._get_loot_gen():
            loot_list.extend(loot)
        return loot_list

    def validate_basic_extra_tuning(self, interaction_name):
        pass

    def _process_actions_for_basic_extra_validation(self, actions, interaction_name):
        for basic_extra in actions.basic_extras:
            if hasattr(basic_extra.factory, 'ON_XEVT') and basic_extra._tuned_values.timing.timing == XevtTriggeredElement.ON_XEVT:
                basic_extra.factory.validate_tuning_outcome(actions, basic_extra, interaction_name)

class InteractionOutcomeNone(InteractionOutcome):

    @property
    def has_content(self):
        return False

    def validate_basic_extra_tuning(self, interaction_name):
        pass

    def print_outcome_index(self):
        return 'No Outcome.'

class TunableOutcomeNone(TunableSingletonFactory):
    FACTORY_TYPE = InteractionOutcomeNone

class InteractionOutcomeSingle(InteractionOutcome):

    def __init__(self, actions, **kwargs):
        super().__init__()
        self._actions = actions

    @property
    def consumes_object(self):
        return self._actions.consume_object

    def _get_outcome_index(self, interaction):
        return 1

    def _build_elements(self, interaction):
        return build_outcome_actions(interaction, self._actions)

    def decide(self, interaction, update_global_outcome_result=False):
        interaction.store_result_for_outcome(self, self._actions.outcome_result)
        if update_global_outcome_result:
            interaction.global_outcome_result = self._actions.outcome_result
            interaction.outcome_display_message = self._actions.display_message
        if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
            sims.sim_log.log_interaction_outcome(interaction, self, 'Single Outcome')

    def print_outcome_index(self):
        return 'Single Outcome, (1)'

    def _get_loot_gen(self):
        aggregate_loot_list = list(self._actions.loot_list)
        yield aggregate_loot_list

    def get_basic_extras_gen(self):
        yield from self._actions.basic_extras

    def _get_reactionlet(self, interaction):
        if self._actions.animation_ref is not None:
            return self._actions.animation_ref(interaction).reactionlet

    def _get_response(self, interaction):
        return self._actions.response

    def validate_basic_extra_tuning(self, interaction_name):
        self._process_actions_for_basic_extra_validation(self._actions, interaction_name)

    @property
    def associated_skill(self):
        return self._get_associated_skill(self._actions)

class TunableOutcomeSingle(TunableSingletonFactory):
    FACTORY_TYPE = InteractionOutcomeSingle

    def __init__(self, outcome_action_kwargs=None, **kwargs):
        if outcome_action_kwargs is None:
            outcome_action_kwargs = {}
        super().__init__(description='There is a single, guaranteed outcome for this interaction.', actions=TunableOutcomeActions(**outcome_action_kwargs), callback=InteractionOutcome.tuning_loaded_callback, **kwargs)

class InteractionOutcomeDual(InteractionOutcome):

    def __init__(self, success_chance, success_actions, failure_actions, **kwargs):
        super().__init__()
        self._success_chance = success_chance
        self._success_actions = success_actions
        self._failure_actions = failure_actions

    @property
    def consumes_object(self):
        return self._success_actions.consume_object or self._failure_actions.consume_object

    def print_outcome_index(self):
        return 'Dual Outcome (2). Failure Actions are indexed at 1, Success Actions are indexed at 2.'

    def _get_outcome_index(self, interaction):
        if interaction.get_result_for_outcome(self) == OutcomeResult.SUCCESS:
            return 2
        return 1

    def _build_elements(self, interaction):
        if interaction.get_result_for_outcome(self) == OutcomeResult.SUCCESS:
            return build_outcome_actions(interaction, self._success_actions)
        else:
            return build_outcome_actions(interaction, self._failure_actions)

    def _get_success_chance(self, interaction):
        resolver = interaction.get_resolver()
        chance = self._success_chance.get_chance(resolver)
        sim = interaction.sim
        chance += sim.get_actor_success_modifier(interaction.affordance, resolver)
        chance += sim.get_success_chance_modifier()
        chance *= interaction.get_skill_multiplier(interaction.success_chance_multipliers, sim)
        return sims4.math.clamp(0, chance, 1)

    def decide(self, interaction, update_global_outcome_result=False):
        debug_outcome_index = self._find_debug_outcome_index(interaction)
        if debug_outcome_index:
            if debug_outcome_index == 1:
                interaction.store_result_for_outcome(self, OutcomeResult.FAILURE)
                if update_global_outcome_result:
                    interaction.global_outcome_result = OutcomeResult.FAILURE
                    interaction.outcome_display_message = self._failure_actions.display_message
            if debug_outcome_index == 2:
                interaction.store_result_for_outcome(self, OutcomeResult.SUCCESS)
                if update_global_outcome_result:
                    interaction.global_outcome_result = OutcomeResult.SUCCESS
                    interaction.outcome_display_message = self._failure_actions.display_message
            logger.error('Debug Outcome Index failed for interaction, {}, the debug index{} is outside the range of outcomes for Dual Outcome types.'.format(interaction, debug_outcome_index), owner='shipark')
            return
        if debug_outcome_style != DebugOutcomeStyle.NONE and debug_outcome_style is not False:
            interaction.store_result_for_outcome(self, _debug_outcome_result())
            if update_global_outcome_result:
                interaction.global_outcome_result = _debug_outcome_result()
            if interaction.get_result_for_outcome(self) == OutcomeResult.SUCCESS:
                interaction.outcome_display_message = self._success_actions.display_message
            else:
                interaction.outcome_display_message = self._failure_actions.display_message
            return
        rand_roll = random.random()
        success_chance = self._get_success_chance(interaction)
        if rand_roll <= success_chance:
            interaction.store_result_for_outcome(self, OutcomeResult.SUCCESS)
            if update_global_outcome_result:
                interaction.global_outcome_result = OutcomeResult.SUCCESS
                interaction.outcome_display_message = self._success_actions.display_message
        else:
            interaction.store_result_for_outcome(self, OutcomeResult.FAILURE)
            if update_global_outcome_result:
                interaction.global_outcome_result = OutcomeResult.FAILURE
                interaction.outcome_display_message = self._failure_actions.display_message
        if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
            sims.sim_log.log_interaction_outcome(interaction, self, 'Dual Outcome', success_chance=success_chance)

    def _get_loot_gen(self):
        aggregate_loot_list = list(self._success_actions.loot_list)
        aggregate_loot_list.extend(self._failure_actions.loot_list)
        yield aggregate_loot_list

    def get_basic_extras_gen(self):
        yield from self._success_actions.basic_extras
        yield from self._failure_actions.basic_extras

    def _get_reactionlet(self, interaction):
        if interaction.get_result_for_outcome(self) == OutcomeResult.SUCCESS:
            if self._success_actions.animation_ref is not None:
                return self._success_actions.animation_ref(interaction).reactionlet
        elif self._failure_actions.animation_ref is not None:
            return self._failure_actions.animation_ref(interaction).reactionlet

    def _get_response(self, interaction):
        if interaction.get_result_for_outcome(self) == OutcomeResult.SUCCESS:
            return self._success_actions.response
        else:
            return self._failure_actions.response

    @property
    def associated_skill(self):
        skill_stat_type = self._get_associated_skill(self._success_actions)
        if skill_stat_type is None:
            skill_stat_type = self._get_associated_skill(self._failure_actions)
        return skill_stat_type

    def validate_basic_extra_tuning(self, interaction_name):
        self._process_actions_for_basic_extra_validation(self._failure_actions, interaction_name)
        self._process_actions_for_basic_extra_validation(self._success_actions, interaction_name)

class TunableOutcomeDual(TunableSingletonFactory):
    FACTORY_TYPE = InteractionOutcomeDual

    def __init__(self, outcome_action_kwargs=None, **kwargs):
        if outcome_action_kwargs is None:
            outcome_action_kwargs = {}
        super().__init__(description="""
                            There are one success and one failure outcome for
                            this interaction.
                            """, success_chance=SuccessChance.TunableFactory(description="""
                            The success chance of the interaction. This
                            determines which dual outcome is run.
                            """), success_actions=TunableOutcomeActions(**outcome_action_kwargs), failure_actions=TunableOutcomeActions(**outcome_action_kwargs), callback=InteractionOutcome.tuning_loaded_callback, **kwargs)

class InteractionOutcomeTestBased(InteractionOutcome):

    def __init__(self, tested_outcomes, fallback_outcomes, prioritized_tested_outcomes, use_fallback_as_default, **kwargs):
        super().__init__()
        self._tested_outcomes = tested_outcomes
        self._fallback_outcomes = fallback_outcomes
        self._prioritized_tested_outcomes = prioritized_tested_outcomes
        self._use_fallback_as_default = use_fallback_as_default
        self._selected_outcome = None
        self._selected_outcome_index = None

    @property
    def consumes_object(self):
        for outcome_tuple in self._prioritized_tested_outcomes:
            if outcome_tuple.outcome.consume_object:
                return True
        for outcome_tuple in self._tested_outcomes:
            for potential_outcome in outcome_tuple.potential_outcomes:
                if potential_outcome.outcome.consume_object:
                    return True
        for fallback_outcome in self._fallback_outcomes:
            if fallback_outcome.outcome.consume_object:
                return True
        return False

    def print_outcome_index(self):
        fallback_outcome_str = '\n'
        fallback_outcomes = len(self._fallback_outcomes)
        if fallback_outcomes > 0:
            fallback_outcome_str += """Fallback Outcomes: ({})
""".format(fallback_outcomes)
        prioritized_tested_outcome_str = '\n'
        prioritized_tested_outcomes_num = len(self._prioritized_tested_outcomes)
        if prioritized_tested_outcomes_num > 0:
            prioritized_tested_outcomes = [outcome for (_, outcome) in self._prioritized_tested_outcomes]
            prioritized_tested_outcome_str += """Prioritized Tested Outcomes: ({})
""".format(prioritized_tested_outcomes)
        tested_outcome_str = '('
        test_counter = 0
        total_potential_outcomes = 0
        for outcomes_and_test in self._tested_outcomes:
            test_counter = test_counter + 1
            potential_outcome_counter = 0
            for _ in outcomes_and_test.potential_outcomes:
                total_potential_outcomes += 1
                potential_outcome_counter += 1
            tested_outcome_str += '{}: {} Potential Outcomes'.format(test_counter, potential_outcome_counter)
            tested_outcome_str += ')' if test_counter == len(self._tested_outcomes) else ',\n'
        total_outcome_num = total_potential_outcomes + fallback_outcomes + prioritized_tested_outcomes_num
        return """Total Outcome Count:({})
""".format(total_outcome_num) + fallback_outcome_str + prioritized_tested_outcome_str + """Tested Outcomes: ({})
""".format(total_potential_outcomes) + tested_outcome_str

    def _get_outcome_index(self, interaction):
        if self._selected_outcome_index is None:
            return super()._get_outcome_index(interaction)
        return self._selected_outcome_index

    def _build_elements(self, interaction):
        if self._selected_outcome is None:
            return super()._build_elements(interaction)
        return build_outcome_actions(interaction, self._selected_outcome)

    @staticmethod
    def cheat_outcome_style_test(curr_debug_style, outcome):
        if curr_debug_style == outcome.outcome_result:
            return True
        return False

    def _set_debug_outcome(self, debug_outcome_index, resolver):
        fallback_outcomes_num = len(self._fallback_outcomes)
        prioritized_outcomes_num = len(self._prioritized_tested_outcomes)
        total_potential_outcomes = fallback_outcomes_num + prioritized_outcomes_num + sum(len(x.potential_outcomes) for x in self._tested_outcomes)
        if debug_outcome_index < 0:
            logger.error('Attempting to set a negative value {} for the debug outcome index.', debug_outcome_index, owner='amwu')
            return (None, None)
        if debug_outcome_index > total_potential_outcomes:
            logger.error('Attempting to set a debug outcome index for {} that is greater than the amount of outcomes available.', self.interaction, owner='shipark')
            return (None, None)
        if self._fallback_outcomes and debug_outcome_index <= fallback_outcomes_num:
            return (None, self._fallback_outcomes[debug_outcome_index - 1].outcome)
        if self._prioritized_tested_outcomes and debug_outcome_index <= fallback_outcomes_num + prioritized_outcomes_num:
            return (None, self._prioritized_tested_outcomes[debug_outcome_index - fallback_outcomes_num - 1].outcome)
        if self._tested_outcomes:
            counter = fallback_outcomes_num + prioritized_outcomes_num
            for outcome_tuple in self._tested_outcomes:
                result = outcome_tuple.tests.run_tests(resolver)
                for potential_outcome in outcome_tuple.potential_outcomes:
                    counter = counter + 1
                    if debug_outcome_index == counter:
                        return (result, potential_outcome.outcome)
        return (None, None)

    def decide(self, interaction, update_global_outcome_result=False):
        weights = []
        resolver = interaction.get_resolver()
        curr_debug_style = _debug_outcome_result()
        debug_outcome_index = self._find_debug_outcome_index(interaction)
        if debug_outcome_index:
            (test_result, self._selected_outcome) = self._set_debug_outcome(debug_outcome_index, resolver)
            if self._selected_outcome is not None:
                if test_result is not None and test_result != event_testing.results.TestResult.TRUE:
                    logger.error('Debug Outcome Index failed: outcome ({}) has test result: {}'.format(debug_outcome_index, test_result))
                self._selected_outcome_index = debug_outcome_index
                return
            logger.error('Debug Outcome Index failed for interaction {}', interaction, owner='shipark')
        cheat_active = _is_debug_outcome_style_cheat_active()
        selected_prioritized_outcome = None
        index = len(self._fallback_outcomes)
        for outcome_and_tests in self._prioritized_tested_outcomes:
            index += 1
            if cheat_active:
                if not self.cheat_outcome_style_test(curr_debug_style, outcome_and_tests.outcome):
                    continue
            elif outcome_and_tests.tests.run_tests(resolver):
                continue
            if interaction.allow_outcomes or outcome_and_tests.outcome.force_outcome_on_exit:
                selected_prioritized_outcome = outcome_and_tests.outcome
                break
        if selected_prioritized_outcome:
            self._selected_outcome = selected_prioritized_outcome
            self._selected_outcome_index = index
            interaction.store_result_for_outcome(self, self._selected_outcome.outcome_result)
            if update_global_outcome_result:
                interaction.global_outcome_result = self._selected_outcome.outcome_result
                if sims.sim_log.archiver.enabled:
                    sims.sim_log.log_interaction('Tested Outcome: Prioritized List', interaction, msg=sims.sim_log.create_tested_outcome_message(self._selected_outcome))
            if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
                sims.sim_log.log_interaction_outcome(interaction, self, 'Tested Outcome: Prioritized List', is_tested_outcome=True, msg=sims.sim_log.create_tested_outcome_message(self._selected_outcome))
            return
        index = len(self._fallback_outcomes) + len(self._prioritized_tested_outcomes)
        for outcome_tuple in self._tested_outcomes:
            if cheat_active or outcome_tuple.tests.run_tests(resolver):
                for outcome in outcome_tuple.potential_outcomes:
                    index += 1
                    if cheat_active and not self.cheat_outcome_style_test(curr_debug_style, outcome.outcome):
                        continue
                    if interaction.allow_outcomes or outcome.outcome.force_outcome_on_exit:
                        weight = outcome.weight.get_multiplier(interaction.get_resolver())
                        if weight > 0:
                            weights.append((weight, (outcome.outcome, index)))
            else:
                index += len(outcome_tuple.potential_outcomes)
        index = 0
        if self._use_fallback_as_default or not weights or cheat_active:
            for outcome in self._fallback_outcomes:
                index += 1
                if cheat_active and not self.cheat_outcome_style_test(curr_debug_style, outcome.outcome):
                    continue
                if interaction.allow_outcomes or outcome.outcome.force_outcome_on_exit:
                    weight = outcome.weight.get_multiplier(interaction.get_resolver())
                    if weight > 0:
                        weights.append((weight, (outcome.outcome, index)))
        if weights:
            (self._selected_outcome, self._selected_outcome_index) = sims4.random.weighted_random_item(weights)
            interaction.store_result_for_outcome(self, self._selected_outcome.outcome_result)
            if update_global_outcome_result:
                interaction.global_outcome_result = self._selected_outcome.outcome_result
                if sims.sim_log.archiver.enabled:
                    sims.sim_log.log_interaction('Tested Outcome', interaction, msg=sims.sim_log.create_tested_outcome_message(self._selected_outcome, weights))
            if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
                sims.sim_log.log_interaction_outcome(interaction, self, 'Tested Outcome', is_tested_outcome=True, msg=sims.sim_log.create_tested_outcome_message(self._selected_outcome, weights))
        else:
            self._selected_outcome = None
            self._selected_outcome_index = None

    def _get_loot_gen(self):
        if self._selected_outcome is None:
            return super()._get_loot_gen()
            yield
        for outcome_tuple in self._prioritized_tested_outcomes:
            yield outcome_tuple.outcome.loot_list
        for outcome_tuple in self._tested_outcomes:
            for outcome_weight_pair in outcome_tuple.potential_outcomes:
                yield outcome_weight_pair.outcome.loot_list
        for outcome_weight_pair in self._fallback_outcomes:
            yield outcome_weight_pair.outcome.loot_list

    def get_basic_extras_gen(self):
        for outcome_tuple in self._prioritized_tested_outcomes:
            yield from outcome_tuple.outcome.basic_extras
        for outcome_tuple in self._tested_outcomes:
            for outcome_weight_pair in outcome_tuple.potential_outcomes:
                yield from outcome_weight_pair.outcome.basic_extras
        for outcome_weight_pair in self._fallback_outcomes:
            yield from outcome_weight_pair.outcome.basic_extras

    def _get_reactionlet(self, interaction):
        if self._selected_outcome is None:
            return super()._get_reactionlet(interaction)
        elif self._selected_outcome.animation_ref is not None:
            return self._selected_outcome.animation_ref(interaction).reactionlet

    def _get_response(self, interaction):
        if self._selected_outcome is None:
            return super()._get_response(interaction)
        return self._selected_outcome.response

    def validate_basic_extra_tuning(self, interaction_name):
        for actions in self._fallback_outcomes:
            self._process_actions_for_basic_extra_validation(actions.outcome, interaction_name)
        for actions in self._tested_outcomes:
            for potential_outcome in actions.potential_outcomes:
                self._process_actions_for_basic_extra_validation(potential_outcome.outcome, interaction_name)

    @property
    def associated_skill(self):
        if self._selected_outcome is None:
            return super().associated_skill()
        return self._get_associated_skill(self._selected_outcome)

class TunableOutcomeTestBased(TunableSingletonFactory):
    FACTORY_TYPE = InteractionOutcomeTestBased
    WEIGHT_DESCRIPTION = """
        After all tests have run, the passing outcomes are randomized based on their weights.
        Outcomes with higher weights have a higher chance of being selected while outcomes
        with lower weights have a lower chance of being selected. Each weight
        has a list of multipliers associated with it. Tune the base value
        as the weight that will be applied if all of the tests fail. Otherwise
        if all of the tests associated with a multiplier pass the base value 
        will be multiplied by that multiplier.
        """

    def __init__(self, outcome_action_kwargs=None, **kwargs):
        if outcome_action_kwargs is None:
            outcome_action_kwargs = {}
        super().__init__(description="""
            Based on the tests and the weights of the outcomes, a
            single outcome will be selected.
            """, tested_outcomes=TunableList(description="""
                If all of the tests pass, the outcomes will be randomly selected
                based on the provided weight.
                """, tunable=TunableTuple(tests=event_testing.tests.TunableTestSet(), potential_outcomes=TunableList(description="""
                        List of weight/outcome pairs.
                        """, tunable=TunableTuple(outcome=TunableOutcomeActions(**outcome_action_kwargs), weight=TunableMultiplier.TunableFactory(description="""
                                A tunable list of tests and multipliers to apply to the 
                                weight of the outcome.
                                """))))), prioritized_tested_outcomes=TunableList(description="""
                A higher-prioritized list of tested outcomes. These are NOT
                weighted and instead will select by the first test that passes;
                if any item from this list passes then it will be the only
                outcome, and if none pass we will move on to choosing a 
                tested outcome as normal.
                """, tunable=TunableTuple(tests=event_testing.tests.TunableTestSet(), outcome=TunableOutcomeActions(**outcome_action_kwargs))), fallback_outcomes=TunableList(description="""
                These outcomes will only be considered if none of the Tested Outcomes pass their tests.
                If Use Fallback As Default is checked, these outcomes will be considered along with any TestedOutcomes that passed.
                """, tunable=TunableTuple(outcome=TunableOutcomeActions(**outcome_action_kwargs), weight=TunableMultiplier.TunableFactory(description="""
                        A tunable list of tests and multipliers to apply to the 
                        weight of the outcome.
                        """))), use_fallback_as_default=Tunable(description="""
                If enabled, the Fallback Outcomes list will always be considered along with any Tested Outcomes that pass their tests.
                If disabled, the Fallback Outcomes list will only be used as a fallback if none of the Tested Outcomes pass their tests.
                """, tunable_type=bool, default=False))

class InteractionOutcomePartial(InteractionOutcome):

    def __init__(self, default_actions, total_failure, single_success_string, partial_success_string, all_success_string, single_failure_string, all_failure_string, notification, test_and_results, **kwargs):
        super().__init__()
        self._actions = None
        self._default_actions = default_actions
        self._total_failure = total_failure
        self._single_success_string = single_success_string
        self._partial_success_string = partial_success_string
        self._all_success_string = all_success_string
        self._single_failure_string = single_failure_string
        self._all_failure_string = all_failure_string
        self._notification = notification
        self._test_and_results = test_and_results

    @property
    def consumes_object(self):
        if self._actions is not None:
            return self._actions.consume_object
        return self._default_actions.consume_object or self._total_failure is not None and self._total_failure.consume_object

    def _get_outcome_index(self, interaction):
        return 0

    def _build_elements(self, interaction):
        if self._actions is not None:
            return build_outcome_actions(interaction, self._actions)
        else:
            return build_outcome_actions(interaction, self._default_actions)

    def _get_error_and_string(self, interaction, sim):
        resolver = interaction.get_resolver(picked_item_ids=(sim.id,))
        for test_string_pair in self._test_and_results:
            if test_string_pair.test.run_tests(resolver):
                return (False, test_string_pair.result_string(sim))
        return (True, True)

    def _send_notification(self, text, sim):
        notification = self._notification(sim, text=lambda *_, **__: text)
        notification.show_dialog()

    def print_outcome_index(self):
        return 'Partial Outcome Index, (0).'

    def decide(self, interaction, update_global_outcome_result=False):
        self._actions = self._default_actions
        picked_sims = interaction.get_participants(ParticipantType.PickedSim)
        if picked_sims:
            valid_sim_ids = set()
            picked_sim_count = len(picked_sims)
            actor = interaction.sim
            if picked_sim_count == 1:
                sim = next(iter(picked_sims))
                (return_val, error_string) = self._get_error_and_string(interaction, sim)
                if not return_val:
                    if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
                        sims.sim_log.log_interaction_outcome(interaction, self, 'partial Outcome: single fail')
                    if self._single_failure_string:
                        text = self._single_failure_string(error_string)
                        self._send_notification(text, actor)
                else:
                    if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
                        sims.sim_log.log_interaction_outcome(interaction, self, 'partial Outcome: single success')
                    valid_sim_ids.add(sim.id)
                    if self._single_success_string:
                        text = self._single_success_string(actor, sim)
                        self._send_notification(text, actor)
            else:
                bullet_points = []
                for sim in picked_sims:
                    (return_val, error_string) = self._get_error_and_string(interaction, sim)
                    if not return_val:
                        bullet_points.append(error_string)
                    else:
                        valid_sim_ids.add(sim.id)
                valid_sim_count = len(valid_sim_ids)
                if valid_sim_count == picked_sim_count:
                    if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
                        sims.sim_log.log_interaction_outcome(interaction, self, 'partial Outcome: multiple total success')
                    if self._all_success_string:
                        text = interaction.create_localized_string(self._all_success_string)
                        self._send_notification(text, actor)
                else:
                    bullet_text = LocalizationHelperTuning.get_bulleted_list(None, *bullet_points)
                    if valid_sim_count == 0:
                        if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
                            sims.sim_log.log_interaction_outcome(interaction, self, 'partial Outcome: multiple total failure')
                        if self._all_failure_string:
                            text = self._all_failure_string(bullet_text)
                            self._send_notification(text, actor)
                    else:
                        if sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
                            sims.sim_log.log_interaction_outcome(interaction, self, 'partial Outcome: partial success')
                        if self._partial_success_string:
                            text = self._partial_success_string(bullet_text)
                            self._send_notification(text, actor)
            interaction.interaction_parameters['picked_item_ids'] = valid_sim_ids
            if not valid_sim_ids and self._total_failure is not None:
                self._actions = self._total_failure
        elif sims.sim_log.outcome_archiver.enabled or sims.sim_log.sim_outcome_archiver.enabled:
            sims.sim_log.log_interaction_outcome(interaction, self, 'partial Outcome: No picked sims')
        interaction.store_result_for_outcome(self, self._actions.outcome_result)
        if update_global_outcome_result:
            interaction.global_outcome_result = self._actions.outcome_result
            interaction.outcome_display_message = self._actions.display_message

    def _get_loot_gen(self):
        if self._actions is not None:
            aggregate_loot_list = list(self._actions.loot_list)
        else:
            aggregate_loot_list = list(self._default_actions.loot_list)
            if self._total_failure is not None:
                aggregate_loot_list.extend(self._total_failure.loot_list)
        yield aggregate_loot_list

    def get_basic_extras_gen(self):
        if self._actions is not None:
            yield from self._actions.basic_extras
        if self._default_actions is not None:
            yield from self._default_actions.basic_extras

    def _get_reactionlet(self, interaction):
        if self._actions is not None:
            if self._actions.animation_ref is not None:
                return self._actions.animation_ref(interaction).reactionlet
        elif self._default_actions.animation_ref is not None:
            return self._default_actions.animation_ref(interaction).reactionlet

    def _get_response(self, interaction):
        if self._actions is not None:
            return self._actions.response
        else:
            return self._default_actions.response

    @property
    def associated_skill(self):
        if self._actions is not None:
            return self._get_associated_skill(self._actions)
        skill_stat_type = self._get_associated_skill(self._default_actions)
        if skill_stat_type is None and self._total_failure is not None:
            skill_stat_type = self._get_associated_skill(self._total_failure)
        return skill_stat_type

    def validate_basic_extra_tuning(self, interaction_name):
        self._process_actions_for_basic_extra_validation(self._default_actions, interaction_name)
        if self._total_failure is not None:
            self._process_actions_for_basic_extra_validation(self._total_failure, interaction_name)

class TunableOutcomePartial(TunableSingletonFactory):
    FACTORY_TYPE = InteractionOutcomePartial

    def __init__(self, outcome_action_kwargs=None, **kwargs):
        if outcome_action_kwargs is None:
            outcome_action_kwargs = {}
        super().__init__(description="""
                            Filters the list of picked sims based on tests before 
                            applying the action.  Also sends notifications with 
                            multiple options for creating the text based on sims
                            failing to pass the filter/test.
                            
                            Example usage:
                            Travel_DummyInteractions_Phone_TravelWith
                            
                            The player selects two Sims, one asleep and one
                            awake, to travel with. We want the travel to still
                            proceed but with the asleep Sim removed from the
                            list of picked Sims and a TNS to show telling the
                            player that the asleep Sim will not travel with
                            them. This can be accomplished by tuning the partial
                            outcome to have a filter for sleeping and the string
                            \"{0.SimName} is asleep!\" to show for any picked Sim
                            that matches the filter. Now say we want to widen
                            the criteria for removing Sims to travel with to
                            also include low relationship, busy due to being at
                            work, etc. We can add more filters and strings to
                            the partial outcome to remove those Sims, e.g.
                            adding the filter and string pairs of: low rel
                            filter and \"{0.SimName} would rather not come.\",
                            busy filter and
                            \"{0.SimName}\" is busy!\", etc.
                            """, default_actions=TunableOutcomeActions(**outcome_action_kwargs), total_failure=OptionalTunable(description="""
                            If specified, then if all picked sims fail to pass
                            these actions will replace the default
                            """, tunable=TunableOutcomeActions(**outcome_action_kwargs)), callback=InteractionOutcome.tuning_loaded_callback, single_success_string=TunableLocalizedStringFactory(description="""
                             The text of the notification that is displayed when the only sim
                             in the list of picked sims passes.  Arg 0 is actor, 1 is picked sim
                             """), partial_success_string=TunableLocalizedStringFactory(description="""
                             The text of the notification that is displayed when at least 1 sim,
                             but not all the sims, fail to pass. arg0 is a bulleted list of individual
                             failure strings
                             """), all_success_string=TunableLocalizedStringFactory(description="""
                             The text of the notification that is displayed when there are
                             multiple sims and they all pass.  No args.
                             """), single_failure_string=TunableLocalizedStringFactory(description="""
                             The text of the notification that is displayed when there is only
                             1 sim, and it fails to pass. arg 0 is a non bulleted list of the individual
                             failure string.
                             """), all_failure_string=TunableLocalizedStringFactory(description="""
                             The text of the notification that is displayed when all the sims
                             fail to pass. arg 0 is bulleted list of individual failure strings
                             """), notification=UiDialogNotification.TunableFactory(description="""
                             The notification that is displayed.
                             """, locked_args={'text': None}), test_and_results=TunableList(description="""
                             A list of tests and string returned if sim passes the test.
                             """, tunable=TunableTuple(test=event_testing.tests.TunableTestSet(description="""
                                     A set of tests that are run against the prospective sims. At least
                                     one test must pass in order for the sim to be removed from the list
                                     and the error message displayed.
                                     All sims will pass if there are no tests.
                                     Picked_sim is the participant type for the prospective sim.
                                     """), result_string=TunableLocalizedStringFactory(description="""
                                     The text that is displayed for a sim that passes a test
                                     arg 0 is the sim
                                     """))), **kwargs)

class TunableResponseSelector(TunableVariant):

    class TunableResponsePaired(TunableFactory):

        @staticmethod
        def _create_response(interaction, animation, **kwargs):
            return animation(interaction, use_asm_cache=False, **kwargs)

        FACTORY_TYPE = _create_response

        def __init__(self, description='A response that plays on both Sims.', **kwargs):
            super().__init__(animation=TunableAnimationReference(interaction_asm_type=InteractionAsmType.Response, participant_enum_override=(ParticipantTypeResponsePaired, ParticipantTypeResponsePaired.TargetSim), description='The response animation to play.'), description=description, **kwargs)

    class TunableResponseIndividual(TunableFactory):

        @staticmethod
        def _on_tunable_loaded_callback(cls, fields, source, *, animations):
            for (participant_type, animation_element) in animations.items():
                add_auto_constraints = TunableAnimationReference.get_default_callback(InteractionAsmType.Response)
                add_auto_constraints(cls, fields, source, actor_participant_type=participant_type, target_participant_type=None, factory=animation_element.factory, overrides=animation_element.overrides)

        @staticmethod
        def _create_response(interaction, *, animations, setup_asm_override=DEFAULT, **kwargs):
            participant_types = set(animations)
            sims = set()
            for participant_type in participant_types:
                sims.update(interaction.get_participants(participant_type, listener_filtering_enabled=True))
            actor_in_sims = interaction.sim in sims
            sims.discard(interaction.sim)
            sims_ordered = [sim for sim in sims]
            if actor_in_sims:
                sims_ordered.insert(0, interaction.sim)

            def generate_setup_asm(sim, actor_name):

                def setup_asm(asm):
                    result = sim.posture.setup_asm_interaction(asm, sim, None, actor_name, None)
                    if result and interaction.set_carry_track_param:
                        sim_parent = sim.parent
                        if sim_parent is not None and sim_parent.is_sim:
                            set_carry_track_param_if_needed(asm, sim_parent, actor_name, sim)
                    return result

                return setup_asm

            def do_responses(_):
                arb_accumulator = services.current_zone().arb_accumulator_service
                with arb_accumulator.parallelize():
                    for sim in sims_ordered:
                        best_participant_type = interaction.get_participant_type(sim, restrict_to_participant_types=participant_types)
                        response_animation = animations.get(best_participant_type)
                        if response_animation is None:
                            continue
                        if sim is not interaction.sim or setup_asm_override is DEFAULT:
                            setup_asm = generate_setup_asm(sim, response_animation.factory.actor_name)
                        else:
                            setup_asm = setup_asm_override
                        arb = animation.arb.Arb()
                        response = response_animation(interaction, setup_asm_override=setup_asm, use_asm_cache=False, **kwargs)
                        response_asm = response.get_asm()
                        if response_asm is None:
                            logger.error('Failed to get response ASM {} for interaction {} outcome.', response_animation.name, interaction, owner='rmccord')
                            return
                        response.append_to_arb(response_asm, arb)
                        if sim.posture.rerequests_idles:
                            posture_idle = sim.posture.idle_animation(sim.posture.source_interaction)
                            posture_asm = posture_idle.get_asm()
                            posture_idle.append_to_arb(posture_asm, arb)
                        arb_accumulator.add_arb(arb)

            work = do_responses
            if work:
                if not actor_in_sims:
                    work = (flush_all_animations, work)
            return work

        FACTORY_TYPE = _create_response

        def __init__(self, description='A response that plays distinct animations on Actor and TargetSim.', **kwargs):
            super().__init__(callback=self._on_tunable_loaded_callback, animations=TunableMapping(key_type=TunableEnumEntry(ParticipantTypeResponse, ParticipantType.Actor), key_name='target', value_type=TunableAnimationReference(callback=None, interaction_asm_type=InteractionAsmType.Response, participant_enum_override=(ParticipantTypeResponse, ParticipantTypeResponse.Invalid)), value_name='animation', description='A mapping of participants to the animation they should play. If a Sim is found more than onceit will only have the first animation played on it. Tuning this field will override animation_actorand animation_target.'), description=description, **kwargs)

    def __init__(self, description="""
        Responses are short, one-shot animations 
        that we play after the conclusion of interactions. They are usually 
        meant to convey how the Sims felt about how the interaction went and 
        are thus almost always related to emotions.
        These can be configured to play on a specific participant or can be 
        paired between actor and target.
        """, participant_enum_override=DEFAULT, **kwargs):
        super().__init__(paired=self.TunableResponsePaired(), individual=self.TunableResponseIndividual(), description=description, **kwargs)

class TunableOutcomeActions(TunableTuple):
    ADD_TARGET_AFFORDANCE_LOOT_KEY = 'add_target_affordance_loot'

    def __init__(self, animation_callback=DEFAULT, allow_route_events=False, allow_multi_si_cancel=False, allow_social_animation=False, locked_args=None, **kwargs):
        import interactions.base.basic
        animation_ref = TunableAnimationReference(callback=animation_callback, interaction_asm_type=InteractionAsmType.Outcome, description='The one-shot animation ref to play')
        animation_ref = OptionalTunable(animation_ref)
        if allow_route_events:
            kwargs['route_events'] = TunableList(description="""
                If enabled, and the sim transitions AFTER this interaction
                runs, it will play these route events during that transition.
                Note that these are NOT guaranteed. The sim could be performing
                a transition that does not require a route.
                """, tunable=TunableTuple(description="""
                    The route event and participant to play it.
                    """, route_event=TunableReference(description="""
                        The route event we want to play after the interaction.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('RouteEvent',), pack_safe=True), participant=TunableEnumEntry(description="""
                        The participant we want to play the route event.
                        """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.Actor)))
        else:
            locked_args = {} if locked_args is None else locked_args
            locked_args['route_events'] = None
        if allow_multi_si_cancel:
            cancel_si = OptionalTunable(TunableEnumFlags(description="""
                                                                     Every participant in this list will have the SI
                                                                     associated with the interaction owning this outcome
                                                                     canceled.
                                                                     """, enum_type=ParticipantType))
        else:
            cancel_si = TunableVariant(description="""
                                        When enabled, the outcome will cancel the owning
                                        interaction's parent SI.
                                        """, locked_args={'enabled': ParticipantType.Actor, 'disabled': None}, default='disabled')
        if allow_social_animation:
            kwargs['social_animation'] = OptionalTunable(description="""
                If enabled, specify an animation that will be played once for
                the entire social group.
                """, tunable=TunableAnimationReference())
        else:
            locked_args = {} if locked_args is None else locked_args
            locked_args['social_animation'] = None
        if locked_args is None:
            locked_args = {TunableOutcomeActions.ADD_TARGET_AFFORDANCE_LOOT_KEY: True}
        elif TunableOutcomeActions.ADD_TARGET_AFFORDANCE_LOOT_KEY not in locked_args:
            locked_args.update({TunableOutcomeActions.ADD_TARGET_AFFORDANCE_LOOT_KEY: True})
        super().__init__(animation_ref=animation_ref, xevt=OptionalTunable(description="""
                             When specified, the outcome will be associated to this xevent.
                             """, tunable=Tunable(tunable_type=int, default=None)), response=OptionalTunable(TunableResponseSelector()), force_outcome_on_exit=Tunable(description="""
                             If checked outcome will always be given even if
                             interaction was canceled. If unchecked, outcome
                             will only be given if mixer, one_shot, or
                             naturally finishing interaction.
                             """, tunable_type=bool, default=False), loot_list=TunableList(description="""
                             A list of pre-defined loot operations.
                             """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True)), consume_object=Tunable(description="""
                             If checked, the loot list generated in the target
                             object's consumable component will be added to
                             this outcome's loot list.
                             """, tunable_type=bool, default=False), continuation=TunableContinuation(description='An affordance to be pushed as part of an outcome.'), cancel_si=cancel_si, events_to_send=TunableList(TunableEnumEntry(TestEvent, TestEvent.Invalid, description='events types to send')), display_message=OptionalTunable(description="""
                             If set, flyaway text will be shown.
                             """, tunable=TunableLocalizedString(default=None, description='Localized string that is shown as flyaway text')), parameterized_autonomy=TunableMapping(description="""
                             Specify parameterized autonomy for the participants of the interaction.
                             """, key_type=TunableEnumEntry(description="""
                                 The participant to run parameterized autonomy for.
                                 """, tunable_type=ParticipantType, default=ParticipantType.Actor), value_type=TunableTuple(requests=TunableList(description="""
                                     A list of parameterized autonomy requests to run.
                                     """, tunable=TunableParameterizedAutonomy()), fallback_notification=OptionalTunable(description="""
                                    If set, this notification will be displayed
                                    if the request fails to find an interaction.
                                    """, tunable=TunableUiDialogNotificationSnippet()), push_on_success_or_fail=TunableList(description="""
                                    A List of tuples containing a participant
                                    and an affordance to push on that
                                    participant when there is a sucessful or
                                    failed parameterized autonomy request. 
                                    
                                    If it succeeded, The affordance will be 
                                    pushed targeting the same target as the 
                                    autonomy request and take the context of 
                                    the selected interaction.
                                    
                                    If failed, it will be pushed on the
                                    Actor and retain the context of the
                                    current interaction.
                                    
                                    This allows you to let one sim
                                    run an autonomy request to find an object
                                    and then have multiple participants run
                                    an interaction on that object.
                                    
                                    example: When putting a child to bed the
                                    adult runs parameterized autonomy to find
                                    a bed, and once we find the bed we want to
                                    push the bed_sleep interaction on the child.
                                    In that case who would be whaterver
                                    participant the child is and the affordance
                                    would be bed_sleep.
                                    """, tunable=TunableTuple(description="""
                                        A Participant and an affordance to
                                        push on that participant.
                                        """, who=TunableEnumEntry(description="""
                                            The participant from the current
                                            interaction that you want to push
                                            the affordance on.
                                            """, tunable_type=ParticipantType, default=ParticipantType.TargetSim), affordance=TunableReference(description="""
                                            The affordance that you want to 
                                            push that will be targeting the 
                                            object targeted by the successful
                                            parameterized autonomy request.
                                            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), push_on_fail=Tunable(description="""
                                            If checked, it will push an interaction 
                                            on the actor when autonomy fails.
                                            """, tunable_type=bool, default=False), target_participant=OptionalTunable(description="""
                                            If set, the pushed affordance will have this participant as target.
                                            Otherwise, if will have the who participant
                                            """, tunable=TunableEnumEntry(tunable_type=ParticipantType, default=ParticipantType.Actor)))))), outcome_result=TunableEnumEntry(description="""
                             The interaction outcome result to consider this interaction result. This is
                             important for testing interactions, such as an aspiration that wants to know
                             if a Sim has successfully kissed another Sim. All interactions that a designer
                             would consider a success case for such a scenario would be assured here.
                             """, tunable_type=OutcomeResult, default=OutcomeResult.SUCCESS), basic_extras=interactions.base.basic.TunableBasicExtrasFrag(), override_interaction_source=OptionalTunable(description="""
                            If enabled, we will override the source of this pushed SI.
                            
                            [TS4-479153]
                            We have a problem with stand postures fighting each other and the continuation being cancelled.
                            As this is only happening when pushed from autonomy, the only way I've found of fixing it is to override the source
                            Tech Debt ticket will be created to investigate further. 
                            """, tunable=TunableEnumEntry(tunable_type=InteractionSource, default=InteractionSource.SCRIPT)), locked_args=locked_args, **kwargs)

TUNABLE_OUTCOME_DESCRIPTION = """
    An outcome defines a series of actions or effects that run and are applied
    when an interaction completes.
    """

class TunableOutcome(TunableVariant):

    def __init__(self, description=TUNABLE_OUTCOME_DESCRIPTION, default='none', allow_none=True, allow_single=True, allow_dual=True, allow_test_based=True, allow_route_events=False, allow_multi_si_cancel=False, allow_social_animation=False, outcome_locked_args=None, animation_callback=DEFAULT, allow_partial=True, **kwargs):
        outcome_type_kwargs = {}
        outcome_action_kwargs = {}
        outcome_action_kwargs['allow_route_events'] = allow_route_events
        outcome_action_kwargs['allow_multi_si_cancel'] = allow_multi_si_cancel
        outcome_action_kwargs['allow_social_animation'] = allow_social_animation
        outcome_action_kwargs['animation_callback'] = animation_callback
        if outcome_locked_args is not None:
            outcome_action_kwargs['locked_args'] = outcome_locked_args
        if allow_none:
            kwargs['none'] = TunableOutcomeNone()
        if allow_single:
            kwargs['single'] = TunableOutcomeSingle(outcome_action_kwargs=outcome_action_kwargs, **outcome_type_kwargs)
        if allow_dual:
            kwargs['dual'] = TunableOutcomeDual(outcome_action_kwargs=outcome_action_kwargs, **outcome_type_kwargs)
        if allow_test_based:
            kwargs['test_based'] = TunableOutcomeTestBased(outcome_action_kwargs=outcome_action_kwargs, **outcome_type_kwargs)
        if allow_partial:
            kwargs['partial'] = TunableOutcomePartial(outcome_action_kwargs=outcome_action_kwargs, **outcome_type_kwargs)
        super().__init__(description="""
                            This is how we play different content depending on 
                            some in-game decision.
                            Outcome animations can be used following basic 
                            content, but keep in mind that you will be using 
                            the same ASM instance if your element uses the same 
                            ASM as the basic content and thus it will be played 
                            at the last state used by that content.
                            These should always be one-shot! We do not have 
                            duration control on outcomes. 
                            """, default=default, **kwargs)

