# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import Optional
from interactions.utils.loot_basic_op import BaseTargetedLootOperation
from sims4.tuning.tunable import OptionalTunable, Tunable, TunableEnumEntry
import build_buy
import tag
import random
import services

class AddObjectKnowledgeLootOp(BaseTargetedLootOperation):
    FACTORY_TUNABLES = {'description': """
            The loot to save sim knowledge about a particular object
            """, 'knowledge_tag': TunableEnumEntry(description="""
            The tag for the knowledge type eg. secret_passageways.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), 'update_knowledge_base': Tunable(description="""
            Update all knowledge associated with this tag, eg. when adding a trait that unlocks knowledge.
            """, tunable_type=bool, default=False), 'use_random_object': OptionalTunable(description="""
            If enabled, this will grant knowledge about a random object with this tag.
            """, tunable=Tunable(description="""
                If true, only objects within the zone will be considered for random loot, if false all items 
                are considered.""", tunable_type=bool, default=False, display_name='in_zone'))}

    def __init__(self, knowledge_tag, use_random_object, update_knowledge_base, **kwargs):
        super().__init__(**kwargs)
        self._knowledge_tag = knowledge_tag
        self._use_random_object = use_random_object
        self._update_knowledge_base = update_knowledge_base

    def get_object_data_from_cache(self, object_id:'int', cache:'list') -> 'Optional[tuple]':
        for obj in cache:
            if obj[1] == object_id:
                return obj

    def _apply_to_subject_and_target(self, subject, target, resolver) -> 'None':
        if not (subject and subject.is_sim):
            return
        if isinstance(target, int):
            object_id = target
        else:
            object_id = target.id
        object_relationship_service = services.get_global_sim_object_relationship_service()
        if object_relationship_service is None:
            return
        if self._knowledge_tag is not tag.Tag.INVALID:
            all_cached_object_data = build_buy.get_zones_cached_objects(self._knowledge_tag)
            if self._use_random_object is not None:
                known_object_ids = object_relationship_service.get_objects_by_sim(subject.id, self._knowledge_tag)
                if self._use_random_object:
                    current_zone_id = services.current_zone_id()
                    unknown_object_data = [data for data in all_cached_object_data if data[1] not in known_object_ids and current_zone_id == data[0]]
                else:
                    unknown_object_data = [data for data in all_cached_object_data if data[1] not in known_object_ids]
                if len(unknown_object_data) > 0:
                    random_object = random.choice(unknown_object_data)
                    object_relationship_service.add_object_data(random_object[1], random_object[0], subject.id, self._knowledge_tag, random_object[5])
            else:
                if not target:
                    return
                object_data = self.get_object_data_from_cache(object_id, all_cached_object_data)
                if object_data is not None:
                    object_relationship_service.add_object_data(object_data[1], object_data[0], subject.id, self._knowledge_tag, object_data[5])
        if self._update_knowledge_base:
            object_relationship_service.update_knowledge_base()

