# Decompiled with unpyc3
from __future__ import annotations
import distributor.ops
import enum
import services
import sims4
from distributor.rollback import ProtocolBufferRollback
from distributor.system import Distributor
from event_testing.resolver import SingleSimResolver
from event_testing.test_events import TestEvent
from persistence_error_types import ErrorCodes
from protocolbuffers import GameplaySaveData_pb2
from sims4.resources import Types
from sims4.service_manager import Service
from sims4.tuning.dynamic_enum import DynamicEnumLocked
from sims4.tuning.tunable import TunableReference, Tunable, TunableTuple, TunableVariant, TunableEnumEntry, TunableMapping, TunableRange
from sims4.tuning.tunable_base import ExportModes
from sims4.utils import classproperty
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from server.client import Client
    from typing import *
logger = sims4.log.Logger('Live Events', default_owner='asantos')

class LiveEventName(DynamicEnumLocked):
    DEFAULT = 0

class LiveEventState(enum.Int):
    COMPLETED = 0
    ACTIVE = 1

class LiveEventType(enum.Int):
    AB_TEST = 0
    LIVE_FESTIVAL = 1
    SCENARIO = 2

class TunableRealWorldDateAndTime(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(year=TunableRange(description="""
                Year
                """, tunable_type=int, default=2021, minimum=2014), month=TunableRange(description="""
                Month
                """, tunable_type=int, default=1, minimum=1, maximum=12), day=TunableRange(description="""
                Day
                """, tunable_type=int, default=1, minimum=1, maximum=31), hour=TunableRange(description="""
                Hour (24-hour)
                """, tunable_type=int, default=0, minimum=0, maximum=23), minute=TunableRange(description="""
                Minute
                """, tunable_type=int, default=0, minimum=0, maximum=59), export_class_name='TunableDateTuple', **kwargs)

class LiveEventService(Service):
    ACTION_TYPE_DRAMA_NODE = 0
    LIVE_EVENTS = TunableMapping(description="""
        A list of all of the live events that we want to add functionality for.
        """, key_type=TunableEnumEntry(description="""
            The name of this live event, as defined by the PMs in the UM message.
            """, tunable_type=LiveEventName, default=LiveEventName.DEFAULT, invalid_enums=(LiveEventName.DEFAULT,)), value_type=TunableTuple(action=TunableVariant(description="""
                A gameplay action that runs when the event occurs.
                """, start_drama_node=TunableTuple(description="""
                    If this event is active, we will schedule a drama node.
                    """, drama_node=TunableReference(description="""
                        The drama node to schedule when the player is in this live event.
                        This could be a Dialog drama node to trigger a dialog after a certain amount of time.
                        """, manager=services.get_instance_manager(sims4.resources.Types.DRAMA_NODE)), locked_args={'action_type': ACTION_TYPE_DRAMA_NODE}), locked_args={'None': None}, default='None'), event_content=TunableVariant(description="""
                If enabled, specifies data related to the event that will be
                exported to client/UI.
                """, scenario=TunableReference(description="""
                    This option enables or disables a tuned scenario via the
                    live event.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('Scenario',)), locked_args={'None': None}, default='None', export_modes=ExportModes.ClientBinary), timing_data=TunableVariant(description="""
                Data about when the event should occur.
                """, tuned_start_and_end=TunableTuple(description="""
                    This option allows a fixed start and end time to be tuned.
                    """, start_date_and_time=TunableRealWorldDateAndTime(display_name='Start Date (UTC)'), end_date_and_time=TunableRealWorldDateAndTime(display_name='End Date (UTC)'), export_class_name='TunableStartAndEndDate'), locked_args={'None': None}, default='None', export_modes=ExportModes.ClientBinary), event_type=TunableEnumEntry(description="""
                The type of live event this is.
                """, tunable_type=LiveEventType, default=LiveEventType.AB_TEST), is_unique=Tunable(description="""
                If this event is unique, there can only be 1 event of this type active at a time.
                """, tunable_type=bool, default=False), export_class_name='TunableLiveEventData', export_modes=ExportModes.ServerXML), tuple_name='TunableLiveEventDataMap')

    def __init__(self):
        self._live_events = {}
        self._awaiting_live_event_data = True
        self._player_experience_level = 0

    @classproperty
    def save_error_code(cls):
        return ErrorCodes.SERVICE_SAVE_FAILED_LIVE_EVENT_SERVICE

    @property
    def player_experience_level(self) -> 'int':
        return self._player_experience_level

    @player_experience_level.setter
    def player_experience_level(self, value:'int') -> 'None':
        self._player_experience_level = value

    def save(self, object_list=None, zone_data=None, open_street_data=None, save_slot_data=None):
        service_data = GameplaySaveData_pb2.PersistableLiveEventService()
        for live_event in self._live_events:
            with ProtocolBufferRollback(service_data.live_event_data) as live_event_data:
                live_event_data.event_id = live_event
                live_event_data.state = self._live_events[live_event]
        save_slot_data.gameplay_data.live_event_service = service_data

    def load(self, zone_data=None):
        save_slot_data_msg = services.get_persistence_service().get_save_slot_proto_buff()
        if save_slot_data_msg.gameplay_data.HasField('ab_test_service'):
            service_data = save_slot_data_msg.gameplay_data.ab_test_service
            for ab_test in service_data.ab_test_data:
                if str(ab_test.name) in LiveEventName:
                    self._live_events[LiveEventName[str(ab_test.name)]] = ab_test.state
        if not save_slot_data_msg.gameplay_data.HasField('live_event_service'):
            return
        service_data = save_slot_data_msg.gameplay_data.live_event_service
        for live_event in service_data.live_event_data:
            self._live_events[live_event.event_id] = live_event.state

    def on_client_connect(self, client:'Client') -> 'None':
        op = distributor.ops.RequestDaysPlayed()
        Distributor.instance().add_op_with_no_owner(op)

    def on_all_households_and_sim_infos_loaded(self, client:'Client') -> 'None':
        if not self.is_live_event_data_available():
            op = distributor.ops.RequestLiveEvents()
            Distributor.instance().add_op_with_no_owner(op)

    def process_incoming_live_events(self, live_event_list):
        live_event_iter = iter(live_event_list)
        for live_event_string in live_event_iter:
            (live_event_name_str, live_event_state) = live_event_string.split(',')
            live_event_name_key = LiveEventName[live_event_name_str] if live_event_name_str in LiveEventName else None
            if live_event_name_key is None:
                logger.error('{} is not a valid name for a Live Event.', live_event_name_str, owner='asantos')
            elif int(live_event_state) == LiveEventState.ACTIVE and live_event_name_key not in self._live_events:
                self.activate_live_event(live_event_name_key)
            elif int(live_event_state) == LiveEventState.COMPLETED:
                self._live_events[live_event_name_key] = LiveEventState.COMPLETED
        self._awaiting_live_event_data = False
        event_manager = services.get_event_manager()
        event_manager.process_event(TestEvent.LiveEventStatesProcessed)

    def is_live_event_data_available(self):
        return not self._awaiting_live_event_data

    @staticmethod
    def process_live_event(live_event_name_key):
        live_event = LiveEventService.LIVE_EVENTS[live_event_name_key]
        if live_event and live_event.action is not None and live_event.action.action_type == LiveEventService.ACTION_TYPE_DRAMA_NODE:
            resolver = SingleSimResolver(services.active_sim_info())
            services.drama_scheduler_service().schedule_node(live_event.action.drama_node, resolver)

    @staticmethod
    def get_event_type_and_unique(live_event_name_key):
        if live_event_name_key in LiveEventService.LIVE_EVENTS:
            live_event = LiveEventService.LIVE_EVENTS[live_event_name_key]
            return (live_event.event_type, live_event.is_unique)
        return (None, None)

    def activate_live_event(self, live_event_name_key):
        (event_type, is_unique) = self.get_event_type_and_unique(live_event_name_key)
        active_unique_event = self.get_current_unique_live_event_of_type(event_type)
        if is_unique and active_unique_event is not None:
            logger.error('Trying to run unique live event {} of type {}, but event {} is already running.', live_event_name_key.name, LiveEventType(event_type).name, active_unique_event, owner='asantos')
        else:
            self._live_events[live_event_name_key] = LiveEventState.ACTIVE
            self.process_live_event(live_event_name_key)

    def get_live_event_state(self, live_event_name_key):
        return self._live_events.get(live_event_name_key)

    def set_live_event_state(self, live_event_name_key, state):
        self._live_events[live_event_name_key] = state

    def get_current_unique_live_event_of_type(self, event_type):
        for (live_event_name_key, state) in self._live_events.items():
            if state == LiveEventState.ACTIVE:
                live_event = LiveEventService.LIVE_EVENTS[live_event_name_key]
                if live_event and live_event.is_unique and live_event.event_type == event_type:
                    return live_event_name_key

    @staticmethod
    def verify_live_event_tuning():
        for (live_event_name_key, live_event_data) in LiveEventService.LIVE_EVENTS.items():
            action = live_event_data.action
            if action is None:
                continue
            if action.action_type == LiveEventService.ACTION_TYPE_DRAMA_NODE and hasattr(action.drama_node, 'live_event_telemetry_name'):
                if action.drama_node.live_event_telemetry_name is None:
                    logger.error("Live event {} has a drama node that hasn't tuned the field live_event_telemetry_name. Please set it to be the event name.", live_event_name_key.name, owner='asantos')
                elif action.drama_node.live_event_telemetry_name != live_event_name_key:
                    logger.error('Live event {} has a drama node with the field live_event_telemetry_name different from the event name. Please make both the same.', live_event_name_key.name, owner='asantos')

