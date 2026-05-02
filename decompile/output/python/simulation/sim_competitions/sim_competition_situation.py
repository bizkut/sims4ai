# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from codecs import StreamReaderWriter
    from default_property_stream_reader import DefaultPropertyStreamReader
    from event_testing.resolver import Resolver
    from objects.game_object import GameObject
    from role.role_state import RoleState
    from sims.sim import Sim
    from situations.situation_serialization import JobData, SituationSeed
    from situations.situation_job import SituationJob
    from situations.situation_goal import SituationGoal
    from situations.situation_goal_set import SituationGoalSet
    from sims.sim_info import SimInfo
from date_and_time import create_time_span
from event_testing.test_events import TestEvent
from event_testing.resolver import SingleSimResolver
from situations.situation_complex import CommonInteractionCompletedSituationState, SituationComplexCommon, SituationStateData, TunableSituationJobAndRoleState, CommonSituationState
from sims4.tuning.tunable import TunableTuple, TunableList, OptionalTunable, TunableReference
from sims4.tuning.tunable_base import GroupNames
import alarms
import services
import sims4
CURRENT_ROUND = 'current_round'
ACTIVE_STAGE = 'active_stage'
OPPONENT_QUEUE_IDS = 'opponent_queue_ids'

class _WaitForSpawn(CommonSituationState):
    pass

