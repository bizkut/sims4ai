# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from interactions.base.interaction import Interaction
    from sims.sim import Sim
import alarms
import clock
import interactions
import postures
import random
import services
import sims4.log
import telemetry_helper
from animation.animation_constants import ChoreographyState
from event_testing.resolver import DoubleSimResolver
from event_testing.tests import TunableTestSet
from interactions.aop import AffordanceObjectPair
from interactions.context import InteractionContext
from interactions.interaction_finisher import FinishingType
from interactions.priority import Priority
from sims.sims_pairing_preference import SimsPairingPreference
from sims4.tuning.tunable import TunableReference, OptionalTunable, TunableMapping, TunableTuple, TunableEnumEntry, TunableList, TunableSimMinute, TunablePackSafeReference
from situations.complex.group_dance.group_dance_situation import GroupDanceSituation
from situations.situation_complex import SituationStateData, CommonInteractionCompletedSituationState
TELEMETRY_GROUP_SITUATIONS = 'SITU'
TELEMETRY_HOOK_START_SITUATION = 'STAS'
TELEMETRY_HOOK_STOP_SITUATION = 'STOS'
writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_SITUATIONS)
logger = sims4.log.Logger('GroupPairedDance', default_owner='pgoujet')
DANCE_GROUP = 'Dance'

