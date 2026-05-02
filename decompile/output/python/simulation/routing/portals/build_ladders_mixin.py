# Decompiled with unpyc3
import routing
import sims4.log
from routing import Location
from routing.portals.portal_enums import PortalAlignment
from routing.portals.portal_location import _PortalBoneLocation
from routing.portals.portal_tuning import PortalFlags
from sims4.tuning.tunable import TunableTuple, TunableEnumEntry, OptionalTunable
logger = sims4.log.Logger('Tuning')

class _BuildLaddersMixin:

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value, **kwargs):
        if not value.climb_up_locations and not value.climb_down_locations:
            logger.error('{0} missing tuning for both climb up and climb down locations.', source)

    FACTORY_TUNABLES = {'portal_alignment': TunableEnumEntry(description="""
            Which direction this portal is aligned.  This direction is used to determine which animation to play
            when getting on/off the top of ladder since there are three entrance/exit portals at the top of the ladder. 
            """, tunable_type=PortalAlignment, default=PortalAlignment.PA_FRONT), 'climb_up_locations': OptionalTunable(tunable=TunableTuple(description="""
                Location tunables for climbing up the ladder.  Optional because climbing up isn't supported on ladder
                slide portals.
                
                NOTE: You must tune either Climb Up Locations or Climb Down Locations, or both.
                """, location_start=_PortalBoneLocation.TunableFactory(description="""
                    The location at the bottom of the ladder where climbing up starts.
                    """), location_end=_PortalBoneLocation.TunableFactory(description="""
                    The location at the top of the ladder where climbing up ends.
                    """))), 'climb_down_locations': OptionalTunable(tunable=TunableTuple(description="""
                Location tunables for climbing down the ladder. Optional because fly up portals
                don't need to climb down.
                
                NOTE: You must tune either Climb Up Locations or Climb Down Locations, or both.
                """, location_start=_PortalBoneLocation.TunableFactory(description="""
                    The location at the top of the ladder where climbing down starts.
                    """), location_end=_PortalBoneLocation.TunableFactory(description="""
                    The location at the bottom of the ladder where climbing down ends.
                    """))), 'verify_tunable_callback': _verify_tunable_callback}

    def _get_additional_portal_location_flags(self):
        return PortalFlags.DEFAULT

    def _get_top_and_bottom_levels(self, obj):
        (top_level, bottom_level, _) = routing.get_ladder_levels_and_height(obj.id, obj.zone_id)
        return (top_level, bottom_level)

    def _get_blocked_alignment_flags(self, obj):
        return routing.get_blocked_ladder_portals(obj.id, obj.zone_id)

    def _get_ladder_portal_locations(self, obj):
        additional_portal_flags = self._get_additional_portal_location_flags()
        blocked_alignment_flags = self._get_blocked_alignment_flags(obj)
        if blocked_alignment_flags & PortalAlignment.get_bit_flag(self.portal_alignment):
            return [(None, None, None, None, PortalFlags.DEFAULT, None)]
        (top_level, bottom_level) = self._get_top_and_bottom_levels(obj)
        has_climb_down = self.climb_down_locations is not None
        has_climb_up = self.climb_up_locations is not None
        if not has_climb_up and not has_climb_down:
            logger.error('Portal {} has no climb up or down locations.', self)
        if has_climb_down:
            down_start = self.climb_down_locations.location_start(obj, override_level=top_level)
            down_end = self.climb_down_locations.location_end(obj, override_level=bottom_level)
            down_start_position = down_start.position
            down_start_routing_surface = routing.SurfaceIdentifier(obj.zone_id, top_level, down_start.routing_surface.type)
            down_end_routing_surface = routing.SurfaceIdentifier(obj.zone_id, bottom_level, down_end.routing_surface.type)
            if not has_climb_up:
                return [(Location(down_start_position, orientation=down_start.orientation, routing_surface=down_start_routing_surface), Location(down_end.position, orientation=down_end.orientation, routing_surface=down_end_routing_surface), None, None, additional_portal_flags, None)]
        if has_climb_up:
            up_start = self.climb_up_locations.location_start(obj, override_level=bottom_level)
            up_end = self.climb_up_locations.location_end(obj, override_level=top_level)
            up_end_position = up_end.position
            up_start_routing_surface = routing.SurfaceIdentifier(obj.zone_id, bottom_level, up_start.routing_surface.type)
            up_end_routing_surface = routing.SurfaceIdentifier(obj.zone_id, top_level, up_end.routing_surface.type)
            if not has_climb_down:
                return [(Location(up_start.position, orientation=up_start.orientation, routing_surface=up_start_routing_surface), Location(up_end_position, orientation=up_end.orientation, routing_surface=up_end_routing_surface), None, None, additional_portal_flags, None)]
        return [(Location(up_start.position, orientation=up_start.orientation, routing_surface=up_start_routing_surface), Location(up_end_position, orientation=up_end.orientation, routing_surface=up_end_routing_surface), Location(down_start_position, orientation=down_start.orientation, routing_surface=down_start_routing_surface), Location(down_end.position, orientation=down_end.orientation, routing_surface=down_end_routing_surface), additional_portal_flags, None)]

