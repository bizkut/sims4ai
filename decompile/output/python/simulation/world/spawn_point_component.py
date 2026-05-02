# Decompiled with unpyc3
from objects.components import Component
from objects.components.types import SPAWN_POINT_COMPONENT
from sims4.tuning.geometric import TunableVector3
from sims4.tuning.tunable import HasTunableFactory, TunableList, TunableTuple, TunableSet, TunableEnumWithFilter, AutoFactoryInit, Tunable, TunableRange, TunableEnumEntry
from world.dynamic_object_spawn_point import DynamicObjectSpawnPoint
from world.spawn_point_enums import SpawnPointPriority
import services
import tag

class SpawnPointComponent(Component, HasTunableFactory, AutoFactoryInit, component_name=SPAWN_POINT_COMPONENT, allow_dynamic=True):
    FACTORY_TUNABLES = {'spawn_points': TunableList(description="""
        Spawn points that this object has.
        """, tunable=TunableTuple(description="""
            Tuning for spawn point.
            """, spawner_tags=TunableSet(description="""
                Tags for this spawn point. Sim spawn requests come with a tag.
                If this spawn point matches a request's tag, then this spawn
                point is a valid point for the Sim to be positioned at.
                """, tunable=TunableEnumWithFilter(tunable_type=tag.Tag, filter_prefixes=tag.SPAWN_PREFIX, default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,))), bone_name=Tunable(description="""
                The bone on the object to center the spawn point on.
                """, tunable_type=str, default=''), bone_offset=TunableVector3(description="""
                The offset of the spawn field relative to the bone.
                """, default=TunableVector3.DEFAULT_ZERO), rows=TunableRange(description="""
                The spawn point has multiple spawn slots arranged in a
                rectangle. This controls how many rows of spawn slot there are.
                The total number of Sims that can spawn simultaneously before
                they start overlapping is number of rows * number of columns.
                """, tunable_type=int, default=2, minimum=1), columns=TunableRange(description="""
                The spawn point has multiple spawn slots arranged in a
                rectangle. This controls how many columns of spawn slot there
                are. The total number of Sims that can spawn simultaneously
                before they start overlapping is number of rows * number of
                columns.
                """, tunable_type=int, default=4, minimum=1), scale=TunableRange(description="""
                The distance between spawn slots.
                """, tunable_type=float, default=1, minimum=0), priority=TunableEnumEntry(description="""
                The priority of the spawn point.
                """, tunable_type=SpawnPointPriority, default=SpawnPointPriority.DEFAULT)))}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._spawn_points = set()

    def on_add(self):
        for point in self.spawn_points:
            self._add_spawn_point(point)

    def on_remove(self):
        for spawn_point in tuple(self._spawn_points):
            self._remove_spawn_point(spawn_point)

    def _add_spawn_point(self, point):
        spawn_point = DynamicObjectSpawnPoint(self.owner, point.spawner_tags, bone_name=point.bone_name, bone_offset=point.bone_offset, rows=point.rows, columns=point.columns, scale=point.scale, priority=point.priority)
        self._spawn_points.add(spawn_point)
        services.current_zone().add_dynamic_spawn_point(spawn_point)

    def _remove_spawn_point(self, spawn_point):
        if spawn_point in self._spawn_points:
            self._spawn_points.remove(spawn_point)
            services.current_zone().remove_dynamic_spawn_point(spawn_point)

