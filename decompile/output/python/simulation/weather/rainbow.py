# Decompiled with unpyc3
import random
from event_testing.resolver import SingleObjectResolver
from event_testing.tests import TunableTestSet
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableRange, TunablePackSafeReference
from tag import TunableTags
import objects.system
import placement
import services
import sims4

class SpawnRainbow(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'tests': TunableTestSet(description="""
            Tests to run to validate if the placement of the rainbow should
            be valid.  This will run over the object being placed, so any
            object tests will be valid.
            """), 'rainbow_definition': TunablePackSafeReference(description="""
            Rainbow definition to be placed on the world.
            """, manager=services.definition_manager()), 'spawner_object_tag_set': TunableTags(description="""
            The set of tags that define the objects where the new object
            should try to position itself.
            """, filter_prefixes=('func',)), 'spawn_max_radius': TunableRange(description="""
            Max radius around the spawner object to search to place the new
            object.
            """, tunable_type=int, default=3, minimum=0)}

    def apply_event(self):
        if self.rainbow_definition is None:
            return
        spawner_objs = services.object_manager().get_objects_matching_tags(self.spawner_object_tag_set)
        if not spawner_objs:
            return
        spawner_obj = random.choice(list(spawner_objs))
        resolver = SingleObjectResolver(spawner_obj)
        if not self.tests.run_tests(resolver):
            return
        rainbow_obj = objects.system.create_object(self.rainbow_definition)
        rainbow_obj.location = sims4.math.Location(sims4.math.Transform(spawner_obj.position, spawner_obj.orientation), spawner_obj.routing_surface)
        starting_location = placement.create_starting_location(position=spawner_obj.position, orientation=spawner_obj.orientation)
        fgl_context = placement.create_fgl_context_for_object_off_lot(starting_location, rainbow_obj, max_distance=self.spawn_max_radius, ignored_object_ids=(spawner_obj.id,))
        (position, orientation, _) = fgl_context.find_good_location()
        if position is not None:
            rainbow_obj.location = sims4.math.Location(sims4.math.Transform(position, orientation), rainbow_obj.routing_surface)
        else:
            rainbow_obj.destroy(source=self, cause='RainbowCreation: FGL failed, object will not be created.')

