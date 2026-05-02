# Decompiled with unpyc3
import enum
import services
import sims4
from _weakrefset import WeakSet
from animation.animation_utils import StubActor
from objects import ALL_HIDDEN_REASONS
from sims.sim_info_types import SpeciesExtended, Age
from sims4.tuning.geometric import TunableDistanceSquared
from sims4.tuning.tunable import Tunable, TunableTuple, TunableAngle, TunableReference, TunableMapping, TunableEnumEntry, TunableList, TunableEnumSet, TunedInterval, TunableVariant, HasTunableSingletonFactory
from tag import TunableTags
logger = sims4.log.Logger('Pond Utils', default_owner='skorman')
with sims4.reload.protected(globals()):
    cached_pond_objects = WeakSet()

class PondUtils:
    FIXED_DISTANCE_FROM_EDGE = 1
    FIXED_DISTANCE_FROM_SIM = 2
    FISHING_CONSTRAINT_DATA = TunableTuple(description="""
        Data used to create the constraint for fishing in ponds. Please ask a 
        GPE before changing these values.
        """, target_min_water_depth=Tunable(description="""
            The minimum water depth allowed for a fishing target location.
            """, tunable_type=float, default=1.0), slope_eval_distance=Tunable(description="""
            The distance in front of the sim to test slope tolerance relative
            to the sim. 
            """, tunable_type=float, default=0.75), slope_tolerance=Tunable(description="""
            The allowed terrain height difference between the potential sim 
            location and the slope eval location.
            """, tunable_type=float, default=0.08), distance_from_edge_to_fishing_target=Tunable(description="""
            The distance from the edge to the fishing target location.
            """, tunable_type=float, default=3), max_distance_from_sim_to_edge=Tunable(description="""
            The maximum distance the sim can stand away from their
            constrained pond edge when fishing.
            """, tunable_type=float, default=5), facing_range=TunableAngle(description="""
            The max angle offset (in radians), the Sim can face away from the
            target fishing location.
            """, default=sims4.math.PI/8), constraint_angle=TunableAngle(description="""
            The angle of the cone constraint generated to constrain the sim 
            relative to the fishing target location. This should be kept 
            relatively narrow or else the distance between the sim and the 
            target may appear to be smaller than tuned. 
            """, default=sims4.math.PI/12), edges_per_constraint=Tunable(description="""
            The number of edges to skip between each constraint generated.
            """, tunable_type=int, default=5), minimum_constraints_per_pond=Tunable(description="""
            Each pond will attempt to generate at least this minimum number
            of constraints.
            
            Minimum Constraints Per Pond is prioritized over Edges Per Constraint.
            
            If a pond doesn't have enough edges to meet the Edges Per Constraint
            requirement, that value will scale down automatically so that the
            constraints will still try to be evenly spaced while meeting the
            Minimum Constraints Per Pond requirement. 
            """, tunable_type=int, default=10), near_in_use_target_scoring_penalty=Tunable(description="""
            Scoring penalty for using a fishing target position that is near 
            an in-use fishing target position. This is used to prevent sims
            from bunching up next to each other.
            """, tunable_type=float, default=30.0), near_in_use_target_max_distance=TunableDistanceSquared(description="""
            The maximum distance a fishing target can be from an in use fishing
            target to warrant the \"near_in_use_target_scoring_penalty\" scoring
            penalty.
            """, default=1.3))
    INVISIBLE_FISHING_TARGET = TunableReference(description="""
        The invisible fishing target object that will be created at the water
        surface to play vfx. 
        """, manager=services.definition_manager())
    FISH_PROVIDER_TAGS = TunableTags(description="""
        Tags for fish provider objects. When these objects are placed in the
        pond, they will share their fishing data (from the fishing location 
        component) with the pond and all other fish provider objects inside
        the pond.
        """, filter_prefixes=('func',))
    WADING_WALKSTYLE_WATER_DEPTHS = TunableMapping(description="""
        The species-age mapping to wading depth minimum values. This will
        be used to determine at what water depth to replace the sim's walkstyle
        with the wading walkstyle.
        """, key_name='species', key_type=TunableEnumEntry(description="""
            The extended species that this data is for.
            """, tunable_type=SpeciesExtended, default=SpeciesExtended.HUMAN), value_name='age_data', value_type=TunableList(description="""
            The ages and their minimum wading depth.
            """, tunable=TunableTuple(description="""
                The ages and their minimum wading depth.
                """, ages=TunableEnumSet(description="""
                    The age of the actor.
                    """, enum_type=Age), minimum_wading_depth=Tunable(description="""
                    The minimum water depth to replace the sim's walkstyle
                    with the wading walkstyle.
                    """, tunable_type=float, default=1.0))))
    POND_CONSTRAINT_DATA = TunableTuple(description="""
        Data used to make constraints for PondConstraintSuperInteractions. 
        Please ask a GPE before changing these values.
        """, contour_grouping_max_distance=Tunable(description="""
            The max distance away that a contour polygon is allowed to be from 
            another contour polygon to group the two together. 
            """, tunable_type=float, default=5.0), max_contour_polygon_clusters=Tunable(description="""
            The max number of contour polygon clusters to use as the constraint.
            """, tunable_type=int, default=5), max_geometry_area=Tunable(description="""
            The max area to use for the geometry of the constraint. Note that
            this is a soft restriction, and the actual max geometry area may 
            be slightly larger than what is tuned. 
            """, tunable_type=int, default=100))

    @classmethod
    def get_main_pond_objects_gen(cls):
        yield from cached_pond_objects

    @classmethod
    def get_pond_obj_by_pond_id(cls, pond_id):
        for pond in PondUtils.get_main_pond_objects_gen():
            if pond.pond_id == pond_id:
                return pond

    @classmethod
    def get_actor_wading_interval(cls, actor):
        if not actor.is_sim:
            return
        sim_info = actor.sim_info
        actor = sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
        if actor is None:
            return
        species_data = PondUtils.WADING_WALKSTYLE_WATER_DEPTHS.get(actor.extended_species, None)
        if species_data is None:
            return
        actor_age = actor.age
        for age_data in species_data:
            if actor_age in age_data.ages:
                return TunedInterval(age_data.minimum_wading_depth, actor.routing_component.routing_context.max_allowed_wading_depth)

