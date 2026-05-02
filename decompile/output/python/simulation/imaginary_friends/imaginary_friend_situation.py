# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from codecs import StreamReaderWriter
    from event_testing.resolver import Resolver
    from objects.game_object import GameObject
    from role.role_state import RoleState
    from sims.sim import Sim
    from sims.sim_info import SimInfo
    from situations.situation_job import SituationJob
    from situations.situation_serialization import JobData
    from typing import *
from event_testing.resolver import SingleActorAndObjectResolver
from event_testing.statistic_tests import StatThresholdTest
from event_testing.test_events import TestEvent
from event_testing.tests import TunableTestVariant, TunableTestSet
from interactions import ParticipantType
from objects import ALL_HIDDEN_REASONS
from sims.sim_spawner import SimSpawner
from sims4.tuning.instances import lock_instance_tunables
from sims4.tuning.tunable import Tunable, TunableList, OptionalTunable
from sims4.tuning.tunable_base import GroupNames
from situations.bouncer.bouncer_types import BouncerExclusivityCategory
from situations.situation import Situation
from situations.situation_complex import SituationComplexCommon, TunableSituationJobAndRoleState, CommonSituationState, CommonInteractionCompletedSituationState, SituationStateData
from venues.venue_constants import NPCSummoningPurpose
import services
import sims4.log
import telemetry_helper
logger = sims4.log.Logger('ImaginaryFriendSituation', default_owner='madang')
TARGET_OBJECT_TOKEN = 'target_object'
TELEMETRY_GROUP_SITUATIONS = 'SITU'
TELEMETRY_HOOK_START_SITUATION = 'STAS'
TELEMETRY_HOOK_STOP_SITUATION = 'STOS'
writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_SITUATIONS)

