# Decompiled with unpyc3
from __future__ import annotations
import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from protocolbuffers.GameplaySaveData_pb2 import ZoneDirectorData
    from sims4 import PropertyStreamWriter, PropertyStreamReader
    from objects.game_object import GameObject
from _weakrefset import WeakSet
from date_and_time import TimeSpan
from event_testing.resolver import SingleObjectResolver
from objects.components import situation_scheduler_component
from objects.components.types import SITUATION_SCHEDULER_COMPONENT, STORED_SIM_INFO_COMPONENT
from scheduler import SituationWeeklyScheduleVariant, WeightedSituationsWeeklySchedule, WeeklySchedule, AlarmData
from sims4.tuning.tunable import TunableMapping, TunableTuple, Tunable, OptionalTunable, TunableRange, TunableList
from sims4.tuning.tunable_base import GroupNames
from situations.situation_shifts import SituationShifts
from tag import TunableTag
import services
import sims4.log
logger = sims4.log.Logger('ObjectBasedSituationZoneDirector', default_owner='hbabaran')

class ObjectBasedSituationData:
    __slots__ = ('situation_schedule', 'schedule_immediate', 'consider_off_lot_objects')

    def __init__(self, situation_schedule=None, schedule_immediate=False, consider_off_lot_objects=True):
        self.situation_schedule = situation_schedule
        self.schedule_immediate = schedule_immediate
        self.consider_off_lot_objects = consider_off_lot_objects

@dataclass
class ObjectSituationShifts:
    situation_shifts = None
    __annotations__['situation_shifts'] = 'SituationShifts'
    schedule_immediate = False
    __annotations__['schedule_immediate'] = 'bool'
    consider_off_lot_objects = True
    __annotations__['consider_off_lot_objects'] = 'bool'
    affected_object_cap = sys.maxsize
    __annotations__['affected_object_cap'] = 'int'
    include_container_tag_list = None
    __annotations__['include_container_tag_list'] = 'list'

