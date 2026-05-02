# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.game_object import GameObject
    from protocolbuffers.FileSerialization_pb2 import SaveGameData
    from sims.sim import Sim
    from situations.situation import Situation
    from socials.group import SocialGroup
from alarms import add_alarm, AlarmHandle
from build_buy import object_exists_in_household_inventory
from date_and_time import create_time_span
from distributor.rollback import ProtocolBufferRollback
from event_testing.results import TestResult
from imaginary_friends.imaginary_friend_enums import ImaginaryFriendStatus
from objects import ALL_HIDDEN_REASONS, VisibilityState
from objects.components import types
from objects.components.state_references import TunableStateValueReference
from persistence_error_types import ErrorCodes
from protocolbuffers import GameplaySaveData_pb2
from sims.sim_info_lod import SimInfoLODLevel
from sims4.common import Pack
from sims4.utils import classproperty
from sims4.tuning.tunable import TunableEnumWithFilter, TunableList
from tag import Tag
import build_buy
import services
import sims4.log
logger = sims4.log.Logger('ImaginaryFriendService', default_owner='madang')

class ImaginaryFriendService(sims4.service_manager.Service):
    IMAGINARY_FRIEND_SITUATION_TAG = TunableEnumWithFilter(description="""
        The tag associated with Imaginary Friend Situations.
        """, tunable_type=Tag, default=Tag.INVALID, filter_prefixes=['situation'], pack_safe=True)
    DOLL_OBJECT_DEFAULT_STATES = TunableList(description="""
        A list of default states to reset a Doll object to upon IF data removal.
        """, tunable=TunableStateValueReference(pack_safe=True))
    MIN_LOD_RETRY_TIME = 30

    def __init__(self) -> 'None':
        self._imaginary_friend_child_map = {}
        self._imaginary_friend_status_map = {}
        self._imaginary_friend_doll_map = {}
        self._imaginary_friend_removal_locked = False
        self._imaginary_friend_lod_alarm_handles = set()

    @classproperty
    def required_packs(cls) -> 'Tuple[Pack]':
        return (Pack.EP20,)

    @classproperty
    def save_error_code(cls) -> 'ErrorCodes':
        return ErrorCodes.SERVICE_SAVE_FAILED_IMAGINARY_FRIEND_SERVICE

    def get_imaginary_friends_and_children(self) -> 'Dict[int, int]':
        return self._imaginary_friend_child_map

    def add_imaginary_friend(self, imaginary_friend_sim_id:'int', child_sim_id:'int') -> 'None':
        if imaginary_friend_sim_id in self._imaginary_friend_child_map:
            logger.warn('Sim {} is already registered as an imaginary friend of child sim {}.', imaginary_friend_sim_id, self._imaginary_friend_child_map[imaginary_friend_sim_id])
            return
        self._imaginary_friend_child_map[imaginary_friend_sim_id] = child_sim_id
        self._imaginary_friend_status_map[imaginary_friend_sim_id] = ImaginaryFriendStatus.ACTIVE

    def get_inactive_imaginary_friend(self, child_sim_id:'int') -> 'int':
        for (imaginary_friend_sim_id, child_owner_sim_id) in self._imaginary_friend_child_map.items():
            if child_owner_sim_id == child_sim_id and imaginary_friend_sim_id in self._imaginary_friend_status_map.keys() and self._imaginary_friend_status_map[imaginary_friend_sim_id] == ImaginaryFriendStatus.INACTIVE:
                return imaginary_friend_sim_id

    def get_active_imaginary_friend(self, child_sim_id:'int') -> 'int':
        for (imaginary_friend_sim_id, child_owner_sim_id) in self._imaginary_friend_child_map.items():
            if child_owner_sim_id == child_sim_id and imaginary_friend_sim_id in self._imaginary_friend_status_map.keys() and self._imaginary_friend_status_map[imaginary_friend_sim_id] == ImaginaryFriendStatus.ACTIVE:
                return imaginary_friend_sim_id

    def get_child_sim(self, imaginary_friend_sim_id:'int') -> 'int':
        return self._imaginary_friend_child_map.get(imaginary_friend_sim_id)

    def get_imaginary_friend_status(self, imaginary_friend_sim_id:'int') -> 'ImaginaryFriendStatus':
        return self._imaginary_friend_status_map.get(imaginary_friend_sim_id)

    def set_imaginary_friend_status(self, imaginary_friend_sim_id:'int', status:'ImaginaryFriendStatus') -> 'None':
        self._imaginary_friend_status_map[imaginary_friend_sim_id] = status
        if imaginary_friend_sim_id in self._imaginary_friend_status_map and status in (ImaginaryFriendStatus.ENDED, ImaginaryFriendStatus.REAL):
            imaginary_friend_sim_info = services.sim_info_manager().get(imaginary_friend_sim_id)
            if imaginary_friend_sim_info is not None:

                def _on_min_lod_retry(handle:'AlarmHandle') -> 'None':
                    self._imaginary_friend_lod_alarm_handles.discard(handle)
                    self.set_imaginary_friend_status(imaginary_friend_sim_id, status)

                if not imaginary_friend_sim_info.request_lod(SimInfoLODLevel.MINIMUM):
                    handle = add_alarm(self, create_time_span(minutes=self.MIN_LOD_RETRY_TIME), _on_min_lod_retry)
                    self._imaginary_friend_lod_alarm_handles.add(handle)

    def is_imaginary_friend(self, imaginary_friend_sim_id:'int') -> 'bool':
        return imaginary_friend_sim_id in self._imaginary_friend_child_map.keys()

    def _get_imaginary_friend_situation(self, sim:'Sim') -> 'Optional[Situation]':
        situation_manager = services.get_zone_situation_manager()
        for situation in situation_manager.get_situations_sim_is_in_by_tag(sim, self.IMAGINARY_FRIEND_SITUATION_TAG):
            return situation

    def dismiss_imaginary_friend(self, child_sim_id:'int', fade_duration:'int'=0, immediate:'bool'=False) -> 'None':
        imaginary_friend_sim_id = self.get_active_imaginary_friend(child_sim_id)
        if imaginary_friend_sim_id is None:
            return
        imaginary_friend_sim_info = services.sim_info_manager().get(imaginary_friend_sim_id)
        if imaginary_friend_sim_info is None:
            return
        imaginary_friend_sim = imaginary_friend_sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
        if imaginary_friend_sim is None:
            return
        if immediate:
            imaginary_friend_sim.destroy(fade_duration=fade_duration)
        else:
            imaginary_friend_situation = self._get_imaginary_friend_situation(imaginary_friend_sim)
            if imaginary_friend_situation is not None:
                imaginary_friend_situation.pre_destroy()
            else:
                imaginary_friend_sim.destroy(fade_duration=fade_duration)

    def remove_imaginary_friends(self, child_sim_id:'int') -> 'None':
        for (imaginary_friend_sim_id, child_owner_sim_id) in list(self._imaginary_friend_child_map.items()):
            if child_owner_sim_id == child_sim_id:
                self.remove_imaginary_friend(imaginary_friend_sim_id, remove_info_from_doll=True)

    def remove_imaginary_friend(self, imaginary_friend_sim_id:'int', remove_info_from_doll:'bool'=False) -> 'None':
        if self._imaginary_friend_removal_locked:
            return
        del self._imaginary_friend_child_map[imaginary_friend_sim_id]
        del self._imaginary_friend_status_map[imaginary_friend_sim_id]
        doll_object_id = self._imaginary_friend_doll_map[imaginary_friend_sim_id]
        del self._imaginary_friend_doll_map[imaginary_friend_sim_id]
        imaginary_friend_sim_info = services.sim_info_manager().get(imaginary_friend_sim_id)
        if imaginary_friend_sim_info is not None:
            imaginary_friend_sim_info.remove_permanently()
        if remove_info_from_doll:
            doll_obj = services.current_zone().find_object(doll_object_id, include_household=True)
            self._remove_info_from_doll(doll_obj)

    def _remove_info_from_doll(self, doll_obj:'GameObject') -> 'None':
        if doll_obj is not None:
            if doll_obj.has_component(types.STORED_SIM_INFO_COMPONENT):
                doll_obj.remove_component(types.STORED_SIM_INFO_COMPONENT)
            if doll_obj.ownable_component is not None:
                doll_obj.ownable_component.update_sim_ownership(None)
            if doll_obj.name_component is not None:
                doll_obj.name_component.remove_custom_name()
            if doll_obj.has_component(types.OBJECT_RELATIONSHIP_COMPONENT):
                obj_rel_component = doll_obj.get_component(types.OBJECT_RELATIONSHIP_COMPONENT)
                obj_rel_component.destroy_all_relationship()
            for state_value in self.DOLL_OBJECT_DEFAULT_STATES:
                doll_obj.set_state(state_value.state, state_value)
            doll_obj.update_object_tooltip()

    def _cleanup_doll_data(self) -> 'None':
        for doll_obj in services.object_manager().get_objects_with_component(types.IMAGINARY_FRIEND_COMPONENT):
            self._cleanup_doll(doll_obj)
        household_id = services.active_household_id()
        for object_id in build_buy.get_object_ids_in_household_inventory(household_id):
            obj = build_buy.get_object_in_household_inventory(object_id, household_id)
            if obj is not None and obj.has_component(types.IMAGINARY_FRIEND_COMPONENT):
                self._cleanup_doll(obj)
        inventory_manager = services.inventory_manager()
        for obj in inventory_manager.objects:
            if obj.has_component(types.IMAGINARY_FRIEND_COMPONENT):
                self._cleanup_doll(obj)

    def _cleanup_doll(self, doll_object:'GameObject') -> 'None':
        if doll_object is not None:
            imaginary_friend_sim_id = doll_object.get_stored_sim_id()
            if imaginary_friend_sim_id is not None:
                service_doll_obj_id = self.get_imaginary_friend_doll(imaginary_friend_sim_id)
                if service_doll_obj_id is None:
                    self._remove_info_from_doll(doll_object)

    def update_imaginary_friend_doll(self, imaginary_friend_sim_id:'int', doll_obj_id:'int') -> 'None':
        if imaginary_friend_sim_id is not None and doll_obj_id is not None:
            self._imaginary_friend_doll_map[imaginary_friend_sim_id] = doll_obj_id

    def get_imaginary_friend_doll(self, imaginary_friend_sim_id:'int') -> 'int':
        return self._imaginary_friend_doll_map.get(imaginary_friend_sim_id)

    def is_social_group_eligible(self, joining_sim:'Sim', social_group:'SocialGroup') -> 'TestResult':
        if joining_sim in social_group:
            return TestResult.TRUE
        if self.is_imaginary_friend(joining_sim.sim_id):
            child_sim_id = self.get_child_sim(joining_sim.sim_id)
            for group_sim in social_group:
                if group_sim.sim_id != child_sim_id:
                    return TestResult(False, 'Imaginary friend {} cannot join social group with {}', joining_sim, group_sim)
            return TestResult.TRUE
        imaginary_friend_id = self.get_active_imaginary_friend(joining_sim.sim_id)
        for group_sim in social_group:
            if self.is_imaginary_friend(group_sim.sim_id) and group_sim.sim_id != imaginary_friend_id:
                return TestResult(False, '{} cannot join social group with imaginary friend {}', joining_sim, group_sim)
        return TestResult.TRUE

    def on_zone_unload(self) -> 'None':
        self._imaginary_friend_removal_locked = True
        if not services.active_household():
            return
        for sim_info in services.active_household():
            if sim_info.is_child:
                self.dismiss_imaginary_friend(sim_info.sim_id, immediate=True)

    def on_zone_load(self) -> 'None':
        client = services.client_manager().get_first_client()
        if client is not None:
            client.register_active_sim_changed(self._on_active_sim_changed)

    def on_post_load(self) -> 'None':
        self._imaginary_friend_removal_locked = False

    def on_all_sims_spawned(self) -> 'None':
        sim_info_manager = services.sim_info_manager()
        for (imaginary_friend_sim_id, child_sim_id) in self._imaginary_friend_child_map.items():
            imaginary_friend_sim_info = sim_info_manager.get(imaginary_friend_sim_id)
            child_sim_info = sim_info_manager.get(child_sim_id)
            if imaginary_friend_sim_info is not None and imaginary_friend_sim_info.is_instanced():
                imaginary_friend_sim = imaginary_friend_sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
                if imaginary_friend_sim is not None:
                    imaginary_friend_situation = self._get_imaginary_friend_situation(imaginary_friend_sim)
                    if imaginary_friend_situation is None or child_sim_info is None or child_sim_info.is_instanced():
                        imaginary_friend_sim.schedule_destroy_asap()
        self._cleanup_doll_data()

    def on_build_buy_exit(self) -> 'None':
        household_id = services.active_household_id()
        for (imaginary_friend_sim_id, status) in self._imaginary_friend_status_map.items():
            if status == ImaginaryFriendStatus.ACTIVE:
                doll_obj_id = self.get_imaginary_friend_doll(imaginary_friend_sim_id)
                if object_exists_in_household_inventory(doll_obj_id, household_id):
                    child_sim_id = self.get_child_sim(imaginary_friend_sim_id)
                    if child_sim_id is not None:
                        self.dismiss_imaginary_friend(child_sim_id)

    def _on_active_sim_changed(self, old_sim:'Sim', new_sim:'Sim') -> 'None':
        if new_sim is None:
            new_sim = services.get_active_sim()
            if new_sim is None:
                return
        sim_info_manager = services.sim_info_manager()
        for (imaginary_friend_sim_id, child_sim_id) in self._imaginary_friend_child_map.items():
            imaginary_friend_sim_info = sim_info_manager.get(imaginary_friend_sim_id)
            child_sim_info = sim_info_manager.get(child_sim_id)
            if imaginary_friend_sim_info is None:
                continue
            doll_obj_id = self.get_imaginary_friend_doll(imaginary_friend_sim_id)
            doll_object = services.object_manager().get(doll_obj_id)
            imaginary_friend_sim = imaginary_friend_sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
            if imaginary_friend_sim is None:
                if doll_object is not None:
                    doll_object.fade_in(fade_duration=0)
                    if child_sim_info is not None and child_sim_info.sim_id == new_sim.id:
                        imaginary_friend_sim.set_visibility_immediate(VisibilityState(True))
                        if doll_object is not None:
                            doll_object.fade_out(fade_duration=0)
                            imaginary_friend_sim.set_visibility_immediate(VisibilityState(False))
                            if doll_object is not None:
                                doll_object.fade_in(fade_duration=0)
                    else:
                        imaginary_friend_sim.set_visibility_immediate(VisibilityState(False))
                        if doll_object is not None:
                            doll_object.fade_in(fade_duration=0)
            elif child_sim_info is not None and child_sim_info.sim_id == new_sim.id:
                imaginary_friend_sim.set_visibility_immediate(VisibilityState(True))
                if doll_object is not None:
                    doll_object.fade_out(fade_duration=0)
                    imaginary_friend_sim.set_visibility_immediate(VisibilityState(False))
                    if doll_object is not None:
                        doll_object.fade_in(fade_duration=0)
            else:
                imaginary_friend_sim.set_visibility_immediate(VisibilityState(False))
                if doll_object is not None:
                    doll_object.fade_in(fade_duration=0)

    def can_sim_be_visible(self, sim_id:'int') -> 'bool':
        if sim_id not in self._imaginary_friend_child_map:
            return True
        elif self._imaginary_friend_child_map[sim_id] == services.active_sim_info().sim_id:
            return True
        return False

    def save(self, save_slot_data:'SaveGameData'=None, **__) -> 'None':
        if not hasattr(GameplaySaveData_pb2, 'PersistableImaginaryFriendService'):
            return
        imaginary_friend_service_proto = GameplaySaveData_pb2.PersistableImaginaryFriendService()
        for (imaginary_friend_sim_id, child_sim_id) in self._imaginary_friend_child_map.items():
            with ProtocolBufferRollback(imaginary_friend_service_proto.friend_child_data) as friend_child_data_msg:
                friend_child_data_msg.imaginary_friend_sim_id = imaginary_friend_sim_id
                friend_child_data_msg.child_sim_id = child_sim_id
        for (imaginary_friend_sim_id, status) in self._imaginary_friend_status_map.items():
            with ProtocolBufferRollback(imaginary_friend_service_proto.friend_status_data) as friend_status_data_msg:
                friend_status_data_msg.imaginary_friend_sim_id = imaginary_friend_sim_id
                friend_status_data_msg.imaginary_friend_status = status
        for (imaginary_friend_sim_id, doll_obj_id) in self._imaginary_friend_doll_map.items():
            with ProtocolBufferRollback(imaginary_friend_service_proto.friend_doll_data) as friend_doll_data_msg:
                friend_doll_data_msg.imaginary_friend_sim_id = imaginary_friend_sim_id
                friend_doll_data_msg.doll_obj_id = doll_obj_id
        save_slot_data.gameplay_data.imaginary_friend_service = imaginary_friend_service_proto

    def load(self, **__) -> 'None':
        save_slot_data_msg = services.get_persistence_service().get_save_slot_proto_buff()
        if save_slot_data_msg.gameplay_data.HasField('imaginary_friend_service'):
            data = save_slot_data_msg.gameplay_data.imaginary_friend_service
            for friend_child_data in data.friend_child_data:
                self._imaginary_friend_child_map[friend_child_data.imaginary_friend_sim_id] = friend_child_data.child_sim_id
            for friend_status_data in data.friend_status_data:
                self._imaginary_friend_status_map[friend_status_data.imaginary_friend_sim_id] = friend_status_data.imaginary_friend_status
            if hasattr(data, 'friend_doll_data'):
                for friend_doll_data in data.friend_doll_data:
                    self._imaginary_friend_doll_map[friend_doll_data.imaginary_friend_sim_id] = friend_doll_data.doll_obj_id