class _WaitForImaginaryFriendState(CommonInteractionCompletedSituationState):
    FACTORY_TUNABLES = {'imaginary_friend_creation_loot': TunableList(description="""
            A list of loot operations to apply to a newly created Imaginary Friend.
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)))}

    def __init__(self, *args, imaginary_friend_creation_loot=tuple(), **kwargs):
        super().__init__(*args, **kwargs)
        self._imaginary_friend_creation_loot = imaginary_friend_creation_loot

    def _update_state(self) -> 'None':
        if self.owner.summon_inactive_friend:
            self._change_state(self.owner.leave_state())
        else:
            self._change_state(self.owner.greet_friend_state())

    def _on_interaction_of_interest_complete(self, **kwargs) -> 'None':
        imaginary_friend_service = services.get_imaginary_friend_service()
        child_sim = self.owner.child_creator()
        imaginary_friend_sim_info = None
        if child_sim is None:
            logger.error('Failed to add child to {}', self.owner)
            self.owner._self_destruct()
            return
        doll_object = self.owner.target_object
        if doll_object is None:
            logger.warn('Unable to locate Doll object for {}', self.owner)
            self.owner._self_destruct()
            return
        if child_sim == services.get_active_sim():
            doll_object.fade_out()
        if imaginary_friend_service is not None:
            imaginary_friend_id = None
            if self.owner.summon_inactive_friend:
                imaginary_friend_id = imaginary_friend_service.get_inactive_imaginary_friend(child_sim.id)
            else:
                imaginary_friend_id = imaginary_friend_service.get_active_imaginary_friend(child_sim.id)
            if imaginary_friend_id is not None:
                imaginary_friend_sim_info = services.sim_info_manager().get(imaginary_friend_id)
                if imaginary_friend_sim_info is not None and not imaginary_friend_sim_info.is_instanced(allow_hidden_flags=ALL_HIDDEN_REASONS):

                    def _on_spawn_friend(sim) -> 'None':
                        self.owner.invite_sim_to_job(imaginary_friend_sim_info, self.owner.imaginary_friend_job_and_role_state.job)
                        self._update_state()

                    SimSpawner.spawn_sim(imaginary_friend_sim_info, sim_location=child_sim.location, spawn_action=_on_spawn_friend, use_fgl=True, sim_spawner_tags=self.owner.imaginary_friend_job_and_role_state.job().sim_spawner_tags)
                    services.current_zone().venue_service.active_venue.summon_npcs((imaginary_friend_sim_info,), NPCSummoningPurpose.DEFAULT)
                elif imaginary_friend_sim_info is not None:
                    if doll_object is not None:
                        imaginary_friend_service.update_imaginary_friend_doll(imaginary_friend_id, doll_object.id)
                    resolver = self.owner.get_resolver()
                    if resolver is not None:
                        for loot in self._imaginary_friend_creation_loot:
                            loot.apply_to_resolver(resolver)
                    self.owner.invite_sim_to_job(imaginary_friend_sim_info, self.owner.imaginary_friend_job_and_role_state.job)
                    self._update_state()
                    return
        if imaginary_friend_sim_info is None:
            self._change_state(self.owner.leave_state())

    def timer_expired(self):
        self._on_interaction_of_interest_complete()

class _GreetFriendState(CommonInteractionCompletedSituationState):

    def _additional_tests(self, sim_info:'SimInfo', event:'TestEvent', resolver:'Resolver') -> 'None':
        return self.owner.initiating_sim_info == sim_info

    def _on_interaction_of_interest_complete(self, **kwargs) -> 'None':
        self._change_state(self.owner.interact_with_friend_state())

    def timer_expired(self):
        self._on_interaction_of_interest_complete()

class _InteractWithFriendState(CommonSituationState):
    FACTORY_TUNABLES = {'fun_motive_state_test': StatThresholdTest.TunableFactory(description="""
            The statistic test for going to the Fun Motive State.
            """), 'social_motive_state_test': StatThresholdTest.TunableFactory(description="""
            The statistic test for going to the Social Motive State.
            """), 'leave_state_tests': TunableTestSet(description="""
            A set of tests for determining when to go to the Leave State.
            """)}

    def __init__(self, *args, fun_motive_state_test=None, social_motive_state_test=None, leave_state_tests=tuple(), **kwargs):
        super().__init__(*args, **kwargs)
        self._fun_motive_state_test = fun_motive_state_test
        self._social_motive_state_test = social_motive_state_test
        self._leave_state_tests = leave_state_tests

    def on_activate(self, reader=None) -> 'None':
        super().on_activate(reader)
        event_manager = services.get_event_manager()
        event_manager.register_tests(self, (self._fun_motive_state_test, self._social_motive_state_test))
        for test_list in self._leave_state_tests:
            event_manager.register_tests(self, test_list)

    def on_deactivate(self) -> 'None':
        event_manager = services.get_event_manager()
        event_manager.unregister_tests(self, (self._fun_motive_state_test, self._social_motive_state_test))
        for test_list in self._leave_state_tests:
            event_manager.unregister_tests(self, test_list)
        super().on_deactivate()

    def handle_event(self, sim_info:'SimInfo', event:'TestEvent', resolver:'Resolver') -> 'None':
        if self.owner is None or not self.owner.is_sim_in_situation(sim_info.get_sim_instance()):
            return
        situation_resolver = self.owner.get_resolver()
        if situation_resolver is not None:
            try:
                if self._leave_state_tests and self._leave_state_tests.run_tests(situation_resolver):
                    self._change_state(self.owner.leave_state())
                elif situation_resolver(self._fun_motive_state_test):
                    self._change_state(self.owner.fun_motive_state())
                elif situation_resolver(self._social_motive_state_test):
                    self._change_state(self.owner.social_motive_state())
            except AttributeError:
                return

    def timer_expired(self) -> 'None':
        self._change_state(self.owner.leave_state())

class _MotiveState(CommonSituationState):
    FACTORY_TUNABLES = {'interact_with_friend_test': StatThresholdTest.TunableFactory(description="""
            The test for going back to the Interact With Friend State.
            """)}

    def __init__(self, *args, interact_with_friend_test=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._interact_with_friend_test = interact_with_friend_test

    def on_activate(self, reader=None) -> 'None':
        super().on_activate(reader)
        event_manager = services.get_event_manager()
        event_manager.register_tests(self, (self._interact_with_friend_test,))

    def on_deactivate(self) -> 'None':
        event_manager = services.get_event_manager()
        event_manager.unregister_tests(self, (self._interact_with_friend_test,))
        super().on_deactivate()

    def handle_event(self, sim_info:'SimInfo', event:'TestEvent', resolver:'Resolver') -> 'None':
        if not self.owner.is_sim_in_situation(sim_info.get_sim_instance()):
            return
        situation_resolver = self.owner.get_resolver()
        if situation_resolver is not None and situation_resolver(self._interact_with_friend_test):
            self._change_state(self.owner.interact_with_friend_state())

    def timer_expired(self) -> 'None':
        self._change_state(self.owner.interact_with_friend_state())

class _LeaveState(CommonInteractionCompletedSituationState):

    def _on_interaction_of_interest_complete(self, **kwargs) -> 'None':
        if self.owner is not None:
            self._change_state(self.owner.dismiss_state())

    def timer_expired(self) -> 'None':
        if self.owner is not None:
            self._change_state(self.owner.dismiss_state())

class _DismissState(CommonSituationState):

    def timer_expired(self) -> 'None':
        self.owner._self_destruct()

class ImaginaryFriendSituation(SituationComplexCommon):
    INSTANCE_TUNABLES = {'imaginary_friend_job_and_role_state': TunableSituationJobAndRoleState(description="""
            The job and role state for the Imaginary Friend Sim.
            """, tuning_group=GroupNames.ROLES), 'child_job_and_role_state': TunableSituationJobAndRoleState(description="""
            The job and role state for the Child (creator) Sim.
            """, tuning_group=GroupNames.ROLES), 'corporeal_teen_job_and_role_state': OptionalTunable(description="""
            If enabled, the job and role state for the Corporeal teen Sim.
            """, tunable=TunableSituationJobAndRoleState(description="""
                The job and role state for the Corporeal teen Sim.
                """), tuning_group=GroupNames.ROLES), 'wait_for_friend_state': _WaitForImaginaryFriendState.TunableFactory(description="""
            The state where the situation waits for the Imaginary Friend to spawn and
            finish spawning interaction.
            """, display_name='1. Wait For Imaginary Friend Spawn State', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'greet_friend_state': _GreetFriendState.TunableFactory(description="""
            The state where Child greets their Imaginary Friend.
            """, display_name='2. Greet Friend State', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'interact_with_friend_state': _InteractWithFriendState.TunableFactory(description="""
            The default state at which the Child can interact with their Imaginary 
            Friend.
            """, display_name='3. Interact With Imaginary Friend State', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'fun_motive_state': _MotiveState.TunableFactory(description="""
            The state where the Imaginary Friend performs actions to improve their 
            Child's Fun motives.
            """, display_name='4. Fun Motive State', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'social_motive_state': _MotiveState.TunableFactory(description="""
            The state where the Imaginary Friend performs actions to improve their 
            Child's Social motives.
            """, display_name='5. Social Motive State', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'leave_state': _LeaveState.TunableFactory(description="""
            The state in which the Child says goodbye to their Imaginary Friend.
            """, display_name='6. Leave State', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'dismiss_state': _DismissState.TunableFactory(description="""
            The state in which the Imaginary Friend despawns.
            """, display_name='7. Dismiss State', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'situation_start_loot': TunableList(description="""
            A list of loot operations to apply at the start of the situation.
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)), tuning_group=GroupNames.SITUATION), 'situation_end_loot': TunableList(description="""
            A list of loot operations to apply at the end of the situation.
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',)), tuning_group=GroupNames.SITUATION), 'triggers_leave': TunableList(description="""
            The test events that will trigger a change to the leave state.
            Note that only 1 test needs to pass.
            """, tunable=TunableTestVariant(), tuning_group=GroupNames.SITUATION), 'summon_inactive_friend': Tunable(description="""
            If checked, this situation will summon the Child's inactive Imaginary Friend
            and route them through a different set of situation states, bypassing the
            greet, interact, and motive states.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SITUATION)}
    REMOVE_INSTANCE_TUNABLES = Situation.NON_USER_FACING_REMOVE_INSTANCE_TUNABLES

    def __init__(self, *args, **kwargs) -> 'None':
        super().__init__(*args, **kwargs)
        self.target_object = self._get_doll_object()
        event_manager = services.get_event_manager()
        event_manager.register_tests(self, self.triggers_leave)
        with telemetry_helper.begin_hook(writer, TELEMETRY_HOOK_START_SITUATION) as hook:
            hook.write_guid('type', self.guid64)

    @classmethod
    def _states(cls) -> 'Tuple[SituationStateData, ...]':
        return (SituationStateData(1, _WaitForImaginaryFriendState, factory=cls.wait_for_friend_state), SituationStateData(2, _GreetFriendState, factory=cls.greet_friend_state), SituationStateData(3, _InteractWithFriendState, factory=cls.interact_with_friend_state), SituationStateData(4, _MotiveState, factory=cls.fun_motive_state), SituationStateData(5, _MotiveState, factory=cls.social_motive_state), SituationStateData(6, _LeaveState, factory=cls.leave_state), SituationStateData(7, _DismissState, factory=cls.dismiss_state))

    @classmethod
    def _get_tuned_job_and_default_role_state_tuples(cls) -> 'List[Tuple[SituationJob, RoleState]]':
        job_and_roles = [(cls.imaginary_friend_job_and_role_state.job, cls.imaginary_friend_job_and_role_state.role_state), (cls.child_job_and_role_state.job, cls.child_job_and_role_state.role_state)]
        if cls.corporeal_teen_job_and_role_state is not None:
            job_and_roles.append((cls.corporeal_teen_job_and_role_state.job, cls.corporeal_teen_job_and_role_state.role_state))
        return job_and_roles

    @classmethod
    def default_job(cls) -> 'Optional[SituationJob]':
        pass

    def _get_doll_object(self) -> 'Optional[GameObject]':
        resolver = self._seed.extra_kwargs.get('resolver', None)
        child_sim = None
        if resolver is not None:
            child_sim = resolver.get_participant(ParticipantType.Actor)
        reader = self._seed.custom_init_params_reader
        if reader is None:
            doll_object_id = self._seed.extra_kwargs.get('default_target_id', None)
        else:
            doll_object_id = reader.read_uint64(TARGET_OBJECT_TOKEN, None)
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is not None and child_sim is not None:
            if self.summon_inactive_friend:
                imaginary_friend_id = imaginary_friend_service.get_inactive_imaginary_friend(child_sim.id)
            else:
                imaginary_friend_id = imaginary_friend_service.get_active_imaginary_friend(child_sim.id)
            if imaginary_friend_id is not None:
                stored_doll_object_id = imaginary_friend_service.get_imaginary_friend_doll(imaginary_friend_id)
                if doll_object_id is None:
                    doll_object_id = stored_doll_object_id
                elif stored_doll_object_id != doll_object_id:
                    logger.warn('ImaginaryFriendSituation launched from a doll object not matching the one stored for existing Imaginary Friend')
                    doll_obj = services.object_manager().get(doll_object_id)
                    if doll_obj is not None and doll_obj.get_stored_sim_id() == imaginary_friend_id:
                        imaginary_friend_service.update_imaginary_friend_doll(imaginary_friend_id, doll_object_id)
        if doll_object_id is not None:
            return services.object_manager().get(doll_object_id)

    def get_resolver(self) -> 'Optional[SingleActorAndObjectResolver]':
        child_creator_sim = self.child_creator()
        if child_creator_sim is not None:
            additional_participants = {}
            imaginary_friend_service = services.get_imaginary_friend_service()
            if self.corporeal_teen_job_and_role_state is not None:
                imaginary_friend_id = None
                if self.summon_inactive_friend:
                    imaginary_friend_id = imaginary_friend_service.get_inactive_imaginary_friend(child_creator_sim.id)
                else:
                    imaginary_friend_id = imaginary_friend_service.get_active_imaginary_friend(child_creator_sim.id)
                if imaginary_friend_id is not None:
                    imaginary_friend_sim_info = services.sim_info_manager().get(imaginary_friend_id)
                    if imaginary_friend_sim_info is not None:
                        additional_participants = {ParticipantType.TargetSim: (imaginary_friend_sim_info,)}
            return SingleActorAndObjectResolver(child_creator_sim.sim_info, self.target_object, source=self, additional_participants=additional_participants)

    def child_creator(self) -> 'Optional[Sim]':
        return next(self.all_sims_in_job_gen(self.child_job_and_role_state.job), None)

    def get_target_object(self) -> 'Optional[GameObject]':
        return self.target_object

    def get_created_object(self) -> 'Optional[GameObject]':
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is None:
            return
        child_creator_sim = self.child_creator()
        if child_creator_sim is None:
            return
        else:
            if self.summon_inactive_friend:
                imaginary_friend_id = imaginary_friend_service.get_inactive_imaginary_friend(child_creator_sim.id)
            else:
                imaginary_friend_id = imaginary_friend_service.get_active_imaginary_friend(child_creator_sim.id)
            if imaginary_friend_id:
                return services.object_manager().get(imaginary_friend_id)

    def handle_event(self, sim_info:'SimInfo', event:'TestEvent', resolver:'Resolver') -> 'None':
        super().handle_event(sim_info, event, resolver)
        situation_resolver = self.get_resolver()
        if situation_resolver is not None and any(situation_resolver(test) for test in self.triggers_leave):
            self._change_state(self.leave_state())
            return

    def _destroy(self) -> 'None':
        with telemetry_helper.begin_hook(writer, TELEMETRY_HOOK_STOP_SITUATION) as hook:
            hook.write_guid('type', self.guid64)
        imaginary_friend_sim = self.get_created_object()
        if imaginary_friend_sim is not None and imaginary_friend_sim.zone_id == services.current_zone_id():
            imaginary_friend_sim.schedule_destroy_asap()
        if self.target_object is not None:
            self.target_object.fade_in()
        resolver = self.get_resolver()
        if resolver is not None:
            for loot in self.situation_end_loot:
                loot.apply_to_resolver(resolver)
        super()._destroy()
        event_manager = services.get_event_manager()
        event_manager.unregister_tests(self, self.triggers_leave)

    def start_situation(self) -> 'None':
        super().start_situation()
        self._change_state(self.wait_for_friend_state())

    def pre_destroy(self) -> 'None':
        self._change_state(self.leave_state())

    def _on_add_sim_to_situation(self, sim:'Sim', job_type:'JobData', role_state_type_override:'RoleState'=None) -> 'None':
        super()._on_add_sim_to_situation(sim, job_type, role_state_type_override=role_state_type_override)
        if job_type is self.child_job_and_role_state.job:
            resolver = self.get_resolver()
            if resolver is not None:
                for loot in self.situation_start_loot:
                    loot.apply_to_resolver(resolver)
        elif self.corporeal_teen_job_and_role_state is not None and job_type is self.corporeal_teen_job_and_role_state.job and self.target_object is not None and self.target_object.has_custom_name():
            sim.first_name = self.target_object.custom_name

    def _on_remove_sim_from_situation(self, sim:'Sim') -> 'None':
        super()._on_remove_sim_from_situation(sim)
        if self.corporeal_teen_job_and_role_state is not None:
            imaginary_friend_sim = self.get_created_object()
            if imaginary_friend_sim is not None and sim.id == imaginary_friend_sim.id:
                return
        self._self_destruct()

    def _save_custom_situation(self, writer:'StreamReaderWriter') -> 'None':
        super()._save_custom_situation(writer)
        if self.target_object is not None:
            writer.write_uint64(TARGET_OBJECT_TOKEN, self.target_object.id)

lock_instance_tunables(ImaginaryFriendSituation, exclusivity=BouncerExclusivityCategory.VISIT)