class ObjectBasedSituationZoneDirectorMixin:
    INSTANCE_TUNABLES = {'object_situation_shifts': OptionalTunable(description="""
            Enables modern object situation shifts, and ignores deprecated Object Based Situation Schedule.
            
            This is a zone-director-based schedule for situations associated with an object tag. The situations 
            specified in this schedule will occur IF: 
                - The tagged object exists in the area (lot or open street), AND
                - one of the following is true:
                    > \"Use Object Situation Scheduler Component\" is unchecked
                    > the object does not have its own Situations Scheduler Component, 
                    > The object's Situations Scheduler Component does not have its own Object Situation Shifts 
                      (Object Based Situation Schedules are deprecated)
                    > In the object's Situations Scheduler Component, \"Tests\" evaluates to False
            """, tunable=TunableTuple(description='\n                ', object_situations=TunableMapping(description="""
                    This is a zone-director-based schedule for situations associated with an object tag. The situations 
                    specified in this schedule will occur IF: 
                        - The tagged object exists in the area (lot or open street), AND
                        - one of the following is true:
                            > \"Use Object Situation Scheduler Component\" is unchecked
                            > the object does not have its own Situations Scheduler Component, 
                            > The object's Situations Scheduler Component does not have its own Object Situation Shifts
                              (Object Based Situation Schedules are deprecated)
                            > In the object's Situations Scheduler Component, \"Tests\" evaluates to False
                    """, key_name='object_tag', key_type=TunableTag(description="""
                        An object tag. If the object exist on the zone lot, situations
                        will be scheduled.
                        """, filter_prefixes=('func',)), value_name='shift_data', value_type=TunableTuple(description="""
                        This is a zone-director-based schedule for situations associated with an object tag. The situations 
                        specified in this schedule will occur IF: 
                            - The tagged object exists in the area (lot or open street), AND
                            - one of the following is true:
                                > \"Use Object Situation Scheduler Component\" is unchecked
                                > the object does not have its own Situations Scheduler Component, 
                                > The object's Situations Scheduler Component does not have its own Object Situation Shifts
                                  (Object Based Situation Schedules are deprecated)
                                > In the object's Situations Scheduler Component, \"Tests\" evaluates to False
                        """, schedule_immediate=Tunable(description="""
                            This controls the behavior of the scheduler if the current time
                            happens to fall within a scheduled entry. If this is True, 
                            start_missed_situations will trigger immediately for that entry.
                            If False, the shift will start at its next scheduled entry.
                            """, tunable_type=bool, default=True), consider_off_lot_objects=Tunable(description="""
                            If checked, these situations are scheduled for all instances of the object in both the active lot 
                            and the open street. If unchecked, these situations are only scheduled for objects within the active 
                            lot.
                            """, tunable_type=bool, default=True), affected_object_cap=TunableRange(description="""
                            Specify the maximum number of objects on the zone lot that 
                            can schedule the situations.
                            """, tunable_type=int, minimum=1, default=1), include_objects_within_object_inventories=OptionalTunable(description="""
                            If enabled, provide one or more Container Object Tags (e.g. func_Crypt). 
                            Objects with any of the Container Object Tags will allow the zone director to include the 
                            container object's inventory in its search for objects that can start situations.
                            
                            Staffed Object Situations based on inventoried objects will have the spawned sims 
                            walk up to the container object instead. 
                            """, tunable=TunableList(description="""
                                A list of Container Object Tags. 
                                """, tunable=TunableTag(description="""
                                    An object tag. If an object has this tag, and it has an inventory, the zone director
                                    can schedule object situations based on objects INSIDE this object's inventory.
                                    
                                    Staffed Object Situations based on inventoried objects will have the spawned sims 
                                    walk up to the container object instead.  
                                    """, filter_prefixes=('func',)))), **SituationShifts.FACTORY_TUNABLES))), tuning_group=GroupNames.SITUATION), 'use_object_situation_scheduler_component': Tunable(description="""
            If this is checked, objects that have their own Situation Scheduler Component enabling Object Situation 
            Shifts with Tests not False will override the schedule defined here with their own.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SITUATION), 'object_based_situations_schedule': TunableMapping(description="""
            DEPRECATED: Use Object Situation Shifts instead! 
            If Object Situation Shifts are enabled, this schedule is IGNORED! 
            
            A zone-director based schedule with an object tag. This schedule is matched to a specific object tag.
                > If the tagged object doesn't exist on the lot, this schedule is ignored. 
                > If the tagged object exists on the zone lot and has its own Situations Scheduler Component AND 
                  \"Use Object Provided Situation Schedule\" is checked, and the component's Tests do not evaluate to 
                   False, this schedule is ignored. 
                > If the tagged object exists on the zone lot, and either does not have its own Situations Scheduler 
                  Component OR \"Use Object Provided Situation Schedule\" is NOT checked, this schedule is used to spawn 
                  situations.
            """, deprecated=True, key_type=TunableTag(description="""
                An object tag. If the object exist on the zone lot, situations
                will be scheduled.
                """, filter_prefixes=('func',)), value_type=TunableTuple(description="""
                Data associated with situations schedule.
                """, situation_schedule=SituationWeeklyScheduleVariant(description="""
                    The schedule to trigger the different situations.
                    """, pack_safe=True, affected_object_cap=True), schedule_immediate=Tunable(description="""
                    This controls the behavior of scheduler if the current time
                    happens to fall within a schedule entry. If this is True, 
                    a start_callback will trigger immediately for that entry.
                    If False, the next start_callback will occur on the next entry.
                    """, tunable_type=bool, default=False), consider_off_lot_objects=Tunable(description="""
                    If True, consider all objects in lot and the open street for
                    this object situation. If False, only consider objects on
                    the active lot.
                    """, tunable_type=bool, default=True))), 'use_object_provided_situations_schedule': Tunable(description="""
            DEPRECATED: Use Object Situation Shifts instead!
            
            If checked, objects on the lot and supplement or replace elements of
            Object Based Situations Schedule.
            """, deprecated=True, tunable_type=bool, default=True)}

    def __init__(self, *args, **kwargs) -> 'None':
        super().__init__(*args, **kwargs)
        self.affected_objects_map = {}
        self._object_weekly_schedule = {}
        self._object_situation_shifts = {}

    def on_startup(self) -> 'None':
        super().on_startup()
        self.wait_for_venue()

    def wait_for_venue(self) -> 'None':
        venue_game_service = services.venue_game_service()
        if venue_game_service is None:
            self._on_venue_loaded()
        elif venue_game_service.sub_venue_loading:
            venue_game_service.on_sub_venue_finished_loading_callbacks.register(self.wait_for_venue)
        else:
            if self.wait_for_venue in venue_game_service.on_sub_venue_finished_loading_callbacks:
                venue_game_service.on_sub_venue_finished_loading_callbacks.unregister(self.wait_for_venue)
            self._on_venue_loaded()

    def _on_venue_loaded(self) -> 'None':
        self._update_object_based_situations_schedule()
        self._start_object_based_situations_schedule()

    def on_exit_buildbuy(self) -> 'None':
        super().on_exit_buildbuy()
        self._on_venue_loaded()

    def on_shutdown(self) -> 'None':
        self._clear_object_situation_shifts()
        super().on_shutdown()

    def _start_object_based_situations_schedule(self) -> 'None':
        self._cleanup_shifts()
        self._setup_affected_objects_for_weekly_schedule()
        self._start_modern_object_situations()

    def _save_custom_zone_director(self, zone_director_proto:'ZoneDirectorData', writer:'PropertyStreamWriter') -> 'None':
        zone_director_proto.ClearField('object_situations')
        for (object_tag, object_situation_shifts) in self._object_situation_shifts.items():
            object_situation_shifts.situation_shifts.save_object_situation_shifts(zone_director_proto, object_tag)
        super()._save_custom_zone_director(zone_director_proto, writer)

    def _load_custom_zone_director(self, zone_director_proto:'ZoneDirectorData', reader:'PropertyStreamReader') -> 'None':
        for (object_tag, object_situation_shifts) in self._object_situation_shifts.items():
            object_situation_shifts.situation_shifts.load_object_situation_shifts(zone_director_proto, object_tag)
        super()._load_custom_zone_director(zone_director_proto, reader)

    def _start_modern_object_situations(self) -> 'None':
        for object_situation_shifts in self._object_situation_shifts.values():
            object_situation_shifts.situation_shifts.on_startup()
            object_situation_shifts.situation_shifts.create_situations_during_zone_spin_up()
            if object_situation_shifts.schedule_immediate:
                object_situation_shifts.situation_shifts.start_missed_shifts()

    def _update_object_based_situations_schedule(self) -> 'None':
        self._clear_object_situation_shifts()
        self._object_weekly_schedule.clear()
        if self.object_situation_shifts:
            self._update_object_situation_shifts_schedule()
        self._update_object_weekly_schedule()

    def _update_object_situation_shifts_schedule(self) -> 'None':
        modern_object_based_situations_schedule = {}
        for (object_tag, shift_data) in self.object_situation_shifts.object_situations.items():
            modern_object_based_situations_schedule[object_tag] = shift_data
        if self.use_object_situation_scheduler_component:
            object_manager = services.object_manager()
            for obj in object_manager.get_valid_objects_gen():
                obj_scheduler_component = obj.get_component(SITUATION_SCHEDULER_COMPONENT)
                if not obj_scheduler_component is None:
                    if obj_scheduler_component.object_situation_shifts is None:
                        continue
                    component_shifts_data = obj_scheduler_component.object_situation_shifts
                    resolver = SingleObjectResolver(obj)
                    if not component_shifts_data.tests is None:
                        if not component_shifts_data.tests.run_tests(resolver):
                            continue
                        modern_object_based_situations_schedule[component_shifts_data.object_tag] = component_shifts_data
        for (object_tag, modern_object_schedule) in modern_object_based_situations_schedule.items():
            shift_data = {}
            for key in SituationShifts.FACTORY_TUNABLES:
                shift_data[key] = getattr(modern_object_schedule, key)
            self._object_situation_shifts[object_tag] = ObjectSituationShifts(situation_shifts=SituationShifts(**shift_data), schedule_immediate=modern_object_schedule.schedule_immediate, consider_off_lot_objects=modern_object_schedule.consider_off_lot_objects, affected_object_cap=modern_object_schedule.affected_object_cap, include_container_tag_list=modern_object_schedule.include_objects_within_object_inventories)
        self._setup_object_situation_shifts()

    def _update_object_weekly_schedule(self) -> 'None':
        for (object_tag, data) in self.object_based_situations_schedule.items():
            if object_tag not in self._object_situation_shifts.keys():
                self._object_weekly_schedule[object_tag] = data
        if not self.use_object_provided_situations_schedule:
            return
        object_manager = services.object_manager()
        for obj in object_manager.get_valid_objects_gen():
            obj_situation_scheduler_component = obj.get_component(SITUATION_SCHEDULER_COMPONENT)
            if not obj_situation_scheduler_component is None:
                if obj_situation_scheduler_component.can_remove_weekly_component:
                    continue
                data = obj_situation_scheduler_component.object_based_situations_schedule
                if data.tag in self._object_situation_shifts.keys():
                    continue
                resolver = SingleObjectResolver(obj)
                if not data.tests is None:
                    if not data.tests.run_tests(resolver):
                        continue
                    self._object_weekly_schedule[data.tag] = ObjectBasedSituationData(data.situation_schedule, data.schedule_immediate, data.consider_off_lot_objects)

    def _cleanup_shifts(self) -> 'None':
        self._setup_object_situation_shifts()
        self._cleanup_affected_objects_for_weekly_schedule()

    def _setup_object_situation_shifts(self) -> 'None':
        object_manager = services.object_manager()
        tags_to_del = []
        for (object_tag, shift_data) in self._object_situation_shifts.items():
            tagged_objects = {obj: obj for obj in object_manager.get_objects_with_tag_gen(object_tag) if shift_data.consider_off_lot_objects or obj.is_on_active_lot()}
            if shift_data.include_container_tag_list:
                container_objects = set()
                for container_object_tag in shift_data.include_container_tag_list:
                    container_objects |= {obj for obj in object_manager.get_objects_with_tag_gen(container_object_tag) if shift_data.consider_off_lot_objects or obj.is_on_active_lot()}
                for container in container_objects:
                    if container.inventory_component:
                        tagged_objects.update({obj: container for obj in container.inventory_component if object_tag in obj.get_tags()})
            if not tagged_objects:
                tags_to_del.append(object_tag)
            else:
                num_affected_objects = min(len(tagged_objects), shift_data.affected_object_cap)
                shift_data.situation_shifts.add_affected_object_count(num_affected_objects)
                object_parameters = []
                for (obj, container) in tagged_objects.items():
                    object_parameters.append({'obj': container, 'sim_from_object': obj.get_stored_sim_info()})
                shift_data.situation_shifts.add_object_parameters(object_parameters)
        for object_tag in tags_to_del:
            self._object_situation_shifts[object_tag].situation_shifts.on_shutdown()
            del self._object_situation_shifts[object_tag]

    def _clear_object_situation_shifts(self) -> 'None':
        for object_situation_shifts in self._object_situation_shifts.values():
            object_situation_shifts.situation_shifts.on_shutdown()
        self._object_situation_shifts.clear()

    @staticmethod
    def _cleanup_object_weekly_schedule(obj:'GameObject') -> 'None':
        obj_situation_scheduler_component = obj.get_component(SITUATION_SCHEDULER_COMPONENT)
        if obj_situation_scheduler_component is None:
            return
        if obj_situation_scheduler_component.can_remove_weekly_component:
            obj.remove_component(SITUATION_SCHEDULER_COMPONENT)
        else:
            obj_situation_scheduler_component.destroy_weekly_scheduler_and_situations()

    def _cleanup_affected_objects_for_weekly_schedule(self) -> 'None':
        object_tags = self._object_weekly_schedule.keys()
        if len(object_tags) == 0:
            return
        object_manager = services.object_manager()
        for obj in object_manager.get_valid_objects_gen():
            if not obj.has_any_tag(object_tags):
                self._cleanup_object_weekly_schedule(obj)

    def _setup_affected_objects_for_weekly_schedule(self) -> 'None':
        object_manager = services.object_manager()
        for (object_tag, data) in self._object_weekly_schedule.items():
            tagged_objects = []
            if data.consider_off_lot_objects:
                tagged_objects = list(object_manager.get_objects_with_tag_gen(object_tag))
            else:
                tagged_objects = [obj for obj in object_manager.get_objects_with_tag_gen(object_tag) if obj.is_on_active_lot()]
            if not tagged_objects:
                continue
            object_cap = self._get_current_affected_object_cap_for_weekly_schedule(data.situation_schedule)
            if object_tag not in self.affected_objects_map:
                self.affected_objects_map[object_tag] = WeakSet()
            affected_objects = self.affected_objects_map[object_tag]
            while len(affected_objects) < object_cap and tagged_objects:
                obj_to_add = tagged_objects.pop()
                if obj_to_add in affected_objects:
                    continue
                scheduler = data.situation_schedule(start_callback=self._start_weekly_situations, schedule_immediate=data.schedule_immediate, extra_data=obj_to_add)
                if obj_to_add.has_component(SITUATION_SCHEDULER_COMPONENT):
                    obj_to_add.set_weekly_situation_scheduler(scheduler)
                else:
                    obj_to_add.add_dynamic_component(SITUATION_SCHEDULER_COMPONENT, scheduler=scheduler)
                affected_objects.add(obj_to_add)
            while len(affected_objects) > object_cap and affected_objects:
                obj_to_remove = affected_objects.pop()
                self._cleanup_object_weekly_schedule(obj_to_remove)

    def _start_weekly_situations(self, scheduler:'WeeklySchedule', alarm_data:'AlarmData', obj:'GameObject') -> 'None':
        self._setup_affected_objects_for_weekly_schedule()
        if not scheduler.extra_data.has_component(SITUATION_SCHEDULER_COMPONENT):
            return
        if hasattr(alarm_data.entry, 'weighted_situations'):
            resolver = SingleObjectResolver(obj)
            (situation, params) = WeightedSituationsWeeklySchedule.get_situation_and_params(alarm_data.entry, resolver=resolver)
        else:
            situation = alarm_data.entry.situation
            params = {}
        if situation is None:
            return
        obj.create_weekly_situation(situation, **params)

    @staticmethod
    def _get_current_affected_object_cap_for_weekly_schedule(schedule:'WeeklySchedule') -> 'int':
        current_time = services.time_service().sim_now
        (best_time, alarm_data) = schedule().time_until_next_scheduled_event(current_time, schedule_immediate=True)
        if best_time is None:
            current_affected_object_cap = 0
        elif best_time > TimeSpan.ZERO:
            current_affected_object_cap = 1
        else:
            current_affected_object_cap = alarm_data[0].entry.affected_object_cap
        return current_affected_object_cap

