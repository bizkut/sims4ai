# Decompiled with unpyc3
from interactions.liability import Liability
from placement import FindGoodLocationContext, ScoringFunctionPolygon, FGLSearchFlag, FGLSearchFlagsDefault, create_starting_location, WaterDepthInfo
from sims4.geometry import CompoundPolygon
from sims4.tuning.tunable import AutoFactoryInit, HasTunableFactory, TunableReference, Tunable, OptionalTunable
import services
import sims4.resources

class TeleportLiability(Liability, HasTunableFactory, AutoFactoryInit):
    LIABILITY_TOKEN = 'TeleportLiability'
    FACTORY_TUNABLES = {'on_success_affordance': TunableReference(description="""
            If specified, the affordance to push if the teleportation was
            successful.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), 'on_failure_affordance': TunableReference(description="""
            If specified, the affordance to push if the teleportation failed or
            if on_success_affordance is specified and failed to execute.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), 'stay_in_connected_connectivity_group': Tunable(description="""
            If checked, the Sim will only be able to teleport to the 
            \"connected\" areas.

            If unchecked, ignores the \"connected\" areas the Sim is able to
            teleport to. For example, if a Sim tries to age up while standing
            on a platform, then the Sim will be able to teleport to areas
            that would have been \"unconnected\" to complete the interaction.
            """, tunable_type=bool, default=True), 'require_target_for_teleport': Tunable(description="""
            If checked, the interaction will require a target sim for the actor
            sim to teleport to. For example, for death, the reaper may need to
            teleport to the dying target sim.
            """, tunable_type=bool, default=True), 'height_tolerance': OptionalTunable(description="""
            If enabled, the maximum height tolerance on the terrain we will use
            for the placement of this object when asking FGL to find a spot on 
            the floor. This is used to prevent teleportation on sloped terrain.
            
            If disabled, FGL will use the default (0.035m).
            """, tunable=Tunable(tunable_type=float, default=0.1)), 'should_test_build_buy': Tunable(description="""
            If checked, the placement quadtree will be checked in addition to
            the routing navmesh when teleporting the sim.  
            """, tunable_type=bool, default=True)}

    def __init__(self, interaction, **kwargs):
        super().__init__(**kwargs)
        self._interaction = interaction
        self._interaction.route_fail_on_transition_fail = False
        self._constraint = self._interaction.constraint_intersection()

    @classmethod
    def on_affordance_loaded_callback(cls, affordance, liability_tuning):
        affordance.disable_distance_estimation_and_posture_checks = True

    def release(self):
        if self._interaction.transition_failed:
            if self._teleport() and self.on_success_affordance is not None and self._interaction.sim.push_super_affordance(self.on_success_affordance, self._interaction.target, self._interaction.context):
                return
            if self.on_failure_affordance is not None:
                self._interaction.sim.push_super_affordance(self.on_failure_affordance, self._interaction.target, self._interaction.context)

    def _teleport(self):
        polygon = None if self._constraint.geometry is None else self._constraint.geometry.polygon
        if polygon:
            if isinstance(polygon, CompoundPolygon):
                scoring_functions = [ScoringFunctionPolygon(cp) for cp in polygon]
            else:
                scoring_functions = (ScoringFunctionPolygon(polygon),)
            search_flags = FGLSearchFlagsDefault | FGLSearchFlag.USE_SIM_FOOTPRINT
            if self.should_test_build_buy:
                search_flags |= FGLSearchFlag.SHOULD_TEST_BUILDBUY
            if not self.stay_in_connected_connectivity_group:
                search_flags &= ~FGLSearchFlag.STAY_IN_CONNECTED_CONNECTIVITY_GROUP
            routing_surface = self._constraint.routing_surface
            target_object = self._interaction.get_constraint_target(self._interaction.target)
            if target_object is None and self.require_target_for_teleport:
                return True
            else:
                water_depth_info = WaterDepthInfo(min_water_depth=self._constraint.get_min_water_depth(), max_water_depth=self._constraint.get_max_water_depth())
                obj_id = self._interaction.sim.id
                obj_def_state_index = self._interaction.sim.state_index
                starting_location = create_starting_location(position=self._constraint.average_position, routing_surface=routing_surface)
                fgl_context = FindGoodLocationContext(starting_location, scoring_functions=scoring_functions, object_id=obj_id, object_def_state_index=obj_def_state_index, search_flags=search_flags, routing_context=self._interaction.sim.routing_context, water_depth_info=water_depth_info, height_tolerance=self.height_tolerance)
                (translation, orientation, _) = fgl_context.find_good_location()
                if translation is not None and orientation is not None:
                    self._interaction.sim.move_to(translation=translation, orientation=orientation, routing_surface=routing_surface)
                    return True
        return False

