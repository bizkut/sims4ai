# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.game_object import GameObject
    from protocolbuffers import FileSerialization_pb2 as serialization
from distributor.rollback import ProtocolBufferRollback
from event_testing.register_test_event_mixin import RegisterTestEventMixin
from event_testing.tests import TunableTestSet
from event_testing.test_events import TestEvent
from event_testing.resolver import SingleActorAndObjectResolver, SingleSimResolver
from objects.components.types import PORTAL_COMPONENT
from persistence_error_types import ErrorCodes
from sims4.service_manager import Service
from sims4.utils import classproperty
from tag import TunableTag
from sims4.tuning.tunable import TunableMapping, TunableList, TunableReference, TunableTuple
from sims4.resources import Types
import build_buy
import services
import sims4

class ObjectData:

    def __init__(self, object_id:'int', zone_id:'int', travel_destination_zone_id=0):
        self._object_id = object_id
        self._zone_id = zone_id
        self._travel_destination_zone_id = travel_destination_zone_id

class GlobalSimObjectRelationshipService(RegisterTestEventMixin, Service):
    ON_KNOWLEDGE_CHANGE_PER_TAG_LOOT = TunableMapping(description="""
        A mapping of loots to be applied to a sim for specific tag when the knowledge could have been changed or new
        object have been loaded via zone change.
        """, key_name='knowledge_tag', key_type=TunableTag(description="""
            The tag for object with which the loot should be granted.
            """, filter_prefixes=('func',)), value_name='loot_actions', value_type=TunableTuple(description="""
            The list of loots to be granted to the sim using the object as the target when their knowledge
            about the object has changed.
            """, known_object_loot=TunableList(description="""
                The list of loots to be granted when sim has knowledge about this object.
                """, tunable=TunableReference(description="""
                    The loot to be granted when sim has knowledge about this object.
                    """, manager=services.get_instance_manager(Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), unknown_object_loot=TunableList(description="""
                The list of loots to be granted when sim does not have knowledge about this object.
                """, tunable=TunableReference(description="""
                    The loot to be granted when sim does not have knowledge about this object.
                    """, manager=services.get_instance_manager(Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))))
    GLOBAL_KNOWLEDGE_UNLOCK_BY_TESTS = TunableMapping(description="""
        A mapping of tests that unlock sim knowing all objects with a knowledge tag.
        """, key_name='knowledge_tag', key_type=TunableTag(description="""
            The tag that the knowledge about will be granted for.
            """, filter_prefixes=('func',)), value_name='tests', value_type=TunableTestSet(description="""
            Tests that need to be fulfilled for the knowledge to be granted.
            """))

    @classproperty
    def save_error_code(cls) -> 'ErrorCodes':
        return ErrorCodes.SERVICE_SAVE_FAILED_GLOBAL_SIM_OBJECT_RELATIONSHIP_SERVICE

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._tag_to_object_data = {}
        self._object_id_to_sim_ids = {}
        self._sim_id_to_object_ids = {}
        self._test_events = [TestEvent.OnExitBuildBuy, TestEvent.SimDeathTypeSet]

    def _apply_knowledge_loots(self):
        active_household = services.active_household()
        if active_household is None:
            return
        if len(self._tag_to_object_data) == 0:
            return
        object_manager = services.object_manager()
        for sim_info in active_household.sim_info_gen():
            for (tag, loot_list) in self.ON_KNOWLEDGE_CHANGE_PER_TAG_LOOT.items():
                known_objects_ids = self.get_objects_by_sim(sim_info.id, tag)
                objects_in_zone = object_manager.get_objects_matching_tags((tag,))
                for object_in_zone in objects_in_zone:
                    resolver = SingleActorAndObjectResolver(sim_info, object_in_zone, self)
                    if object_in_zone.id in known_objects_ids:
                        for loot in loot_list.known_object_loot:
                            loot.apply_to_resolver(resolver)
                    else:
                        for loot in loot_list.unknown_object_loot:
                            loot.apply_to_resolver(resolver)

    def on_zone_load(self):
        services.get_event_manager().register(self, self._test_events)
        self._update_object_knowledge_data()
        self._apply_knowledge_loots()

    def update_knowledge_base(self):
        self._apply_knowledge_loots()

    def on_zone_unload(self):
        services.get_event_manager().unregister(self, self._test_events)

    def add_object_data(self, obj_id:'int', zone_id:'int', sim_id:'int', tag:'int', travel_destination_zone_id:'int') -> 'None':
        if tag not in self._tag_to_object_data.keys():
            self._tag_to_object_data[tag] = [ObjectData(obj_id, zone_id, travel_destination_zone_id)]
        elif not any(obj._object_id == obj_id for obj in self._tag_to_object_data[tag]):
            self._tag_to_object_data[tag].append(ObjectData(obj_id, zone_id, travel_destination_zone_id))
        if obj_id not in self._object_id_to_sim_ids.keys():
            self._object_id_to_sim_ids[obj_id] = [sim_id]
        elif sim_id not in self._object_id_to_sim_ids[obj_id]:
            self._object_id_to_sim_ids[obj_id].append(sim_id)
        if sim_id not in self._sim_id_to_object_ids.keys():
            self._sim_id_to_object_ids[sim_id] = [obj_id]
        elif obj_id not in self._sim_id_to_object_ids[sim_id]:
            self._sim_id_to_object_ids[sim_id].append(obj_id)

    def remove_object(self, remove_object:'GameObject'):
        if remove_object.id in self._object_id_to_sim_ids.keys():
            del self._object_id_to_sim_ids[remove_object.id]
        for object_list in self._sim_id_to_object_ids.values():
            if remove_object.id in object_list:
                object_list.remove(remove_object.id)

    def add_object_in_current_zone(self, new_object:'GameObject', sim_id:'int', tag:'int') -> 'None':
        self.add_object_data(new_object.id, new_object.zone_id, sim_id, tag, new_object.zone_id)

    def get_objects_by_sim(self, sim_id, tag, zone_id=None) -> '[int]':
        venue_manager = services.get_instance_manager(sims4.resources.Types.VENUE)
        persistence_service = services.get_persistence_service()
        known_objects_ids = []
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is not None:
            resolver = SingleSimResolver(sim_info)
            for (knowledge_tag, tests) in self.GLOBAL_KNOWLEDGE_UNLOCK_BY_TESTS.items():
                if knowledge_tag == tag and tests.run_tests(resolver):
                    for obj in self._tag_to_object_data[tag]:
                        object_zone_id = obj._travel_destination_zone_id if obj._travel_destination_zone_id != 0 else obj._zone_id
                        if zone_id is None or zone_id == object_zone_id:
                            zone_data = persistence_service.get_zone_proto_buff(object_zone_id)
                            if zone_data.household_id == 0:
                                venue_tuning_id = build_buy.get_current_venue(object_zone_id)
                                venue_tuning = venue_manager.get(venue_tuning_id)
                                if venue_tuning is not None and venue_tuning.is_residential:
                                    continue
                            else:
                                known_objects_ids.append(obj._object_id)
                        else:
                            known_objects_ids.append(obj._object_id)
                    return known_objects_ids
        if tag not in self._tag_to_object_data.keys() or sim_id not in self._sim_id_to_object_ids.keys():
            return []
        for obj in self._tag_to_object_data[tag]:
            object_zone_id = obj._travel_destination_zone_id if obj._travel_destination_zone_id != 0 else obj._zone_id
            if obj._object_id in self._sim_id_to_object_ids[sim_id] and (zone_id is None or zone_id == object_zone_id):
                zone_data = persistence_service.get_zone_proto_buff(object_zone_id)
                if zone_data.household_id == 0:
                    venue_tuning_id = build_buy.get_current_venue(object_zone_id)
                    venue_tuning = venue_manager.get(venue_tuning_id)
                    if venue_tuning is not None and venue_tuning.is_residential:
                        continue
                else:
                    known_objects_ids.append(obj._object_id)
        return known_objects_ids

    def get_object_zone_id(self, object_id:'int') -> 'int':
        for objects in self._tag_to_object_data.values():
            for obj in objects:
                if obj._object_id == object_id:
                    return obj._zone_id

    def get_object_travel_destination_zone_id(self, object_id:'int') -> 'int':
        for objects in self._tag_to_object_data.values():
            for obj in objects:
                if obj._object_id == object_id:
                    return obj._travel_destination_zone_id

    def handle_event(self, sim_info, event, resolver):
        if event == TestEvent.OnExitBuildBuy:
            zone_id = services.current_zone_id()
            removed_ids = []
            for objects in self._tag_to_object_data.values():
                for obj in reversed(objects):
                    if obj._zone_id == zone_id and not services.object_manager(zone_id).get(obj._object_id):
                        removed_ids.append(obj._object_id)
                        objects.remove(obj)
            for removed_id in removed_ids:
                if removed_id in self._object_id_to_sim_ids:
                    self._object_id_to_sim_ids.pop(removed_id)
                    for object_list in self._sim_id_to_object_ids.values():
                        if removed_id in object_list:
                            object_list.remove(removed_id)
            self._update_object_knowledge_data()
            self._apply_knowledge_loots()
        elif event == TestEvent.SimDeathTypeSet and sim_info is not None:
            if not sim_info.is_selectable:
                if sim_info.id in self._sim_id_to_object_ids.keys():
                    self._sim_id_to_object_ids.pop(sim_info.id)
                for sims_list in self._object_id_to_sim_ids.values():
                    if sim_info.id in sims_list:
                        sims_list.remove(sim_info.id)

    def _update_object_knowledge_data(self):
        for tag in self.GLOBAL_KNOWLEDGE_UNLOCK_BY_TESTS.keys():
            all_cached_object_data = build_buy.get_zones_cached_objects(tag)
            for obj_data in all_cached_object_data:
                if tag not in self._tag_to_object_data.keys():
                    self._tag_to_object_data[tag] = [ObjectData(obj_data[1], obj_data[0], obj_data[5])]
                elif not any(obj._object_id == obj_data[1] for obj in self._tag_to_object_data[tag]):
                    self._tag_to_object_data[tag].append(ObjectData(obj_data[1], obj_data[0], obj_data[5]))

    def save(self, save_slot_data:'serialization.SaveSlotData'=None, **kwargs):
        object_service_data = save_slot_data.gameplay_data.sim_object_relationship_service
        for (tag, game_object_list) in self._tag_to_object_data.items():
            with ProtocolBufferRollback(object_service_data.object_data) as object_data:
                object_data.tag = tag
                for game_object_data in game_object_list:
                    with ProtocolBufferRollback(object_data.object_data) as single_object_data:
                        single_object_data.object_id = game_object_data._object_id
                        single_object_data.zone_id = game_object_data._zone_id
                        if hasattr(single_object_data, 'travel_destination_zone_id'):
                            single_object_data.travel_destination_zone_id = game_object_data._travel_destination_zone_id
        for (sim_id, objects_ids) in self._sim_id_to_object_ids.items():
            with ProtocolBufferRollback(object_service_data.sim_to_object_data) as sim_to_object_data:
                sim_to_object_data.sim_id = sim_id
                sim_to_object_data.objects_ids.extend(objects_ids)

    def load(self, zone_data:'serialization.GameplayZoneData'=None):
        save_slot_data_msg = services.get_persistence_service().get_save_slot_proto_buff()
        object_service_data = save_slot_data_msg.gameplay_data.sim_object_relationship_service
        for object_data in object_service_data.object_data:
            self._tag_to_object_data[object_data.tag] = [ObjectData(object_data.object_id, object_data.zone_id, object_data.travel_destination_zone_id if hasattr(object_data, 'travel_destination_zone_id') else 0) for object_data in object_data.object_data]
        for sim_to_object_data in object_service_data.sim_to_object_data:
            self._sim_id_to_object_ids[sim_to_object_data.sim_id] = [objects_id for objects_id in sim_to_object_data.objects_ids]
            for object_id in sim_to_object_data.objects_ids:
                if object_id not in self._object_id_to_sim_ids.keys():
                    self._object_id_to_sim_ids[object_id] = [sim_to_object_data.sim_id]
                else:
                    self._object_id_to_sim_ids[object_id].append(sim_to_object_data.sim_id)

