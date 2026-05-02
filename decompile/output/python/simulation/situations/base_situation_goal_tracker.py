# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import Optional
from distributor.shared_messages import build_icon_info_msg, IconInfoData
from distributor.rollback import ProtocolBufferRollback
from distributor.system import Distributor
from protocolbuffers import Situations_pb2
from situations.situation_goal import SituationGoal, UiSituationGoalStatus
import distributor
import services
import uid

class BaseSituationGoalTracker:

    def __init__(self, situation):
        self._situation = situation
        self._has_offered_goals = False
        self._goal_id_generator = uid.UniqueIdGenerator(1)

    def destroy(self):
        self._situation = None

    def save_to_seed(self, situation_seed):
        raise NotImplementedError

    def load_from_seedling(self, tracker_seedling):
        raise NotImplementedError

    def autocomplete_goals_on_load(self, previous_zone_id):
        pass

    def has_offered_goals(self):
        return self._has_offered_goals

    def refresh_goals(self, completed_goal=None):
        new_goals_offered = self._offer_goals()
        self._situation.on_refresh_completed_goals(completed_goal)
        if new_goals_offered or completed_goal is not None:
            self.send_goal_update_to_client(completed_goal=completed_goal)

    def _offer_goals(self):
        raise NotImplementedError

    def get_goal_info(self):
        raise NotImplementedError

    def get_completed_goal_info(self):
        raise NotImplementedError

    def all_goals_gen(self):
        raise NotImplementedError

    def on_add_sim_to_situation(self, sim, job_type):
        for goal in self.all_goals_gen():
            goal.on_add_sim_to_situation(sim, job_type)

    def on_remove_sim_from_situation(self, sim, job_type):
        for goal in self.all_goals_gen():
            goal.on_remove_sim_from_situation(sim, job_type)

    def handle_goal_completion_for_situation(self, completed_goal:'SituationGoal'=None) -> 'None':
        situation_manager = services.get_zone_situation_manager()
        sim_assignment_complete = situation_manager and situation_manager.sim_assignment_complete
        if not sim_assignment_complete and not self._situation.first_assignment_pass_completed:
            return
        self._situation.on_situation_goal_completed(completed_goal)

    def set_goal_msg(self, msg:'Situations_pb2.SituationGoalsUpdate', completed_goal:'SituationGoal'=None) -> 'None':
        goal_sub_text = self._situation.get_goal_sub_text()
        if goal_sub_text is not None:
            msg.goal_sub_text = goal_sub_text
        goal_button_text = self._situation.get_goal_button_text()
        if goal_button_text is not None:
            msg.goal_button_data.button_text = goal_button_text
            msg.goal_button_data.is_enabled = self._situation.is_goal_button_enabled
            goal_button_required_packs = self._situation.get_goal_button_required_packs()
            if goal_button_required_packs is not None:
                for pack in goal_button_required_packs:
                    msg.goal_button_data.required_packs.append(pack)
        msg.goal_status = UiSituationGoalStatus.COMPLETED
        if completed_goal is not None:
            msg.completed_goal_id = completed_goal.id
            goal_status_override = completed_goal.goal_status_override
            if goal_status_override is not None:
                msg.goal_status = goal_status_override

    def build_goal_message(self, msg:'Situations_pb2.SituationGoalsUpdate', goal:'SituationGoal', highlight_first_incomplete_minor_goal:'bool'=False) -> 'None':
        with ProtocolBufferRollback(msg.goals) as goal_msg:
            goal.build_goal_message(goal_msg)
            if highlight_first_incomplete_minor_goal:
                goal_msg.highlight_goal = True

    def create_msg_situation_goal_update(self, completed_goal:'SituationGoal'=None) -> 'Optional[Situations_pb2.SituationGoalsUpdate]':
        msg = None
        if self._situation.is_user_facing and self._situation.should_display_score and self._situation.is_running:
            msg = Situations_pb2.SituationGoalsUpdate()
            msg.situation_id = self._situation.id
        return msg

    def send_goal_update_to_client(self, completed_goal:'SituationGoal'=None):
        self.handle_goal_completion_for_situation(completed_goal)
        msg = self.create_msg_situation_goal_update(completed_goal)
        if msg is not None:
            op = distributor.ops.SituationGoalUpdateOp(msg)
            Distributor.instance().add_op(self._situation, op)

