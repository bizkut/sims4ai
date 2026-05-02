# Decompiled with unpyc3
from date_and_time import create_time_span
from event_testing.test_events import TestEvent
from interactions.context import InteractionContext, InteractionSource
from interactions.interaction_cancel_compatibility import InteractionCancelCompatibility, InteractionCancelReason
from interactions.interaction_finisher import FinishingType
from interactions.priority import Priority
from sims4.tuning.tunable import Tunable, TunableSimMinute, TunableReference
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import classproperty
from situations.situation import Situation
from situations.situation_complex import SituationComplexCommon, SituationState, SituationStateData
import services
import sims4.log
import sims4.tuning.tunable
import situations.bouncer
logger = sims4.log.Logger('Fire', default_owner='rfleig')

class FireSituation(SituationComplexCommon):
    INSTANCE_TUNABLES = {'victim_job': sims4.tuning.tunable.TunableTuple(situation_job=TunableReference(description="""
                                A reference to the SituationJob used during a fire.
                                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), fire_panic_state=TunableReference(description="""
                                The state while the sim is panicking due to fire.
                                """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), fire_unaware_state=TunableReference(description="""
                                The state while the sim is unaware there is a 
                                fire on the lot.
                                """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), fire_safe_state=TunableReference(description="""
                                The state while the Sim has made it safely away
                                from the fire.
                                """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), post_fire_state=TunableReference(description="""
                                The state the Sim is in after the fire has gone
                                out.
                                """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), save_infant_or_toddler_state=TunableReference(description="""
                                The state the Sim is in while they are saving
                                an infant or toddler.
                                """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), tuning_group=GroupNames.SITUATION), 'got_to_safety_interaction': situations.situation_complex.TunableInteractionOfInterest(description="""
            The interaction to look for when a Sim has routed off of the lot
            and safely escaped the fire.
            """), 'got_to_safety_interaction_carried_sim': situations.situation_complex.TunableInteractionOfInterest(description="""
            The interaction to look for when a carried Sim has routed off of the lot
            and safely escaped the fire.
            """), 'panic_interaction': situations.situation_complex.TunableInteractionOfInterest(description="""
            The interaction that a sim runs while panicking. 
            """), 'go_back_to_panic_interactions': situations.situation_complex.TunableInteractionOfInterest(description="""
            The interactions to look for when a Sim has routed back on to a
            lot that is on fire which will cause the Sim to go back into panic
            mode.
            """), 'save_infant_or_toddler_interaction': TunableReference(description="""
            The interaction to push on a Sim to save an infant or toddler from the fire.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions='SuperInteraction'), 'TIME_POST_FIRE_IN_SIM_MINUTES': TunableSimMinute(description="""
            Number of Sim minutes that the situation can be in the _PostFireState
            before the situation ends.
            """, default=60)}
    REMOVE_INSTANCE_TUNABLES = Situation.NON_USER_FACING_REMOVE_INSTANCE_TUNABLES

    @classmethod
    def _states(cls):
        return (SituationStateData(1, _PanicState), SituationStateData(2, _UnawareState), SituationStateData(3, _SafeState), SituationStateData(4, _PostFireState), SituationStateData(5, _SaveInfantOrToddlerState))

    @classmethod
    def _get_tuned_job_and_default_role_state_tuples(cls):
        return [(cls.victim_job.situation_job, cls.victim_job.fire_panic_state)]

    @classmethod
    def default_job(cls):
        return cls.victim_job.situation_job

    @classproperty
    def has_no_klout(cls):
        return True

    def start_situation(self):
        super().start_situation()
        self._change_state(_UnawareState())

    def advance_to_panic(self):
        curr_state_type = type(self._cur_state)
        if curr_state_type == _UnawareState or curr_state_type == _PostFireState:
            self._change_state(_PanicState())

    def advance_to_post_fire(self):
        self._change_state(_PostFireState())

    def reset_to_unaware(self):
        if type(self._cur_state) != _UnawareState:
            self._cancel_duration_alarm()
            self._change_state(_UnawareState())

    def on_remove(self):
        fire_service = services.get_fire_service()
        if fire_service is not None:
            for sim in self.all_sims_in_situation_gen():
                fire_service.remove_fire_situation(sim)
        super().on_remove()

sims4.tuning.instances.lock_instance_tunables(FireSituation, exclusivity=situations.bouncer.bouncer_types.BouncerExclusivityCategory.FIRE, creation_ui_option=situations.situation_types.SituationCreationUIOption.NOT_AVAILABLE, duration=0)

class _UnawareState(SituationState):

    def on_activate(self, reader=None):
        logger.debug('Sim is entering the Unaware state during a fire.')
        super().on_activate(reader)
        self.owner._set_job_role_state(self.owner.victim_job.situation_job, self.owner.victim_job.fire_unaware_state)
        fire_service = services.get_fire_service()
        fire_service.register_for_panic_callback()

class _PanicState(SituationState):

    def on_activate(self, reader=None):
        logger.debug('Sim is entering the Panic State during a fire.')
        super().on_activate(reader)
        self.owner._set_job_role_state(self.owner.victim_job.situation_job, self.owner.victim_job.fire_panic_state)
        for custom_key in self.owner.got_to_safety_interaction.custom_keys_gen():
            self._test_event_register(TestEvent.InteractionComplete, custom_key)
        for custom_key in self.owner.got_to_safety_interaction_carried_sim.custom_keys_gen():
            self._test_event_register(TestEvent.InteractionComplete, custom_key)
        for custom_key in self.owner.panic_interaction.custom_keys_gen():
            self._test_event_register(TestEvent.InteractionComplete, custom_key)

    def _on_set_sim_role_state(self, sim, job_type, role_state_type, role_affordance_target):
        super()._on_set_sim_role_state(sim, job_type, role_state_type, role_affordance_target)
        InteractionCancelCompatibility.cancel_interactions_for_reason(sim, InteractionCancelReason.FIRE, FinishingType.FIRE, 'Interaction was canceled due to a fire on the lot.')

    def handle_event(self, sim_info, event, resolver):
        if event is TestEvent.InteractionComplete:
            if not self.owner.is_sim_info_in_situation(sim_info):
                return
            if resolver(self.owner.got_to_safety_interaction) or resolver(self.owner.got_to_safety_interaction_carried_sim):
                self._change_state(_SafeState())
            elif resolver(self.owner.panic_interaction) and services.get_fire_service().has_infant_or_toddler_to_save_for_sim(sim_info):
                self._change_state(_SaveInfantOrToddlerState())

class _SaveInfantOrToddlerState(SituationState):

    def on_activate(self, reader=None):
        logger.debug('Sim is entering the Save Infant or Toddler state during a fire.')
        super().on_activate(reader)
        self.owner._set_job_role_state(self.owner.victim_job.situation_job, self.owner.victim_job.save_infant_or_toddler_state)
        for custom_key in self.owner.got_to_safety_interaction.custom_keys_gen():
            self._test_event_register(TestEvent.InteractionComplete, custom_key)

    def _on_set_sim_role_state(self, sim, job_type, role_state_type, role_affordance_target):
        super()._on_set_sim_role_state(sim, job_type, role_state_type, role_affordance_target)
        infant_or_toddler = services.get_fire_service().get_infant_or_toddler_to_save_for_sim(sim.sim_info)
        if infant_or_toddler is None:
            self._change_state(_PanicState())
        InteractionCancelCompatibility.cancel_interactions_for_reason(sim, InteractionCancelReason.DEATH, FinishingType.FIRE, 'Interaction was canceled due to saving an infant or toddler from a fire.', additional_cancel_sources=(InteractionSource.SCRIPT,))
        InteractionCancelCompatibility.cancel_interactions_for_reason(infant_or_toddler, InteractionCancelReason.DEATH, FinishingType.FIRE, 'Interaction was canceled due to an infant or toddler being saved from a fire.', additional_cancel_sources=(InteractionSource.SCRIPT,))
        context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High, client=None, pick=None)
        sim.push_super_affordance(self.owner.save_infant_or_toddler_interaction, infant_or_toddler, context)

    def handle_event(self, sim_info, event, resolver):
        if not self.owner.is_sim_info_in_situation(sim_info):
            return
        if event is TestEvent.InteractionComplete and resolver(self.owner.got_to_safety_interaction):
            if services.get_fire_service().has_infant_or_toddler_to_save_for_sim(sim_info):
                self._change_state(_SaveInfantOrToddlerState())
            else:
                self._change_state(_SafeState())

