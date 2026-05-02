# Decompiled with unpyc3
from _math import Transform, Vector3
from routing import SurfaceType
from routing.portals.portal_data_base import _PortalTypeDataBase
from routing.portals.portal_location import _PortalLocation, _PortalBoneLocation
from routing.portals.portal_tuning import PortalType
from sims4.tuning.tunable import TunableList, TunableTuple, Tunable, OptionalTunable, TunableVariant
import routing
import services
import sims4

class PortalLocationVariant(TunableVariant):

    def __init__(self, description='The location of the portal.', **kwargs):
        super().__init__(description=description, location=_PortalLocation.TunableFactory(description="""
                The offset.
                """, locked_args={'orientation': None}), bone_name=_PortalBoneLocation.TunableFactory(description="""
                The bone location.
                """), default='location', **kwargs)

class _PortalTypeDataLocomotion(_PortalTypeDataBase):
    FACTORY_TUNABLES = {'object_portals': TunableList(description="""
            List of entry and exit location points that will define the entry
            and exit portal to and from this object.
            """, tunable=TunableTuple(description="""
                Pair of exit and entry portal locations.
                """, location_entry=PortalLocationVariant(description='The entry portal'), location_exit=PortalLocationVariant(description='The exit portal'), is_bidirectional=Tunable(description="""
                    If checked, then a portal with the same exact properties is
                    created from the exit location to the entry location.
                    
                    If unchecked, then only one portal is created: from the
                    entry location to the exit location.
                    """, tunable_type=bool, default=True))), 'bidirectional_portal_offset': OptionalTunable(description="""
            If enabled, portals defined on this object, will have an offset
            applied to the entry portal of bidirectional portals. 
            The offset will be applied only to the object surface point of the
            entry portal created by bidirectional portals.
            For example: If you make a bidirectional portal from ground to a 
            counter, the point on the counter for the entry portal will have
            an offset applied.
            This way, portals can be generated for Sims like Cats, where the 
            entry point should have a small difference to the exit due 
            animation constraints.
            """, tunable=Tunable(description="""
                Offset in meters that will be applied to the entry portal.
                """, tunable_type=float, default=0.1)), '_height_tolerance': TunableVariant(description="""
            Define the maximum height between the portal points and the object's
            location. If either the portal entry point or the portal exit point
            is at a location whose y position differs by more than this amount
            from the object's, the portal is not created.
            """, locked_args={'no_tolerance': 0.1, 'allow_step_foundation': 0.26, 'unlimited': None}, default='no_tolerance'), '_require_los': Tunable(description="""
            If checked, portals are created only if the segment between them
            does not intersect other objects or a wall. If unchecked, no such
            restriction exists.
            
            This should be unchecked on portals that are meant to be traversed
            through a wall, e.g. a door.
            """, tunable_type=bool, default=True)}

    @property
    def portal_type(self):
        return PortalType.PortalType_Walk

    @property
    def requires_los_between_points(self):
        return self._require_los

    def get_portal_duration(self, portal_instance, is_mirrored, walkstyle, age, gender, species):
        return 0

    def _get_offset_positions(self, there_entry, there_exit, angle):
        if self.bidirectional_portal_offset is not None and there_entry.routing_surface.type == SurfaceType.SURFACETYPE_OBJECT:
            entry_exit = there_exit.position - there_entry.position
            unit_vector = sims4.math.vector_normalize(entry_exit)
            modified_position = Vector3(there_entry.position.x + unit_vector.x*self.bidirectional_portal_offset, there_entry.position.y, there_entry.position.z + unit_vector.z*self.bidirectional_portal_offset)
            return routing.Location(modified_position, sims4.math.angle_to_yaw_quaternion(angle), routing_surface=there_entry.routing_surface)
        return there_entry

    def _is_object_routing_surface_overlap(self, portal_position, obj):
        if portal_position.routing_surface.type != routing.SurfaceType.SURFACETYPE_OBJECT:
            return False
        return obj.is_routing_surface_overlapped_at_position(portal_position.position)

    def get_portal_locations(self, obj):
        locations = []
        for portal_entry in self.object_portals:
            there_entry = portal_entry.location_entry(obj)
            there_exit = portal_entry.location_exit(obj)
            if not self.is_offset_from_object(there_entry, obj, self._height_tolerance):
                if self.is_offset_from_object(there_exit, obj, self._height_tolerance):
                    continue
                if not self._is_object_routing_surface_overlap(there_entry, obj):
                    if self._is_object_routing_surface_overlap(there_exit, obj):
                        continue
                    entry_angle = sims4.math.vector3_angle(there_exit.position - there_entry.position)
                    there_entry.transform = Transform(there_entry.position, sims4.math.angle_to_yaw_quaternion(entry_angle))
                    exit_angle = sims4.math.vector3_angle(there_entry.position - there_exit.position)
                    there_exit.transform = Transform(there_exit.position, sims4.math.angle_to_yaw_quaternion(exit_angle))
                    if portal_entry.is_bidirectional:
                        offset_entry = self._get_offset_positions(there_entry, there_exit, entry_angle)
                        offset_exit = self._get_offset_positions(there_exit, there_entry, exit_angle)
                        if not self._is_object_routing_surface_overlap(offset_entry, obj) and not self._is_object_routing_surface_overlap(offset_exit, obj):
                            locations.append((offset_entry, offset_exit, there_exit, there_entry, 0, None))
                            locations.append((there_entry, there_exit, None, None, 0, None))
                    else:
                        locations.append((there_entry, there_exit, None, None, 0, None))
        return locations

