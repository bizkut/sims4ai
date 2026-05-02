# Decompiled with unpyc3
from date_and_time import TimeSpan
from distributor.shared_messages import build_icon_info_msg, IconInfoData
from drama_scheduler.drama_node import BaseDramaNode, DramaNodeParticipantOption, DramaNodeUiDisplayType, SenderSimInfoType, DramaNodeRunOutcome
from drama_scheduler.drama_node_types import DramaNodeType
from event_testing.resolver import SingleSimResolver
from event_testing.test_events import TestEvent
from event_testing.tests import TunableTestSet
from sims4.tuning.instances import lock_instance_tunables
from sims4.tuning.tunable import OptionalTunable, Tunable, TunableEnumEntry, TunableSet
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import classproperty
from tunable_time import TunableTimeSpan, TunableTimeOfDay, date_and_time_from_days_hours_minutes
from types import SimpleNamespace
import services
import sims4
logger = sims4.log.Logger('CalendarEventDramaNode', default_owner='nabaker')

class CalendarEventDramaNode(BaseDramaNode):
    INSTANCE_TUNABLES = {'advance_notice_time': OptionalTunable(description="""
            If enabled, a calender alarm will be triggered at the specified time
            prior to the event.
            """, tunable=TunableTimeSpan(description="""
                The amount of time between the alert and the start of the event.
                """, default_minutes=0, default_hours=0, default_days=0)), 'sim_of_interest_tests': TunableTestSet(description="""
            Tests used to determine which active household sims this event
            involves.  Any sim in the active household that passes the test 
            will be indicated as participating in the calendar.  If no household sims
            Are participating, event won't be on calendar.
            """), 'events_of_interest': TunableSet(description="""
            When any of these events fire, the sims of interest will be updated, and the event added/removed
            from the calendar as appropriate
            """, tunable=TunableEnumEntry(tunable_type=TestEvent, default=TestEvent.Invalid)), '_simless': Tunable(description="""
            If True, the drama node will behave simlessly and won't need (or use) the receiver sim.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.PARTICIPANT), 'calendar_start_time_override': OptionalTunable(description="""
            If enabled, this will be the time of day shown in the calendar as the start time instead
            of the scheduled time.
            """, tunable=TunableTimeOfDay(description="""
                The time this event will display as the start time in the calendar.
                """)), 'calendar_end_time_override': OptionalTunable(description="""
            If enabled, this will be the time of day shown in the calendar as the end time instead
            of the time calculated from the start time.
            """, tunable=TunableTimeOfDay(description="""
                The time of day to display as the end time for this event in the calendar.
                """))}

    @classproperty
    def simless(cls):
        return cls._simless

    @classproperty
    def drama_node_type(cls):
        return DramaNodeType.CALENDAR

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._sims_of_interest = None

    def create_calendar_alert(self):
        calendar_alert = super().create_calendar_alert()
        if self.ui_display_data:
            build_icon_info_msg(IconInfoData(icon_resource=self.ui_display_data.icon), self.ui_display_data.name, calendar_alert.calendar_icon)
        calendar_alert.show_go_to_button = True
        return calendar_alert

    def get_calendar_start_time(self):
        if self.calendar_start_time_override is not None:
            days = self.selected_time.week()*7 + self.selected_time.day()
            return date_and_time_from_days_hours_minutes(days, self.calendar_start_time_override.hour(), self.calendar_start_time_override.minute())
        return super().get_calendar_start_time()

    def get_calendar_end_time(self):
        if self.calendar_end_time_override is not None:
            days = self.selected_time.week()*7 + self.selected_time.day()
            return date_and_time_from_days_hours_minutes(days, self.calendar_end_time_override.hour(), self.calendar_end_time_override.minute())
        return super().get_calendar_end_time()

    def load(self, drama_node_proto, schedule_alarm=True):
        success = super().load(drama_node_proto, schedule_alarm=schedule_alarm)
        if success and self.ui_display_type != DramaNodeUiDisplayType.NO_UI:
            self._begin_calendar_updates()
        return success

    def schedule(self, resolver, specific_time=None, time_modifier=TimeSpan.ZERO, **kwargs):
        success = super().schedule(resolver, specific_time=specific_time, time_modifier=time_modifier, **kwargs)
        if success and self.ui_display_type != DramaNodeUiDisplayType.NO_UI:
            self._begin_calendar_updates()
        return success

    def _run(self):
        return DramaNodeRunOutcome.SUCCESS_NODE_COMPLETE

    def _begin_calendar_updates(self):
        self._update_sims_of_interest()
        if self._sims_of_interest:
            services.calendar_service().mark_on_calendar(self, None if not self.advance_notice_time else self.advance_notice_time())
        services.get_event_manager().register(self, self.events_of_interest)

    def cleanup(self, from_service_stop=False):
        if not from_service_stop:
            if self._sims_of_interest:
                services.calendar_service().remove_on_calendar(self.uid)
            services.get_event_manager().unregister(self, self.events_of_interest)
        super().cleanup(from_service_stop=from_service_stop)

    def handle_event(self, sim_info, event, resolver):
        if event in self.events_of_interest and (sim_info.is_selectable or sim_info in self._sims_of_interest):
            calendar_service = services.calendar_service()
            if not self._sims_of_interest:
                if self._update_sims_of_interest():
                    services.calendar_service().mark_on_calendar(self, None if not self.advance_notice_time else self.advance_notice_time())
            elif self._update_sims_of_interest():
                if self._sims_of_interest:
                    calendar_service.update_on_calendar(self)
                else:
                    calendar_service.remove_on_calendar(self.uid)

    def get_calendar_sims(self):
        if self._sims_of_interest is None:
            self._update_sims_of_interest()
        return self._sims_of_interest

    def _update_sims_of_interest(self):
        old_sims_of_interest = self._sims_of_interest
        self._sims_of_interest = set()
        for sim_info in services.active_household():
            if self.sim_of_interest_tests.run_tests(SingleSimResolver(sim_info)):
                self._sims_of_interest.add(sim_info)
        return self._sims_of_interest != old_sims_of_interest

lock_instance_tunables(CalendarEventDramaNode, override_picked_sim_info_resolver=False, picked_sim_info=SimpleNamespace(type=DramaNodeParticipantOption.DRAMA_PARTICIPANT_OPTION_NONE), sender_sim_info=SimpleNamespace(type=DramaNodeParticipantOption.DRAMA_PARTICIPANT_OPTION_NONE), sender_sim_info_type=SenderSimInfoType.UNINSTANCED_ONLY)