class _SafeState(SituationState):

    def on_activate(self, reader=None):
        logger.debug('Sim is entering the Safe State during a fire.')
        super().on_activate(reader)
        self.owner._set_job_role_state(self.owner.victim_job.situation_job, self.owner.victim_job.fire_safe_state)
        for custom_key in self.owner.go_back_to_panic_interactions.custom_keys_gen():
            self._test_event_register(TestEvent.InteractionStart, custom_key)

    def handle_event(self, sim_info, event, resolver):
        if not self.owner.is_sim_info_in_situation(sim_info):
            return
        if event is TestEvent.InteractionStart and resolver(self.owner.go_back_to_panic_interactions) and resolver.sim_info.get_sim_instance().is_on_active_lot():
            self._change_state(_PanicState())

class _PostFireState(SituationState):

    def on_activate(self, reader=None):
        logger.debug('Sim is entering the Post Fire State during a fire.')
        super().on_activate(reader)
        self.owner._set_job_role_state(self.owner.victim_job.situation_job, self.owner.victim_job.post_fire_state)
        post_fire_duration = create_time_span(minutes=self.owner.TIME_POST_FIRE_IN_SIM_MINUTES)
        self.owner._set_duration_alarm(duration_override=post_fire_duration)
        for custom_key in self.owner.go_back_to_panic_interactions.custom_keys_gen():
            self._test_event_register(TestEvent.InteractionStart, custom_key)

    def handle_event(self, sim_info, event, resolver):
        if event is TestEvent.InteractionStart and resolver(self.owner.go_back_to_panic_interactions):
            self._change_state(_UnawareState())