class _PairedDanceState(CommonInteractionCompletedSituationState):
    FACTORY_TUNABLES = {'max_duration_to_paired_posture': TunableSimMinute(description="""
            Time before considering that the transition to the paired posture failed and remove sim from situation
            """, minimum=1, default=1), 'super_interaction_category': TunablePackSafeReference(description="""
            Category set on the dance super interaction. It allow code to detect the interaction and support
            the continuationfor every choreography step.
            """, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY), allow_none=True), 'mixer_interactions_category': TunablePackSafeReference(description="""
            Category set on every mixers that are used by the dance choreography. It allow code to detect them
            and cancel to proceed to the next choreography step
            """, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY), allow_none=True)}

    def __init__(self, *args, max_duration_to_paired_posture, super_interaction_category, mixer_interactions_category, **kwargs):
        super().__init__(*args, **kwargs)
        self._choreography_state = ChoreographyState.NONE
        self._index_choreography = 0
        self._alarm_choreography = None
        self._alarm_start_choreography = None
        self._sims_ready_to_dance = []
        self._alarm_fallback_posture = None
        self._max_duration_to_paired_posture = max_duration_to_paired_posture
        self._super_interaction_category = super_interaction_category
        self._mixer_interactions_category = mixer_interactions_category

    def on_activate(self, reader=None):
        super().on_activate(reader)
        all_sims = list(self.owner.all_sims_in_situation_gen())
        pairs_to_remove = []
        removed_sims = []
        for sim in all_sims:
            if sim in removed_sims:
                continue
            if not sim.si_state.is_running_affordance(self.owner.constraint_affordance):
                logger.debug('Sim {} not ready to dance, kick from the Group Paired Dance', sim)
                sim_in_pair = False
                for pair in self.owner.pairs:
                    if sim == pair[0] or sim == pair[1]:
                        self.owner.remove_sim_from_situation(pair[0])
                        self.owner.remove_sim_from_situation(pair[1])
                        removed_sims.append(pair[0])
                        removed_sims.append(pair[1])
                        sim_in_pair = True
                        pairs_to_remove.append(pair)
                        break
                if not sim_in_pair:
                    self.owner.remove_sim_from_situation(sim)
        for pair in pairs_to_remove:
            self.owner.pairs.remove(pair)
        if len(self.owner.pairs) == 0:
            self.owner._self_destruct()
            return
        self._alarm_fallback_posture = alarms.add_alarm(self, clock.interval_in_sim_minutes(self._max_duration_to_paired_posture), self._posture_change_fallback)
        logger.debug("Let's start handling in pairs!")
        for pair in self.owner.pairs:
            self._prepare_interaction_cancel(pair[0])
            self._prepare_interaction_cancel(pair[1])
            self._cancel_current_interaction(pair[0])
            self._cancel_current_interaction(pair[1])
            pair[0].on_posture_event.append(self._on_posture_changed)
            pair[1].on_posture_event.append(self._on_posture_changed)
            context = InteractionContext(pair[0], InteractionContext.SOURCE_SCRIPT, Priority.High)
            aop = interactions.aop.AffordanceObjectPair(self.owner.dance_affordance, pair[1], self.owner.dance_affordance, None)
            (test_result, execute_result) = aop.test_and_execute(context)

    def _posture_change_fallback(self, _):
        self._alarm_fallback_posture = None
        for pair in self.owner.pairs[:]:
            if pair[0] not in self._sims_ready_to_dance and pair[1] not in self._sims_ready_to_dance:
                logger.debug("Sims didn't change posture {} {}", pair[0], pair[1])
                pair[0].on_posture_event.remove(self._on_posture_changed)
                pair[1].on_posture_event.remove(self._on_posture_changed)
                self.owner.remove_sim_from_situation(pair[0])
                self.owner.remove_sim_from_situation(pair[1])
                self.owner.pairs.remove(pair)
        if len(self.owner.pairs) == 0:
            self.owner._self_destruct()
        elif len(self.owner.pairs) == len(self._sims_ready_to_dance):
            self._alarm_start_choreography = alarms.add_alarm(self, clock.interval_in_sim_minutes(1), self._start_choreography)

    def _prepare_interaction_cancel(self, sim:'Sim'):
        for interaction in sim.si_state:
            if interaction.is_super:
                interaction.allow_cancel_interaction_generation = False

    def _cancel_current_interaction(self, sim:'Sim'):
        for interaction in sim.si_state:
            if interaction.is_super:
                interaction.cancel(FinishingType.SITUATIONS, cancel_reason_msg='ReadyToDance')

    def _on_posture_changed(self, change, dest_state, track, old_value, new_value):
        posture = old_value or new_value
        current_sim = posture.sim
        if change == postures.PostureEvent.TRANSITION_COMPLETE and self.owner is not None and new_value.posture_type == self.owner.posture_transition_to_dance and current_sim not in self._sims_ready_to_dance:
            logger.debug('Sim {} is ready to start', current_sim)
            self._sims_ready_to_dance.append(current_sim)
            if len(self.owner.pairs) == len(self._sims_ready_to_dance):
                logger.debug('Everybody is ready!!!')
                self._alarm_start_choreography = alarms.add_alarm(self, clock.interval_in_sim_minutes(1), self._start_choreography)
                for pair in self.owner.pairs:
                    pair[0].on_posture_event.remove(self._on_posture_changed)
                    pair[1].on_posture_event.remove(self._on_posture_changed)
                self._alarm_fallback_posture.cancel()
                self._alarm_fallback_posture = None

    def _start_choreography(self, _):
        logger.debug("Let's start Choreography!")
        self._trigger_next_choreography_state()
        self._alarm_start_choreography = None

    def _get_current_dance_interactions(self, sim:'Sim') -> '(Interaction, Interaction)':
        current_interaction = None
        current_mixer = None
        for interaction in sim.queue:
            if interaction.target is not None and interaction.is_super and interaction.category == self._super_interaction_category:
                current_interaction = interaction
            elif interaction.category == self._mixer_interactions_category:
                current_mixer = interaction
        if current_interaction is None:
            for si in sim.si_state:
                if si.category == self._super_interaction_category:
                    current_interaction = si
                    break
        return (current_interaction, current_mixer)

    def _start_dance_interaction(self, sim:'Sim', target_sim:'Sim', new_interaction) -> 'bool':
        if self.owner is None:
            return False
        (current_interaction, current_mixer) = self._get_current_dance_interactions(sim)
        if current_interaction is not None and current_interaction.group_id is not None:
            context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High, group_id=current_interaction.group_id)
            aop = interactions.aop.AffordanceObjectPair(new_interaction, target_sim, new_interaction, current_interaction)
            (test_result, execute_result) = aop.test_and_execute(context)
            if current_mixer is not None:
                current_mixer.cancel(FinishingType.SITUATIONS, cancel_reason_msg='ReadyToDance')
            logger.debug('launching on {} and {} interaction {}', sim, target_sim, new_interaction)
            return True
        else:
            logger.debug('Could not find any dance interaction on {}, will need to break the pair', sim)
            return False

    def _trigger_next_choreography_state(self):
        if self.owner is None:
            return
        situation_done = True
        if self._index_choreography < len(self.owner.choreography):
            next_choreography_step = self.owner.choreography[self._index_choreography]
            transition_from_state = self.owner.dance_transition_interaction_definition.get(self._choreography_state)
            if transition_from_state is not None:
                transition_infos = transition_from_state.get(next_choreography_step.choreography_state)
                if transition_infos is None:
                    logger.error('No transition from {} to {}', self._choreography_state, next_choreography_step.choreography_state)
                    return
                if len(transition_infos) > 0:
                    logger.debug('Start Choreography state {}', next_choreography_step.choreography_state)
                    pairs_to_remove = []
                    for pair in self.owner.pairs:
                        situation_done = False
                        new_interaction = transition_infos[0][0]
                        for transition_info in transition_infos:
                            sim_resolver = DoubleSimResolver(pair[0].sim_info, pair[1].sim_info)
                            if transition_info.tests.run_tests(sim_resolver):
                                new_interaction = transition_info.interaction
                                break
                        if not self._start_dance_interaction(pair[0], pair[1], new_interaction):
                            pairs_to_remove.append(pair)
                        if next_choreography_step.loot is not None:
                            resolver = DoubleSimResolver(pair[0].sim_info, pair[1].sim_info)
                            if resolver is not None:
                                next_choreography_step.loot.apply_to_resolver(resolver)
                    for pair in pairs_to_remove:
                        self.owner.remove_sim_from_situation(pair[0])
                        self.owner.remove_sim_from_situation(pair[1])
                        self.owner.pairs.remove(pair)
                    self._choreography_state = next_choreography_step.choreography_state
                    self._alarm_choreography = alarms.add_alarm(self, clock.interval_in_sim_minutes(next_choreography_step.duration), self._choreography_timer_expired)
        if situation_done:
            for pair in self.owner.pairs:
                (current_interaction, current_mixer) = self._get_current_dance_interactions(pair[0])
                if current_mixer is not None:
                    current_mixer.cancel(FinishingType.SITUATIONS, cancel_reason_msg='End of Choreography')
                if current_interaction is not None:
                    current_interaction.cancel(FinishingType.SITUATIONS, cancel_reason_msg='End of Choreography')
            self._alarm_choreography.cancel()
            self._alarm_choreography = None
            self.owner._self_destruct()

    def _choreography_timer_expired(self, _):
        self._index_choreography += 1
        self._trigger_next_choreography_state()

