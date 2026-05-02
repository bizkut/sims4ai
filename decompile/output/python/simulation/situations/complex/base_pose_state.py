# Decompiled with unpyc3
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
from sims4.tuning.tunable import TunableInterval, TunableSimMinute
from situations.situation_complex import CommonInteractionCompletedSituationState
import sims4
logger = sims4.log.Logger('Situation Base Pose State')

class BasePoseState(CommonInteractionCompletedSituationState):
    CLASS_MEMBER_DELAY_TIMEOUT = 'class_member_delay_timeout'
    MISS_INTERACTION_TIMEOUT = 'miss_interaction_timeout'
    FACTORY_TUNABLES = {'member_delay_time': TunableInterval(description="""
            The delay between when the instructor does a pose or enters a state
            and when a class member copies that pose or state.
            """, tunable_type=float, default_lower=1, default_upper=2), 'miss_interaction_time_delay': TunableSimMinute(description="""
            The delay if the interaction we are monitoring to finish this state
            is missing, we will move on.
            """, default=30)}

    def __init__(self, member_delay_time:float, miss_interaction_time_delay:int, **kwargs):
        super().__init__(**kwargs)
        self.member_delay_time = member_delay_time
        self.miss_interaction_time_delay = miss_interaction_time_delay

    def on_activate(self, reader=None) -> None:
        super().on_activate(reader)
        if self.owner is None:
            return
        class_member_job = self.owner.get_class_member_job()
        for sim in self.owner.all_sims_in_job_gen(class_member_job):
            alarm_name = '{}_{}'.format(self.CLASS_MEMBER_DELAY_TIMEOUT, sim.id)
            class_member_delay = self.member_delay_time.random_float()
            self._create_or_load_alarm(alarm_name, class_member_delay, lambda _, sim=sim: self._member_delay_timer_expired(sim), should_persist=True)
        self._create_or_load_alarm(self.MISS_INTERACTION_TIMEOUT, self.miss_interaction_time_delay, lambda _: self._on_interaction_of_interest_complete(), should_persist=True)

    def _member_delay_timer_expired(self, sim) -> None:
        class_member_job = self.owner.get_class_member_job()
        role_state = self._job_and_role_changes.get(class_member_job)
        if role_state is None:
            logger.error("{} doesn't have role state for job {}", self, class_member_job)
            return
        if self.owner.sim_has_job(sim, class_member_job):
            self.owner._set_sim_role_state(sim, role_state)

    def _set_job_role_state(self) -> None:
        class_member_job = self.owner.get_class_member_job()
        for (job, role_state) in self._job_and_role_changes.items():
            if job is not class_member_job:
                self.owner._set_job_role_state(job, role_state)

    def _additional_tests(self, sim_info, event, resolver):
        return self.owner.is_sim_info_in_situation(sim_info)

    def _on_interaction_of_interest_complete(self, **kwargs):
        self.owner.advance_state()