class _RoundStage(CommonInteractionCompletedSituationState):
    FACTORY_TUNABLES = {'additional_minor_goals': OptionalTunable(description="""
            Optional list of goals only active during this stage.
            """, tunable=TunableList(description="""
                A list of goal sets, each one starting a chain of goal sets, for selecting minor goals.
                These goals will only be active between rounds and have no bearing on tournament result.
                """, tunable=TunableReference(description="""
                    A goal set to use for selecting minor goals.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL_SET), class_restrictions=('SituationGoalSet',), pack_safe=True))), 'active_opponent_role_state': TunableReference(description="""
            The job and role assigned to the sim that will be actively participating in the round.
            NOTE: This role should only be assigned here, while the role and job change field should have
            the role that all other opponents should be in.
            """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',))}

    def __init__(self, active_opponent_role_state:'TunableReference', additional_minor_goals:'OptionalTunable'=None, **kwargs) -> 'None':
        super().__init__(**kwargs)
        self._additional_minor_goals = additional_minor_goals
        self._active_opponent_role_state = active_opponent_role_state

    def _get_role_state_overrides(self, sim:'Sim', job_type:'SituationJob', role_state_type:'RoleState', role_affordance_target:'GameObject') -> 'Tuple[RoleState, GameObject]':
        return (role_state_type, role_affordance_target)

    def _additional_tests(self, sim_info:'SimInfo', event:'TestEvent', resolver:'Resolver') -> 'bool':
        if self.owner is None:
            return False
        if self.owner.alarm_handle is not None:
            return False
        return sim_info.id == self.owner.active_competitor.id and (not resolver.interaction.target.is_sim or resolver.interaction.target is self.owner.opponent_queue[self.owner.current_round])

    def _on_interaction_of_interest_complete(self, **kwargs) -> 'None':
        self.owner.advance_stage()

    def on_activate(self, reader:'DefaultPropertyStreamReader'=None) -> 'None':
        super().on_activate(reader)
        if self.owner.current_round != -1 and self.owner.opponents_ready == len(self.owner.rounds):
            if self._additional_minor_goals is not None:
                self.owner._goal_tracker._realized_minor_goals.clear()
                for minor_goal_chain in self._additional_minor_goals:
                    self.owner.offer_minor_goal(minor_goal_chain, self.owner.opponent_queue[self.owner.current_round], False)
            self.owner._set_sim_role_state(self.owner.opponent_queue[self.owner.current_round], self._active_opponent_role_state)

    def on_deactivate(self):
        if self._additional_minor_goals is not None:
            self.owner.remove_minor_goals(self._additional_minor_goals)
        super().on_deactivate()

class SimCompetitionSituation(SituationComplexCommon):
    INSTANCE_TUNABLES = {'rounds': TunableList(description="""
            The list of rounds containing all necessary data to perform it. Rounds will be performed in order.
            """, tunable=TunableTuple(description="""
                All data about a single round.
                """, round_stages=TunableTuple(description="""
                    Necessary information for playing stages of this situation
                    """, active_stage=_RoundStage.TunableFactory(description="""
                        The stage where sims are performing competition affordance.
                        """), between_rounds_stage=_RoundStage.TunableFactory(description="""
                        The stage where sims are preparing for the next round.
                        """)), minor_goals=TunableList(description="""
                    A list of goal sets, each one starting a chain of goal sets, for selecting minor goals.
                    First one from each chain will be offered at the beginning of the tournament.
                    """, tunable=TunableReference(description="""
                        A goal set to use for selecting minor goals.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL_SET), class_restrictions=('SituationGoalSet',), pack_safe=True))), tuning_group=GroupNames.COMPETITION), 'wait_state': _WaitForSpawn.TunableFactory(description="""
            The stage where situation waits for all required sims to spawn.
            """, tuning_group=GroupNames.COMPETITION), 'main_competitor_job_and_role_states': TunableSituationJobAndRoleState(description="""
            The job and role assigned to the active sim.
            """, tuning_group=GroupNames.COMPETITION), 'opponent_job_and_role_states': TunableSituationJobAndRoleState(description="""
            The job and role assigned to the NPC opponents.
            """, tuning_group=GroupNames.COMPETITION), 'spectator_job_and_role_states': TunableSituationJobAndRoleState(description="""
            The job and role assigned to spectators.
            """, tuning_group=GroupNames.COMPETITION), 'competition_cancelled_loot': TunableList(description="""
            A list of loot operations to apply to the active sim if the situation was cancelled.
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), tuning_group=GroupNames.COMPETITION)}

    def __init__(self, seed:'SituationSeed') -> 'None':
        super().__init__(seed)
        self.current_round = -1
        self._active_stage = True
        self._current_stage = None
        self.active_competitor = None
        self.opponent_queue = [None]*len(self.rounds)
        self._opponent_queue_ids = []
        self._tournament_match_goals = []
        self._results_shown = False
        self.opponents_ready = 0
        self.alarm_handle = None
        reader = self._seed.custom_init_params_reader
        if reader is not None:
            self.current_round = reader.read_int8(CURRENT_ROUND, -1)
            self._active_stage = reader.read_bool(ACTIVE_STAGE, True)
            self._opponent_queue_ids = reader.read_uint64s(OPPONENT_QUEUE_IDS, [])

    def _save_custom(self, seed):
        self._goal_tracker._realized_minor_goals.clear()
        super()._save_custom(seed)

    def _save_custom_situation(self, writer:'StreamReaderWriter') -> 'None':
        super()._save_custom_situation(writer)
        if self.current_round != -1:
            writer.write_int8(CURRENT_ROUND, self.current_round)
            writer.write_bool(ACTIVE_STAGE, self._current_stage == self.rounds[self.current_round].round_stages.active_stage)
            writer.write_uint64s(OPPONENT_QUEUE_IDS, self._opponent_queue_ids)

    def on_first_assignment_pass_completed(self):
        super().on_first_assignment_pass_completed()
        if self.current_round != -1:
            if self._active_stage:
                self._current_stage = self.rounds[self.current_round].round_stages.active_stage
                self.offer_round_goals()
            else:
                self._current_stage = self.rounds[self.current_round].round_stages.between_rounds_stage
            self._change_state(self._current_stage())

    def start_situation(self) -> 'None':
        super().start_situation()
        services.get_event_manager().register_single_event(self, TestEvent.InteractionComplete)
        self._change_state(self.wait_state())

    def _destroy(self) -> 'None':
        services.get_event_manager().unregister_single_event(self, TestEvent.InteractionComplete)
        if not self._results_shown:
            if self.active_competitor is not None:
                resolver = SingleSimResolver(self.active_competitor.sim_info)
                for loot in self.competition_cancelled_loot:
                    loot.apply_to_resolver(resolver)
            self._show_result(None, True)
        for goal in self._tournament_match_goals:
            goal.destroy()
        super()._destroy()

    def get_target_object(self) -> 'Optional[Sim]':
        if self.current_round != -1 and self.opponents_ready == len(self.rounds):
            return self.opponent_queue[self.current_round]

    def offer_minor_goal(self, minor_goal_chain:'SituationGoalSet', target_sim_info:'SimInfo', main_goal:'bool'=False) -> 'None':
        goal = super().offer_minor_goal(minor_goal_chain, target_sim_info)
        if goal is not None and main_goal:
            self._tournament_match_goals.append(goal)

    def offer_round_goals(self) -> 'None':
        round_counter = self.current_round
        for round in self.rounds:
            for minor_goal_chain in round.minor_goals:
                if round_counter < len(self.opponent_queue):
                    self.offer_minor_goal(minor_goal_chain, self.opponent_queue[round_counter].sim_info, True)
                    round_counter += 1

    def advance_stage(self) -> 'None':
        if self._current_stage == self.rounds[self.current_round].round_stages.active_stage and self.current_round != len(self.rounds) - 1:
            self._current_stage = self.rounds[self.current_round].round_stages.between_rounds_stage
        elif self._current_stage == self.rounds[self.current_round].round_stages.between_rounds_stage:
            self.current_round = self.current_round + 1
            self._current_stage = self.rounds[self.current_round].round_stages.active_stage
            self.offer_round_goals()
        self._change_state(self._current_stage())

    def on_goal_completed(self, goal:'SituationGoal') -> 'None':
        super().on_goal_completed(goal)
        if goal in self._tournament_match_goals:
            self._tournament_match_goals.remove(goal)
            if len(self._tournament_match_goals) == 0:
                self.alarm_handle = alarms.add_alarm(self, create_time_span(minutes=1), self._show_result)

    def _on_add_sim_to_situation(self, sim:'Sim', job_type:'JobData', role_state_type_override:'RoleState'=None) -> 'None':
        check_if_ready = False
        if job_type is self.opponent_job_and_role_states.job:
            index = -1
            if sim.id in self._opponent_queue_ids:
                index = self._opponent_queue_ids.index(sim.id)
            if index == -1:
                self._opponent_queue_ids.append(sim.id)
                self.opponent_queue[self.opponents_ready] = sim
            else:
                self.opponent_queue[index] = sim
            self.opponents_ready += 1
            check_if_ready = True
        elif job_type is self.main_competitor_job_and_role_states.job:
            self.active_competitor = sim
            check_if_ready = True
        super()._on_add_sim_to_situation(sim, job_type, role_state_type_override)
        if check_if_ready and self.active_competitor is not None and self.opponents_ready == len(self.rounds) and self.current_round == -1:
            self.refresh_situation_goals()
            self.current_round = 0
            self._current_stage = self.rounds[self.current_round].round_stages.active_stage
            self._change_state(self._current_stage())
            self.offer_round_goals()

    def _show_result(self, _, situation_cancelled:'bool'=False) -> 'None':
        self._results_shown = True
        matches_won = 0
        if not situation_cancelled:
            if self._goal_tracker is not None and self._goal_tracker._realized_main_goal is not None:
                matches_won = self._goal_tracker._realized_main_goal.completed_iterations
        sc_service = services.get_sim_competition_service()
        sc_service.end_competition(self.situation_id, matches_won)
        goal_chains_to_remove = [goal_chain.chosen_goal_set_type for goal_chain in self._goal_tracker._realized_minor_goals.values()]
        self.remove_minor_goals(goal_chains_to_remove)
        if not situation_cancelled:
            self._self_destruct()

    def get_situation_goal_actor(self):
        return self.active_competitor.sim_info

    @classmethod
    def _get_tuned_job_and_default_role_state_tuples(cls) -> 'List[Tuple[SituationJob, RoleState]]':
        return [(cls.main_competitor_job_and_role_states.job, cls.main_competitor_job_and_role_states.role_state), (cls.opponent_job_and_role_states.job, cls.opponent_job_and_role_states.role_state), (cls.spectator_job_and_role_states.job, cls.spectator_job_and_role_states.role_state)]

    @classmethod
    def default_job(cls) -> 'Optional[SituationJob]':
        pass

    @classmethod
    def _states(cls) -> 'Tuple[SituationStateData, ...]':
        state_data = []
        state_data.append(SituationStateData(0, _WaitForSpawn, factory=cls.wait_state))
        state_index = 1
        for tournament_round in cls.rounds:
            for stage in tournament_round.round_stages:
                state_data.append(SituationStateData(state_index, _RoundStage, factory=stage[1]))
                state_index = state_index + 1
        return state_data

    @classmethod
    def get_tuned_jobs(cls) -> '[SituationJob]':
        return [cls.main_competitor_job_and_role_states.job, cls.opponent_job_and_role_states.job, cls.spectator_job_and_role_states.job]