class GroupPairedDanceSituation(GroupDanceSituation):
    INSTANCE_TUNABLES = {'dance_state': _PairedDanceState.TunableFactory(description="""
            The second situation state where all couples dance
            """, tuning_group=DANCE_GROUP), 'dance_affordance': TunableReference(description="""
            The affordance for leader sim to run with dance movement mixers tuned in.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), tuning_group=DANCE_GROUP), 'invite_init_job': OptionalTunable(description="""
            The Situation job actor would be assigned while join the situation.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB)), disabled_name='use_default_job', enabled_name='specify_job', tuning_group=DANCE_GROUP), 'group_paired_dance_jig': TunableReference(description="""
            The jig to use for the group paired dance.
            """, manager=services.definition_manager(), tuning_group=DANCE_GROUP), 'posture_transition_to_dance': TunableReference(description="""
            Tracking this posture change to trigger the synchronized dance
            """, manager=services.get_instance_manager(sims4.resources.Types.POSTURE), class_restrictions=('Posture',), tuning_group=DANCE_GROUP), 'sim_pairing': SimsPairingPreference.TunableFactory(description="""
            The behavior to create the pairs
            """, tuning_group=DANCE_GROUP), 'dance_transition_interaction_definition': TunableMapping(description="""
            Describe the interaction required to go from one choreography state to another
            """, key_type=TunableEnumEntry(description="""
                The current choreography state
                """, tunable_type=ChoreographyState, default=ChoreographyState.NONE), key_name='current_state', value_type=TunableMapping(description="""
                List of interactions possibilities to go to the future state
                """, key_type=TunableEnumEntry(description="""
                    The future choreography state
                    """, tunable_type=ChoreographyState, default=ChoreographyState.NONE, invalid_enums=(ChoreographyState.NONE,)), value_type=TunableList(description="""
                    List of every interactions possible to go to the next state according to the tests.
                    If no tests pass, the first interaction will be selected by default
                    """, tunable=TunableTuple(description="""
                        Interaction paired with the tests to validate if it should be selected
                        """, tests=TunableTestSet(description="""
                            Tests to select the best interaction to go to the next state
                            """), interaction=TunableReference(description="""
                            Interaction that will make the transition to the next state
                            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('MixerInteraction',), pack_safe=True))), value_name='transition_interaction_possibilities'), value_name='transition_states', tuning_group=DANCE_GROUP), 'choreography': TunableList(description="""
            List of all the steps of the choreography with the time between each of them
            """, tunable=TunableTuple(description="""
                Definition of a Choreography step with the choreography state and the duration 
                """, choreography_state=TunableEnumEntry(description="""
                    The choreography state desired for this choreography step
                    """, tunable_type=ChoreographyState, default=ChoreographyState.NONE, invalid_enums=(ChoreographyState.NONE,)), duration=TunableSimMinute(description="""
                    Time before transitioning to the next state of the choreography
                    """, minimum=1, default=1), loot=OptionalTunable(description="""
                    Loot action that is triggered on every sim when transitioning to the new state of choreography
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)))), tuning_group=DANCE_GROUP), 'max_duration_route_to_position': TunableSimMinute(description="""
            Time before considering that the sim is failing to go to the jig position
            """, minimum=1, default=1, tuning_group=DANCE_GROUP)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pairs = []
        self._routing_fallback_alarm = None
        with telemetry_helper.begin_hook(writer, TELEMETRY_HOOK_START_SITUATION) as hook:
            hook.write_guid('type', self.guid64)

    def start_situation(self):
        super().start_situation()
        self._change_state(self.pre_situation_state.situation_state())

    @classmethod
    def _states(cls):
        base_states = super()._states()
        situation_states = [SituationStateData(2, _PairedDanceState, cls.dance_state)]
        return base_states + tuple(situation_states)

    @classmethod
    def default_job(cls):
        return cls.invite_init_job

    def _check_route_sim(self, sim:'Sim'):
        logger.debug('Register sim number {} out of {} expected sims', self.num_of_sims, self.num_invited_sims)
        if self.num_of_sims == self.num_invited_sims:
            logger.debug('Sims ready to navigate into Jig Position')
            self._routing_fallback_alarm = alarms.add_alarm(self, clock.interval_in_sim_minutes(self.max_duration_route_to_position), self._routing_fallback)
            self._create_situation_geometry()
            all_sims = list(self.all_sims_in_situation_gen())
            (self.pairs, unselected_sims) = self.sim_pairing.create_pairs(all_sims)
            jig_pairs_number = int(len(self._jig_object.parts)/2)
            if jig_pairs_number < len(self.pairs):
                logger.error('You have more pairs of sims than you have slots on your jig')
                return
            jig_slot_indices = [x for x in range(jig_pairs_number)]
            random.shuffle(jig_slot_indices)
            for (index_pair, pair) in enumerate(self.pairs):
                self._route_sim(pair[0], jig_slot_indices[index_pair]*2, all_sims)
                self._route_sim(pair[1], jig_slot_indices[index_pair]*2 + 1, all_sims)

    def _routing_fallback(self, _):
        logger.debug('Fail to route every sim on time, fallback to start choreography')
        next_state = self.get_next_dance_state()
        self._change_state(next_state())
        self._routing_sims.clear()

    def on_deactivate(self):
        self._routing_fallback_alarm.cancel()
        self._routing_fallback_alarm = None

    def get_jig_definition(self):
        return self.group_paired_dance_jig

    def get_next_dance_state(self):
        return self.dance_state

    def _cancel_constraint_affordance_for_sim(self, sim:'Sim'):
        for si in sim.get_all_running_and_queued_interactions():
            if si.affordance is self.constraint_affordance:
                si.cancel(FinishingType.SITUATIONS, cancel_reason_msg='GroupPairedDance Situation done.')

    def _on_remove_sim_from_situation(self, sim:'Sim'):
        logger.debug('{} has been removed from the situation', sim)
        self._cancel_constraint_affordance_for_sim(sim)
        super()._on_remove_sim_from_situation(sim)

    def _destroy(self) -> 'None':
        with telemetry_helper.begin_hook(writer, TELEMETRY_HOOK_STOP_SITUATION) as hook:
            hook.write_guid('type', self.guid64)
        super()._destroy()

