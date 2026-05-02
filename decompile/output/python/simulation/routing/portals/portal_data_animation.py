# Decompiled with unpyc3
from _math import Transform
from protocolbuffers import Routing_pb2 as routing_protocols
import build_buy
import services
import sims4
import sims4.math
from animation import get_throwaway_animation_context
from animation.animation_utils import StubActor
from animation.arb import Arb
from animation.asm import create_asm
from animation.locked_params import LockedParamCategory, LockedParamsContext, can_log_asm_parameters
from routing import Location
from routing.portals.portal_data_base import _PortalTypeDataBase
from routing.portals.portal_location import _PortalBoneLocation
from routing.portals.portal_tuning import PortalType
from sims4.tuning.tunable import TunableReference, Tunable, TunableTuple, OptionalTunable, TunableVariant
PORTAL_ANIMATION = 0
PORTAL_BONES = 1
PORTAL_ONE_WAY_ONLY = 2

class _PortalTypeDataAnimation(_PortalTypeDataBase):
    FACTORY_TUNABLES = {'animation_element': TunableReference(description="""
            The animation to play when a Sim traverses this portal.
            """, manager=services.get_instance_manager(sims4.resources.Types.ANIMATION)), 'requires_los_between_entry_and_exit': Tunable(description="""
            If checked, this portal will only be valid if there is LOS between
            the entry and exit points. If unchecked, LOS is not required.
            """, tunable_type=bool, default=True), 'requires_height_check': Tunable(description="""
            If checked, We will check height between the portal points and the object's location. 
            If either the portal entry point or the portal exit point is at a location whose y 
            position differs by more than portal_height_offset_threshold from the object's, 
            the portal is not created. 
            Portal_height_offset_threshold is tuned at Native Build Buy Tuning.
            """, tunable_type=bool, default=False), 'go_there_locations': OptionalTunable(tunable=TunableTuple(description="""
                Location tunables for entering through the portal. Talk to your GPE partner if you're unsure which direction is which. 
                """, there_start=_PortalBoneLocation.TunableFactory(description="""
                    The location where entering through the portal starts.
                    """), there_end=_PortalBoneLocation.TunableFactory(description="""
                    The location where entering through the portal ends.
                    """)), disabled_name='use_animation_boundaries', enabled_name='use_bone_locations'), 'go_back_locations': TunableVariant(description="""
                Location tunables for exiting through the portal. Talk to your GPE partner if you're unsure which direction is which.""", animation_back_portal=TunableTuple(description="""
                Location tunables for exiting through the portal using animation constraints. Talk to your GPE partner if you're unsure which direction is which.
                """, locked_args={'option': PORTAL_ANIMATION}), bone_back_portal=TunableTuple(description="""
                Location tunables for exiting through the portal using bones. Talk to your GPE partner if you're unsure which direction is which.
                """, back_start=_PortalBoneLocation.TunableFactory(description="""
                    The location where exiting through the portal starts.
                    """), back_end=_PortalBoneLocation.TunableFactory(description="""
                    The location where exiting through the portal ends.
                    """), locked_args={'option': PORTAL_BONES}), one_way_only=TunableTuple(description="""
                    Ignores the back portal and makes this object one way only.""", locked_args={'option': PORTAL_ONE_WAY_ONLY}), default='animation_back_portal')}

    @property
    def portal_type(self):
        return PortalType.PortalType_Animate

    @property
    def requires_los_between_points(self):
        return self.requires_los_between_entry_and_exit

    def _get_arb(self, actor, obj, *, is_mirrored):
        arb = Arb()
        asm = create_asm(self.animation_element.asm_key, context=get_throwaway_animation_context())
        asm.set_actor(self.animation_element.actor_name, actor)
        asm.set_actor(self.animation_element.target_name, obj)
        if can_log_asm_parameters():
            param_context = LockedParamsContext(LockedParamCategory.PORTAL, str(obj), 'Set by whether this is a back portal')
        else:
            param_context = None
        asm.set_logged_parameter('isMirrored', is_mirrored, context=param_context)
        self.animation_element.append_to_arb(asm, arb)
        return arb

    def add_portal_data(self, actor, portal_instance, is_mirrored, walkstyle):
        arb = self._get_arb(actor, portal_instance.obj, is_mirrored=is_mirrored)
        op = routing_protocols.RouteAnimateData()
        op.arb_data = arb._bytes()
        node_data = routing_protocols.RouteNodeData()
        node_data.type = routing_protocols.RouteNodeData.DATA_ANIMATE
        node_data.data = op.SerializeToString()
        return node_data

    def get_portal_duration(self, portal_instance, is_mirrored, walkstyle, age, gender, species):
        actor = StubActor(1, species=species)
        arb = self._get_arb(actor, portal_instance.obj, is_mirrored=is_mirrored)
        (_, duration, _) = arb.get_timing()
        return duration

    def get_portal_locations(self, obj):
        locations = []
        actor = StubActor(1)
        if self.go_there_locations is None:
            (there_entry, there_exit) = self._set_animation_portal(actor, obj, False)
        else:
            there_entry = self.go_there_locations.there_start(obj)
            there_exit = self.go_there_locations.there_end(obj)
        if self.go_back_locations.option == PORTAL_ANIMATION:
            (back_entry, back_exit) = self._set_animation_portal(actor, obj, True)
        elif self.go_back_locations.option == PORTAL_BONES:
            back_entry = self.go_back_locations.back_start(obj)
            back_exit = self.go_back_locations.back_end(obj)
        if not (self.requires_height_check and self.is_offset_from_object(there_entry, obj, build_buy.get_portal_height_offset_threshold())) and not self.is_offset_from_object(there_exit, obj, build_buy.get_portal_height_offset_threshold()):
            if self.go_back_locations.option != PORTAL_ONE_WAY_ONLY:
                locations.append((there_entry, there_exit, back_entry, back_exit, 0, None))
            else:
                locations.append((there_entry, there_exit, None, None, 0, None))
        return locations

    def _set_animation_portal(self, actor, obj, isMirrored):
        arb = self._get_arb(actor, obj, is_mirrored=isMirrored)
        boundary_condition = arb.get_boundary_conditions(actor)
        entry_loc = Transform.concatenate(boundary_condition.pre_condition_transform, obj.transform)
        entry_loc = Location(entry_loc.translation, orientation=entry_loc.orientation, routing_surface=obj.routing_surface)
        exit_loc = Transform.concatenate(boundary_condition.post_condition_transform, obj.transform)
        exit_loc = Location(exit_loc.translation, orientation=exit_loc.orientation, routing_surface=obj.routing_surface)
        return (entry_loc, exit_loc)

