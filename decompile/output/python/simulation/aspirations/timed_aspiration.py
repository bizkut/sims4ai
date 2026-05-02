# Decompiled with unpyc3
from __future__ import annotations
import sims4
from protocolbuffers import Sims_pb2
from protocolbuffers.DistributorOps_pb2 import Operation
from aspirations.aspiration_tuning import AspirationBasic
from aspirations.aspiration_types import AspriationType
from buffs.tunable import TunableBuffReference
from date_and_time import create_time_span, DateAndTime, TimeSpan
from distributor.ops import GenericProtocolBufferOp
from distributor.system import Distributor
from event_testing.resolver import SingleSimResolver
from event_testing.tests import TunableTestSetWithTooltip
from interactions.utils.display_mixin import get_display_mixin
from scheduler import WeeklySchedule
from sims4.tuning.instances import lock_instance_tunables
from sims4.tuning.tunable import TunableList, TunableVariant, OptionalTunable, TunableEnumEntry, TunableReference
from sims4.tuning.tunable_base import ExportModes
from sims4.utils import constproperty, blueprintmethod
from tunable_time import TunableTimeSpan
import alarms
import enum
import services
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo

class TimedAspirationType(enum.Int):
    RESOLUTION = 0
    MIDLIFE_CRISIS = 1
    CHILDHOOD_INSPIRATION = 2

TimedAspirationDefinitionDisplayMixin = get_display_mixin(has_description=True, has_icon=True, has_tooltip=True, use_string_tokens=True, has_secondary_icon=True, export_modes=ExportModes.All, for_tuning_blueprint=True)

