# Decompiled with unpyc3
from build_buy import get_zones_cached_objects
import enum
from collections import namedtuple
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from interactions import ParticipantType, ParticipantTypeSingleSim, ParticipantTypeSingle
from sims4.tuning.tunable import Tunable, HasTunableSingletonFactory, TunableTuple, TunableOperator, TunableEnumEntry, AutoFactoryInit, OptionalTunable
import tag
import services
import sims4

class ObjectKnowledgeTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'negate': Tunable(description="""
            Whether or not to invert the results of this test.
            """, tunable_type=bool, default=False), 'subject': TunableEnumEntry(description="""
            The subject of this object knowledge test.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'target': TunableEnumEntry(description="""
            The subject of this object knowledge test.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Object), 'knowledge_tag': TunableEnumEntry(description="""
            The tag for the knowledge type eg. secret_passageways.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), 'count_objects': OptionalTunable(description="""
            If enabled, the test will count available objects instead of checking the target.
            """, tunable=TunableTuple(comparison_operator=TunableOperator(description="""
                    The comparison to perform against the count of the objects.
                    """, default=sims4.math.Operator.GREATER_OR_EQUAL), count=Tunable(description="""
                    How many object are required to pass the test.
                    """, tunable_type=int, default=1), in_zone=Tunable(description="""
                    If true, only count objects in the current zone.
                    """, tunable_type=bool, default=True)))}

    def get_expected_args(self):
        return {'subject': self.subject, 'target': self.target}

    def __call__(self, subject=None, target=None) -> TestResult:
        object_relationship_service = services.get_global_sim_object_relationship_service()
        if object_relationship_service is None:
            return TestResult(False, 'No object relationship service.', tooltip=self.tooltip)
        sim = next(iter(subject), None)
        if self.count_objects is not None and sim is not None:
            current_zone_id = services.current_zone_id() if self.count_objects.in_zone else None
            objects_ids = [obj_id for obj_id in object_relationship_service.get_objects_by_sim(sim.id, self.knowledge_tag, current_zone_id)]
            threshold = sims4.math.Threshold(self.count_objects.count, self.count_objects.comparison_operator)
            if threshold.compare(len(objects_ids)):
                if self.negate:
                    return TestResult(False, 'Negated sim knows specified amount of objects', tooltip=self.tooltip)
            else:
                return TestResult(False, "Sim doesn't knows specified amount of objects", tooltip=self.tooltip)
            return TestResult.TRUE
        obj = next(iter(target), None)
        if not (obj and sim and sim.is_sim):
            return TestResult(False, 'No sim or target object.', tooltip=self.tooltip)
        known_objects_ids = object_relationship_service.get_objects_by_sim(sim.id, self.knowledge_tag)
        if obj.id in known_objects_ids:
            if self.negate:
                return TestResult(False, 'Negated sim knows about object', tooltip=self.tooltip)
        elif not self.negate:
            return TestResult(False, "Sim doesn't know about object", tooltip=self.tooltip)
        return TestResult.TRUE

_ObjectData = namedtuple('ObjectData', ('zone_id', 'object_id', 'guid', 'name', 'description'))

class KnowledgeType(enum.Int):
    KNOWN = 0
    UNKNOWN = 1
    ALL = 2

class ZoneType(enum.Int):
    CURRENT = 0
    OUT_OF_CURRENT = 1
    ALL = 2

class ObjectAvailabilityTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The subject of this object knowledge test.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'knowledge_tag': TunableEnumEntry(description="""
            The tag for the knowledge type eg. secret_passageways.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), 'knowledge_type': TunableEnumEntry(description="""
            The type of knowledge to filter objects by.
            KNOWN - Only known objects will be checked.
            UNKNOWN - Only unknown objects will be checked.
            ALL - All objects will be checked.
            """, tunable_type=KnowledgeType, default=KnowledgeType.UNKNOWN), 'zone_type': TunableEnumEntry(description="""
            The type of zone to filter objects by.
            CURRENT - Only current zone objects will be checked.
            OUT_OF_CURRENT - Only objects which are not in current zone will be checked.
            ALL - All objects will be checked.
            """, tunable_type=ZoneType, default=ZoneType.ALL), 'negate': Tunable(description="""
            If checked then we will negate the results of this test.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'subject': self.subject}

    def _objects_by_knowledge_type_gen(self, all_cached_object_data, known_objects_ids, knowledge_type):
        for data in all_cached_object_data:
            if knowledge_type == KnowledgeType.ALL:
                yield data
            elif not knowledge_type == KnowledgeType.KNOWN and data.object_id in known_objects_ids:
                yield data
            elif knowledge_type == KnowledgeType.UNKNOWN and data.object_id not in known_objects_ids:
                yield data

    def _is_any_object_with_filters(self, all_cached_object_data, known_objects_ids, knowledge_type, zone_type) -> bool:
        for data in self._objects_by_knowledge_type_gen(all_cached_object_data, known_objects_ids, knowledge_type):
            if zone_type == ZoneType.ALL:
                return True
            current_zone_id = services.current_zone_id()
            if zone_type == ZoneType.CURRENT and data.zone_id == current_zone_id:
                return True
            if zone_type == ZoneType.OUT_OF_CURRENT and data.zone_id != current_zone_id:
                return True
        return False

    def __call__(self, subject=None) -> TestResult:
        if subject is None or len(subject) == 0:
            return TestResult(False, 'Unable to find subject', tooltip=self.tooltip)
        sim = next(iter(subject), None)
        if sim is None or not sim.is_sim:
            return TestResult(False, 'Unable to find subject sim', tooltip=self.tooltip)
        object_relationship_service = services.get_global_sim_object_relationship_service()
        if object_relationship_service is None:
            return TestResult(False, 'No object relationship service.', tooltip=self.tooltip)
        all_cached_object_data = [_ObjectData(data[0], data[1], data[2], data[3], data[4]) for data in get_zones_cached_objects(self.knowledge_tag)]
        known_objects_ids = object_relationship_service.get_objects_by_sim(sim.sim_id, self.knowledge_tag)
        if len(all_cached_object_data) == 0:
            return TestResult(False, 'No cached objects with tag {}.', str(self.knowledge_tag), tooltip=self.tooltip)
        is_any_object_available = self._is_any_object_with_filters(all_cached_object_data, known_objects_ids, self.knowledge_type, self.zone_type)
        if is_any_object_available and self.negate:
            return TestResult(False, 'Objects are available with knowledge tag {}, knowledgeType {} and zone {}', str(self.knowledge_tag), str(self.knowledge_type), str(self.zone_type), tooltip=self.tooltip)
        if not is_any_object_available and not self.negate:
            return TestResult(False, 'No objects available with knowledge tag {}, knowledgeType {} and zone {}', str(self.knowledge_tag), str(self.knowledge_type), str(self.zone_type), tooltip=self.tooltip)
        else:
            return TestResult.TRUE

