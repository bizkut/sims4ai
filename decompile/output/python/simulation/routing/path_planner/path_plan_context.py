# Decompiled with unpyc3
from _math import Vector2, Vector3
import sims4
from routing import PathPlanContext
from routing.path_planner.path_plan_enums import AllowedHeightsFootprintKeyMaskBits, WadingFootprintKeyMaskBits
from routing.portals.portal_tuning import PortalFlags
from routing.walkstyle.walkstyle_behavior import WalksStyleBehavior
from sims.sim_info_types import SpeciesExtended, Age
from sims4.geometry import QtCircle, build_rectangle_from_two_points_and_radius
from sims4.tuning.geometric import TunableVector3
from sims4.tuning.tunable import AutoFactoryInit, HasTunableFactory, TunableRange, OptionalTunable, TunableEnumFlags, HasTunableSingletonFactory, TunableVariant, TunableEnumEntry, TunableMapping, Tunable, TunableList
from singletons import DEFAULT
import placement
import routing
import services
from terrain import get_water_depth_at_location
logger = sims4.log.Logger('PathPlanContext', default_owner='skorman')
DEFAULT_REQUIRED_HEIGHT_CLEARANCE = 0.0

class PathPlanContextWrapper(HasTunableFactory, AutoFactoryInit, PathPlanContext):

    class _AgentShapeCircle(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'radius': TunableRange(description="""
                The circle's radius, The circle is built around the agent's
                center point.
                """, tunable_type=float, minimum=0, default=0.123)}

        def get_quadtree_polygon(self, position, orientation, offset):
            center = position + orientation.transform_vector(offset)
            return QtCircle(Vector2(center.x, center.z), self.radius)

    class _AgentShapeRectangle(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'length': TunableRange(description="""
                The rectangle's length. This is parallel to the agent's forward
                vector.
                """, tunable_type=float, minimum=0, default=1.5), 'width': TunableRange(description="""
                The rectangle's width. This is perpendicular to the agent's
                forward vector.
                """, tunable_type=float, minimum=0, default=0.5)}

        def get_quadtree_polygon(self, position, orientation, offset):
            length_vector = orientation.transform_vector(Vector3.Z_AXIS())*self.length/2
            offset = orientation.transform_vector(offset)
            return build_rectangle_from_two_points_and_radius(position + offset + length_vector, position + offset - length_vector, self.width)

    FACTORY_TUNABLES = {'_agent_radius': TunableRange(description="""
            The size of the agent (as a circle radius), when computing a path.
            This determines how much space is required for the agent to route
            through space.
            """, tunable_type=float, minimum=0, default=0.123), '_agent_path_plan_radius': OptionalTunable(description="""
            If disabled, Agent Radius will be used in both FGL and path planning.
            If enabled, Agent Radius is used only in FGL and Agent Path Plan Radius
            will use the specified float value in path planning.
            """, tunable=Tunable(tunable_type=float, default=0.123)), '_agent_shape': TunableVariant(description="""
            The shape used to represent the agent's position and intended
            position in the quadtree.
            """, circle=_AgentShapeCircle.TunableFactory(), rectangle=_AgentShapeRectangle.TunableFactory(), default='circle'), '_agent_position_offset': TunableVector3(description="""
            When constructing the agent shape or constructing circles using the 
            agent radius, the center will be offset along the agent's
            forward vector by this vector.
            """, default=Vector3(0, 0, 0)), '_agent_goal_radius': TunableRange(description="""
            The clearance required (as a circle radius) at the end of a route.
            """, tunable_type=float, minimum=0, default=0.123), '_agent_extra_clearance_modifier': TunableRange(description="""
            The clearance that the agent will try to maintain from other objects
            (and go around them), defined as a multiple of the agent's radius.
            """, tunable_type=float, minimum=0, default=2.5), '_agent_height_clearance_override': OptionalTunable(description="""
            If enabled, use a specified float value when calculating the
            height of the object. If disabled, use the object's footprint
            to determine the height. This tuning is required for sims,
            since they don't use footprints.
            """, tunable=Tunable(tunable_type=float, default=0.0), disabled_name='use_footprint_height'), '_agent_additional_height_clearance_when_carrying_sims': OptionalTunable(description="""
            If enabled, modify the height of the object by a specified float value
            when carrying a sim, to accommodate for a changed agent height.
            
            e.g. use to change height when a rider is being carried by a horse.
            """, tunable=Tunable(tunable_type=float, default=0.0)), '_max_slope_angle': OptionalTunable(description="""
            If set (non-zero), specifies the maximum terrain angle an 
            agent is allowed to route through. Tuned in degrees, 
            stored in the client as radians.
            """, tunable=Tunable(tunable_type=float, default=0.0)), '_allowed_portal_flags': OptionalTunable(TunableEnumFlags(description="""
                Required portal flags can be set on portals. If these flags are
                also set on the actor, then that actor is allowed to traverse
                that portal type.
                
                e.g. Counter Surface portals have the \"Counter\" flag set on the
                portals. If the \"Counter\" flag is set on a routing context, then
                your able to go through counter portals.
                """, enum_type=PortalFlags)), '_discouraged_portal_flags': OptionalTunable(TunableEnumFlags(description="""
                Flags to set on the Sim to match the discouragement flags on
                a portal.  If the flags don't match, the Sim will be 
                discouraged from routing through this portal. 
                
                e.g. Regular doors have a discouragement flag that matches
                only humans, this way pets will try to use pet doors over 
                regular doors.
                """, enum_type=PortalFlags)), '_exclusion_portal_flags': OptionalTunable(TunableEnumFlags(description="""
                Exclusion portal flags can be set on portals. If there flags
                are also set on the actor, then that actor is excluded from
                traversing that portal type.
        
                e.g. Doors may have a exclusion flag that matches only Sims
                horses and/or horses, this way horses will be unable to
                traverse those doors.
                """, enum_type=PortalFlags)), '_allowed_heights': OptionalTunable(TunableEnumFlags(description="""
                All of the flags that define what this agent is able to route
                under. Each Flag has a specific height assigned to it.
                
                FOOTPRINT_KEY_REQUIRE_SMALL_HEIGHT = 0.5m
                FOOTPRINT_KEY_REQUIRE_TINY_HEIGHT = 0.25m
                FOOTPRINT_KEY_REQUIRE_FLOATING = flying agent
                """, enum_type=AllowedHeightsFootprintKeyMaskBits, default=AllowedHeightsFootprintKeyMaskBits.SMALL_HEIGHT)), 'surface_preference_scoring': TunableMapping(description="""
            Surface type and additional score to apply to the cost of goals on 
            this surface.
            This allows for geometric constraints with multi surface goals, to 
            have preference to specific surface types. i.e Cats always prefer
            to target surface object goals, so we make the ground more 
            expensive.
            This will only be applied for multi surface geometric constraints.
            """, key_type=TunableEnumEntry(description="""
                The surface type for scoring to be applied to.
                """, tunable_type=routing.SurfaceType, default=routing.SurfaceType.SURFACETYPE_WORLD, invalid_enums=(routing.SurfaceType.SURFACETYPE_UNKNOWN,)), value_type=TunableRange(description="""
                Additive cost to apply when calculating goals for multi surface 
                constraints.
                """, tunable_type=float, default=10, minimum=0)), '_allowed_wading_depths': OptionalTunable(TunableEnumFlags(description="""
                Flags that define the wading depth this agent is able to route
                through. Each flag has a specific depth assigned to it. 
                
                If disabled, the agent will not be allowed to wade through 
                water entities that consider these flags. Currently these flags 
                are only considered when routing through ponds.
                
                WADING_DEEP  = 0.7m
                WADING_MEDIUM  = 0.5m
                WADING_SHALLOW  = 0.35m
                WADING_VERY_SHALLOW = 0.15m
                """, enum_type=WadingFootprintKeyMaskBits, default=WadingFootprintKeyMaskBits.WADING_MEDIUM)), '_max_goal_clipping_score': TunableRange(description="""
            When evaluating goals that will have the routing agent clip with 
            edges, the goals are scored based on how much they will clip. This
            tunable represents that maximum score allowed for the goal to be
            considered. Higher values will allow the agent to clip more. 
            
            Check with a GPE for help tuning this.
            """, tunable_type=float, minimum=0, maximum=60.0, default=60.0), '_disable_fake_portals': Tunable(description="""
            If enabled, we will disable fake portals, such as curbs,
            from being generated for routes with this agent.
            """, tunable_type=bool, default=False)}

    def __init__(self, agent, **kwargs):
        super().__init__(**kwargs)
        self._agent = agent
        self.agent_id = agent.id
        self.agent_radius = self._agent_radius
        self.agent_extra_clearance_multiplier = self._agent_extra_clearance_modifier
        self.agent_goal_radius = self._agent_goal_radius
        self.agent_position_offset = self._agent_position_offset
        self.max_goal_clipping_score = self._max_goal_clipping_score
        self.footprint_key = agent.definition.get_footprint(0)
        self.add_path_boundary_obstacle = False
        if self._agent_height_clearance_override is not None:
            self.agent_height_clearance_override = self._agent_height_clearance_override
        else:
            self.agent_height_clearance_override = -1.0
        if self._max_slope_angle is not None:
            self.max_slope_angle = self._max_slope_angle
        if self._agent_path_plan_radius is not None:
            self.agent_path_plan_radius = self._agent_path_plan_radius
        full_keymask = routing.FOOTPRINT_KEY_ON_LOT | routing.FOOTPRINT_KEY_OFF_LOT
        if self._allowed_heights is not None:
            full_keymask |= self._allowed_heights
        full_keymask |= self.get_height_clearance_key_mask_flags(self.agent_height_clearance_override)
        if self._allowed_wading_depths is not None:
            full_keymask |= self._allowed_wading_depths
        self.set_key_mask(full_keymask)
        full_portal_keymask = PortalFlags.DEFAULT
        species = getattr(self._agent, 'extended_species', DEFAULT)
        full_portal_keymask |= SpeciesExtended.get_portal_flag(species)
        age = getattr(self._agent, 'age', DEFAULT)
        full_portal_keymask |= Age.get_portal_flag(age)
        if self._allowed_portal_flags is not None:
            full_portal_keymask |= self._allowed_portal_flags
        full_portal_keymask |= self.get_height_clearance_portal_keymask(full_keymask)
        self.set_portal_key_mask(full_portal_keymask)
        portal_discouragement_flags = 0
        if self._discouraged_portal_flags is not None:
            portal_discouragement_flags |= self._discouraged_portal_flags
        self.set_portal_discourage_key_mask(portal_discouragement_flags)
        portal_exclusion_flags = 0
        if self._exclusion_portal_flags is not None:
            portal_exclusion_flags |= self._exclusion_portal_flags
        self.set_portal_exclusion_key_mask(portal_exclusion_flags)
        self.route_fail_on_fake_portals = False
        self.disable_fake_portals = self._disable_fake_portals

    def get_quadtree_polygon(self, position=DEFAULT, orientation=DEFAULT):
        position = self._agent.position if position is DEFAULT else position
        orientation = self._agent.orientation if orientation is DEFAULT else orientation
        return self._agent_shape.get_quadtree_polygon(position, orientation, self.agent_position_offset)

    def add_location_to_quadtree(self, placement_type, position=DEFAULT, orientation=DEFAULT, routing_surface=DEFAULT, index=0):
        position = self._agent.position if position is DEFAULT else position
        orientation = self._agent.orientation if orientation is DEFAULT else orientation
        routing_surface = self._agent.routing_surface if routing_surface is DEFAULT else routing_surface
        if placement_type in (placement.ItemType.SIM_POSITION, placement.ItemType.SIM_INTENDED_POSITION):
            quadtree_geometry = self.get_quadtree_polygon(position=position, orientation=orientation)
        else:
            quadtree_geometry = QtCircle(Vector2(position.x, position.z), self.agent_goal_radius)
        services.sim_quadtree().insert(self._agent, self._agent.id, placement_type, quadtree_geometry, routing_surface, False, index)

    def remove_location_from_quadtree(self, placement_type, index=0):
        services.sim_quadtree().remove(self._agent.id, placement_type, index)

    def get_required_height_clearance(self, additional_head_room=0):
        if self._agent_height_clearance_override is not None:
            height_clearance = self._agent_height_clearance_override
        else:
            try:
                height_clearance = placement.get_object_height(self.footprint_key)
            except ValueError:
                logger.error("Unable to get object height from footprint key {}. Consider specifying agent height clearance overrides in the object's path plan context tuning.", self.footprint_key)
                height_clearance = DEFAULT_REQUIRED_HEIGHT_CLEARANCE
        if self._agent_additional_height_clearance_when_carrying_sims is not None and self._agent.posture_state is not None:
            for carry_target in self._agent.posture_state.carry_targets:
                if carry_target is not None and carry_target.is_sim:
                    height_clearance += self._agent_additional_height_clearance_when_carrying_sims
                    break
        return height_clearance + additional_head_room

    @property
    def max_allowed_wading_depth(self):
        return self.get_max_wading_depth(self.get_key_mask())

    def try_update_allowed_wading_depth_flags(self, new_flags):
        key_mask = self.get_key_mask()
        if self._allowed_wading_depths is not None:
            key_mask &= ~self._allowed_wading_depths
        if new_flags is not None:
            key_mask |= new_flags
        intended_location = self._agent.intended_location
        if get_water_depth_at_location(intended_location) > self.get_max_wading_depth(key_mask):
            return False
        self.set_key_mask(key_mask)
        return True

    def handle_update_walkstyle(self, walkstyle=None):
        if walkstyle is None:
            self.route_fail_on_fake_portals = False
            return
        self.route_fail_on_fake_portals = walkstyle in WalksStyleBehavior.WALKSTYLES_RESTRICTED_FROM_SINGLE_STEPS