class TimedAspiration(TimedAspirationDefinitionDisplayMixin, AspirationBasic):
    INSTANCE_TUNABLES = {'duration': TunableVariant(weekly_schedule=WeeklySchedule.TunableFactory(description="""
                Determines days of the week when the aspiration will deactivate.
                """), duration=TunableTimeSpan(description="""
                The time that this aspiration is active within the tracker.
                """)), 'on_complete_loot_actions': TunableList(description="""
           List of loots operations that will be awarded when 
           this aspiration complete.
           """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), 'on_failure_loot_actions': TunableList(description="""
           List of loots operations that will be awarded when 
           this aspiration fails.
           """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), 'on_cancel_loot_actions': TunableList(description="""
           List of loots operations that will be awarded when 
           this aspiration is cancelled.
           """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), 'warning_buff': OptionalTunable(description="""
            If enabled, the buff is given to the Sim as a warning the aspiration
            duration is ending.
            """, tunable=TunableBuffReference(description="""
                The buff that is given to the Sim when the aspiration is getting
                close to timing out.
                """)), 'tests': TunableTestSetWithTooltip(description="""
            Test set that must pass for this aspiration to be available.
            """), 'timed_aspiration_type': TunableEnumEntry(description="""
            How should this timed aspiration be shown in the user interface.
            """, tunable_type=TimedAspirationType, default=TimedAspirationType.RESOLUTION), 'reward_trait': OptionalTunable(description="""
            The reward trait given when this Timed Aspiration is completed.
            """, tunable=TunableReference(description="""
                A trait to add to the sim when the aspiration is completed.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)))}

    @constproperty
    def aspiration_type():
        return AspriationType.TIMED_ASPIRATION

    @blueprintmethod
    def apply_reward_trait(self, sim_info:'SimInfo') -> 'None':
        if self.reward_trait:
            sim_info.add_trait(self.reward_trait)

    @blueprintmethod
    def apply_on_complete_loot_actions(self, sim_info:'SimInfo') -> 'None':
        resolver = SingleSimResolver(sim_info)
        for loot_action in self.on_complete_loot_actions:
            loot_action.apply_to_resolver(resolver)

    @blueprintmethod
    def apply_on_failure_loot_actions(self, sim_info:'SimInfo') -> 'None':
        resolver = SingleSimResolver(sim_info)
        for loot_action in self.on_failure_loot_actions:
            loot_action.apply_to_resolver(resolver)

    @blueprintmethod
    def apply_on_cancel_loot_actions(self, sim_info:'SimInfo') -> 'None':
        resolver = SingleSimResolver(sim_info)
        for loot_action in self.on_cancel_loot_actions:
            loot_action.apply_to_resolver(resolver)

    @staticmethod
    def generate_aspiration_data(tracker, aspiration, **kwargs):
        return TimedAspirationData(tracker, aspiration)

lock_instance_tunables(TimedAspiration, do_not_register_events_on_load=True)

class AspirationOrganizationTask(TimedAspiration):

    @staticmethod
    def generate_aspiration_data(tracker, aspiration, org_id=None, **kwargs):
        return AspirationOrganizationTaskData(tracker, aspiration, org_id=org_id)

class TimedAspirationData:

    def __init__(self, tracker, aspiration):
        self._tracker = tracker
        self._aspiration = aspiration
        self._end_time = None
        self._end_alarm_handle = None
        self._warning_alarm_handle = None

    @property
    def end_time(self):
        return self._end_time

    def set_tracker(self, tracker):
        self._tracker = tracker

    def clear(self, **kwargs):
        self.send_timed_aspiration_to_client(Sims_pb2.TimedAspirationUpdate.REMOVE)
        self._tracker.deactivate_aspiration(self._aspiration)
        if self._end_alarm_handle is not None:
            self._end_alarm_handle.cancel()
            self._end_alarm_handle = None
        if self._warning_alarm_handle is not None:
            self._warning_alarm_handle.cancel()
            self._warning_alarm_handle = None
        self._end_time = None

    def save(self, msg):
        msg.aspiration = self._aspiration.guid64
        msg.end_time = self._end_time.absolute_ticks() if self._end_time else 0

    def load(self, msg):
        now = services.time_service().sim_now
        if msg.end_time:
            self._end_time = DateAndTime(msg.end_time)
            time_till_end = self._end_time - now
            if time_till_end <= TimeSpan.ZERO:
                return False
        self._tracker.setup_timed_aspiration(self._aspiration, from_load=True)
        self.send_timed_aspiration_to_client(Sims_pb2.TimedAspirationUpdate.ADD)
        if self._end_time:
            self._end_alarm_handle = alarms.add_alarm(self, time_till_end, self._aspiration_timed_out, cross_zone=True)
            time_till_warning = time_till_end - create_time_span(days=1)
            if time_till_warning > TimeSpan.ZERO:
                self._warning_alarm_handle = alarms.add_alarm(self, time_till_warning, self._give_aspiration_warning, cross_zone=True)
        return True

    def schedule(self):
        now = services.time_service().sim_now
        if self._aspiration.duration is not None:
            duration = self._aspiration.duration()
            if isinstance(duration, WeeklySchedule):
                (duration, _) = duration.time_until_next_scheduled_event(now, schedule_immediate=False)
            warning_time = create_time_span(days=1)
            if duration > warning_time:
                warning_duration = duration - warning_time
                self._warning_alarm_handle = alarms.add_alarm(self, warning_duration, self._give_aspiration_warning, cross_zone=True)
            self._end_time = now + duration
            self._end_alarm_handle = alarms.add_alarm(self, duration, self._aspiration_timed_out, cross_zone=True)
        self._tracker.setup_timed_aspiration(self._aspiration)
        self.send_timed_aspiration_to_client(Sims_pb2.TimedAspirationUpdate.ADD)

    def complete(self, **kwargs):
        self._aspiration.apply_reward_trait(self._tracker.owner_sim_info)
        self._aspiration.apply_on_complete_loot_actions(self._tracker.owner_sim_info)
        self._tracker.deactivate_timed_aspiration(self._aspiration, **kwargs)

    def _aspiration_timed_out(self, _):
        self._aspiration.apply_on_failure_loot_actions(self._tracker.owner_sim_info)
        self._tracker.deactivate_timed_aspiration(self._aspiration)

    def _give_aspiration_warning(self, _):
        if self._aspiration.warning_buff:
            self._tracker.owner_sim_info.add_buff(self._aspiration.warning_buff.buff_type, buff_reason=self._aspiration.warning_buff.buff_reason)
        self._warning_alarm_handle.cancel()
        self._warning_alarm_handle = None

    def send_timed_aspiration_to_client(self, update_type):
        if services.current_zone().is_zone_shutting_down:
            return
        owner = self._tracker.owner_sim_info
        msg = Sims_pb2.TimedAspirationUpdate()
        msg.update_type = update_type
        msg.sim_id = owner.id
        msg.timed_aspiration_id = self._aspiration.guid64
        if self._aspiration.reward_trait is not None:
            msg.reward_trait_id = self._aspiration.reward_trait.guid64
        if self.end_time is not None and (update_type == Sims_pb2.TimedAspirationUpdate.ADD or update_type == Sims_pb2.TimedAspirationUpdate.OBJECTIVE_UPDATE):
            msg.timed_aspiration_end_time = self._end_time.absolute_ticks()
        msg.timed_aspiration_type = self._aspiration.timed_aspiration_type
        timed_aspiration_objectives = self._tracker.get_objectives(self._aspiration)
        for objective in timed_aspiration_objectives:
            msg.objectives.append(int(objective.guid64))
        distributor = Distributor.instance()
        distributor.add_op(owner, GenericProtocolBufferOp(Operation.TIMED_ASPIRATIONS_UPDATE, msg))

class TaskDataOrgInfo:

    def __init__(self, org_id=None, task=None, completed=None, end_time=None):
        self.org_id = org_id
        self.task = task
        self.completed = completed
        self.end_time = end_time

class AspirationOrganizationTaskData(TimedAspirationData):

    def __init__(self, *args, org_id=None, **kwargs):
        self._org_id = org_id
        super().__init__(*args, **kwargs)

    def update_org_id(self, org_id):
        self._org_id = org_id

    def load(self, msg):
        org_id = self._tracker.owner_sim_info.organization_tracker.get_key_org(self._aspiration)
        self.update_org_id(org_id)
        loaded = super().load(msg)
        return loaded

    def load_alarm_data(self, msg):
        now = services.time_service().sim_now
        self._end_time = DateAndTime(msg.end_time)
        time_till_end = self._end_time - now
        if time_till_end <= TimeSpan.ZERO:
            return False
        self._end_alarm_handle = alarms.add_alarm(self, time_till_end, self._aspiration_timed_out, cross_zone=True)
        warning_time = create_time_span(days=1)
        if time_till_end > warning_time:
            time_till_warning = time_till_end - create_time_span(days=1)
            if time_till_warning > TimeSpan.ZERO:
                self._warning_alarm_handle = alarms.add_alarm(self, time_till_warning, self._give_aspiration_warning, cross_zone=True)
        return True

    def clear(self, from_complete=False, **kwargs):
        self._tracker.deactivate_aspiration(self._aspiration)
        if not from_complete:
            if self._end_alarm_handle is not None:
                self._end_alarm_handle.cancel()
                self._end_alarm_handle = None
        if not from_complete:
            if self._warning_alarm_handle is not None:
                self._warning_alarm_handle.cancel()
                self._warning_alarm_handle = None

    def complete(self):
        super().complete(from_complete=True)
        task_data_org_info = TaskDataOrgInfo(task=self._aspiration, org_id=self._org_id, completed=True, end_time=self.end_time)
        self._tracker.owner_sim_info.organization_tracker.update_organization_task(task_data_org_info)

    def _aspiration_timed_out(self, _):
        self._aspiration.apply_on_failure_loot_actions(self._tracker.owner_sim_info)
        if self._tracker.aspiration_in_timed_aspirations(self._aspiration):
            self._tracker.deactivate_timed_aspiration(self._aspiration)
        if self._end_alarm_handle is not None:
            self._end_alarm_handle.cancel()
            self._end_alarm_handle = None
        self._end_time = None
        task_data_org_info = TaskDataOrgInfo(task=self._aspiration, org_id=self._org_id)
        self._tracker.owner_sim_info.organization_tracker.update_organization_task(task_data_org_info, timed_out=True)

    def send_timed_aspiration_to_client(self, update_type):
        pass

