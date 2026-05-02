# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from typing import Tuple
    from careers.career_tuning import CareerLevel
    from aspirations.aspiration_tuning import AspirationAssignment
import services
import date_and_time
from careers.career_base import TELEMETRY_HOOK_CAREER_ASSIGNMENT_END, TELEMETRY_ASSIGNMENT_COMPLETED
from careers.career_ops import CareerTimeOffReason
from careers.career_tuning import Career
from date_and_time import sim_ticks_per_day, TimeSpan
from careers.career_enums import CareerShiftType, CareerPromotionReason
from kingdom.kingdom_service import KingdomService

class NobleCareer(Career):

    def __init__(self, sim_info, init_track=False):
        super().__init__(sim_info, init_track)
        self._waiting_for_first_assignment = False

    @property
    def should_have_assignments(self):
        return False

    @property
    def should_send_completed_assignments_telemetry(self) -> 'bool':
        return False

    @property
    def set_at_work_when_attending(self) -> 'bool':
        return False

    @property
    def is_busy(self) -> 'bool':
        return False

    @property
    def force_create_alarms_on_restore(self) -> 'bool':
        return True

    @property
    def should_reset_career_on_end_session(self) -> 'bool':
        return True

    def offer_assignments(self, forced_assignment=None):
        pass

    def should_auto_promote(self) -> 'bool':
        return services.get_career_service().noble_career_auto_promotion_enabled

    def early_warning_callback(self):
        pass

    def clear_and_request_assignments(self) -> 'None':
        self.clear_career_assignments()
        assignments = self.get_assignments_to_offer(just_accepted=self._waiting_for_first_assignment)
        if not assignments:
            return
        self.accept_assignments(assignments)
        self.resend_career_data()

    def _start_work_callback(self, scheduler, alarm_data, extra_data):
        if self.on_assignment and self._current_work_start is not None:
            return
        if self.on_assignment and self._current_work_start is None:
            kingdom_service = services.kingdom_service()
            kingdom_service.on_joined(self.sim_info, self.current_level_tuning.level)
        if self._is_sim_participating_in_blocking_event():
            self._requested_day_off_reason = CareerTimeOffReason.PTO
            self._taking_day_off_reason = CareerTimeOffReason.PTO
        elif not self._taking_day_off_reason == CareerTimeOffReason.PTO:
            self._requested_day_off_reason = CareerTimeOffReason.WORK_FROM_HOME_NOBLE
            self._taking_day_off_reason = CareerTimeOffReason.WORK_FROM_HOME_NOBLE
        super()._start_work_callback(scheduler=scheduler, alarm_data=alarm_data, extra_data=extra_data)
        if not self.on_assignment and self._taking_day_off_reason != CareerTimeOffReason.PTO:
            self.clear_and_request_assignments()
        self._waiting_for_first_assignment = False

    def apply_assignment_performance_change(self, total_assignments) -> 'None':
        super().apply_assignment_performance_change(total_assignments)
        self.resend_career_data()

    def get_current_work_duration_in_hours(self) -> 'float':
        time = TimeSpan(sim_ticks_per_day())
        time_in_hours = time.in_hours()
        return time_in_hours

    def _end_work_callback(self, _):
        if self._is_sim_participating_in_blocking_event() and self.pto > 0:
            self.add_pto(-1)
        if self.on_assignment:
            self.calculate_assignment_results()
            self.clear_career_assignments()
        super()._end_work_callback(_)

    def calculate_worked_data(self, current_level_tuning:'CareerLevel', time_at_work:'float') -> 'Tuple[float, float]':
        return (self.get_current_work_duration_in_hours(), 1)

    def get_hours_worked(self) -> 'float':
        return self.get_current_work_duration_in_hours()

    def join_career(self, career_history=None, career_track=None, user_level_override=None, career_level_override=None, give_skipped_rewards=True, defer_rewards=False, schedule_shift_override=CareerShiftType.ALL_DAY, show_join_msg=True, disallowed_reward_types=(), force_rewards_to_sim_info_inventory=False, defer_first_assignment=False, schedule_init_only=False, allow_outfit_generation=True, show_icon_override_picker=True, owner_id=None):
        _waiting_for_first_assignment = True
        super().join_career(career_history=career_history, career_track=career_track, user_level_override=user_level_override, career_level_override=career_level_override, give_skipped_rewards=give_skipped_rewards, defer_rewards=defer_rewards, schedule_shift_override=schedule_shift_override, show_join_msg=False, disallowed_reward_types=disallowed_reward_types, force_rewards_to_sim_info_inventory=force_rewards_to_sim_info_inventory, defer_first_assignment=defer_first_assignment, schedule_init_only=schedule_init_only, allow_outfit_generation=allow_outfit_generation, show_icon_override_picker=show_icon_override_picker, owner_id=owner_id)
        kingdom_service = services.kingdom_service()
        kingdom_service.on_joined(self.sim_info, self.current_level_tuning.level)
        self.send_join_career_message(show_icon_override_picker=False)

    def quit_career(self, *args, **kwargs) -> 'None':
        super().quit_career(*args, **kwargs)
        kingdom_service = services.kingdom_service()
        kingdom_service.on_quit(self.sim_info, self.level)

    def _promote(self, levels_to_promote:'int'=1, allow_branch_popup_for_npc=False, reason:'CareerPromotionReason'=None):
        res = super()._promote(levels_to_promote=levels_to_promote, allow_branch_popup_for_npc=allow_branch_popup_for_npc, reason=reason)
        if self.on_assignment:
            self._create_end_of_work_day_alarm()
        self.clear_and_request_assignments()
        kingdom_service = services.kingdom_service()
        kingdom_service.on_sim_promoted(self.sim_info, self.current_level_tuning.level)
        return res

    def _demote(self, levels_to_demote:'int'=1):
        res = super()._demote(levels_to_demote=levels_to_demote)
        if self.on_assignment:
            self._create_end_of_work_day_alarm()
        self.clear_and_request_assignments()
        kingdom_service = services.kingdom_service()
        kingdom_service.on_sim_demoted(self.sim_info, self.current_level_tuning.level)
        return res

    def get_company_name(self):
        kingdom_service = services.kingdom_service()
        return kingdom_service.get_company_name(self.sim_info)

    def get_salary(self) -> 'int':
        return self.get_hourly_pay()*date_and_time.HOURS_PER_DAY

    def send_assignment_update(self, gig_id:'int'=None, objective_id:'int'=None, assignment:'AspirationAssignment'=None):
        super().send_assignment_update(gig_id=gig_id, objective_id=objective_id)
        if assignment in self._active_assignments:
            aspiration_tracker = self._sim_info.aspiration_tracker
            result = aspiration_tracker.milestone_completed(assignment)
            if result:
                self._send_assignment_telemetry(TELEMETRY_HOOK_CAREER_ASSIGNMENT_END, assignment, TELEMETRY_ASSIGNMENT_COMPLETED, result)

    def added_to_travel_group(self):
        if self.on_assignment:
            self.clear_career_assignments()
            self.resend_career_data()

    def removed_from_travel_group(self):
        self.clear_and_request_assignments()

