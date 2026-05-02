# Decompiled with unpyc3
from __future__ import annotations
import collections
from native.animation import get_joint_transform_from_rig, get_joint_name_for_hash_from_rig
from objects.object_telemetry import send_object_slotted_telemetry
from sims4.repr_utils import standard_repr
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableReference, TunableSet, OptionalTunable, TunableList, TunableTuple
from sims4.tuning.tunable_base import ExportModes
from sims4.tuning.tunable_hash import TunableStringHash32
from sims4.utils import classproperty, Result
from singletons import EMPTY_SET, DEFAULT
from tag import TunableTags
import animation
import build_buy
import services
import sims4.localization
import sims4.log
import sims4.resources
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from _math import Vector3Immutable
    from objects.game_object import GameObject
    from sims.sim import Sim
    from typing import *
logger = sims4.log.Logger('Slots')

class PlacementHeight:
    RANGES = TunableList(description="""
        A sorted list of ranges defining placement height parameters for use in ASMs
        """, tunable=TunableTuple(parameter=Tunable(description="""
                The ASM parameter corresponding to this height range.
                """, tunable_type=str, default=None), upper_bound=Tunable(description="""
                The upper bound of the range defining this height interval.
                """, tunable_type=float, default=0)))

class SlotHeight:
    RANGES = TunableList(description="""
        A sorted list of ranges defining surface height parameters for use in ASMs.
        """, tunable=TunableTuple(parameter=Tunable(description="""
                The ASM parameter corresponding to this height range.
                """, tunable_type=str, default=None), upper_bound=Tunable(description="""
                The upper bound of the range defining this height interval.
                """, tunable_type=float, default=0)))

class SlotTypeReferences:
    SIT_EAT_SLOT = TunableReference(description="""
        A reference to the SIT_EAT SlotType.
        """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE))

class DecorativeSlotTuning:
    DECORATIVE_SLOT_TYPES = TunableList(TunableReference(services.get_instance_manager(sims4.resources.Types.SLOT_TYPE)), description='The list of gameplay-only slot types. There must be an entry for each possible decorative slot size.')
    _NO_SLOTS = EMPTY_SET
    _SIZE_GROUP = 8

    @classmethod
    def get_slot_types_for_object(cls, deco_size):
        if deco_size == 0:
            return cls._NO_SLOTS
        deco_size -= 1
        if deco_size < cls._SIZE_GROUP:
            return frozenset(cls.DECORATIVE_SLOT_TYPES[deco_size:cls._SIZE_GROUP])
        return frozenset(cls.DECORATIVE_SLOT_TYPES[deco_size:])

    @classmethod
    def get_slot_types_for_slot(cls, deco_size):
        if deco_size == 0:
            return cls._NO_SLOTS
        deco_size -= 1
        if deco_size < cls._SIZE_GROUP:
            return frozenset(cls.DECORATIVE_SLOT_TYPES[:deco_size + 1])
        return frozenset(cls.DECORATIVE_SLOT_TYPES[cls._SIZE_GROUP:deco_size + 1])

    @classmethod
    def slot_types_are_all_decorative(cls, slot_types):
        if not slot_types:
            return False
        elif not slot_types.issubset(cls.DECORATIVE_SLOT_TYPES):
            return False
        return True

def _get_object_position(obj:'GameObject') -> 'Optional[Vector3Immutable]':
    if obj.is_in_inventory():
        return
    if obj.parent_slot is not None:
        position = obj.parent_slot.position
    else:
        position = obj.position
    return position

def _calculate_surface_height_for_object_at_position(obj:'GameObject', position:'Vector3Immutable', sim:'Optional[Sim]'=None) -> 'float':
    routing_surface = sim.routing_surface if sim is not None else obj.routing_surface
    terrain_height = services.terrain_service.terrain_object().get_routing_surface_height_at(position.x, position.z, routing_surface)
    height = position.y - terrain_height
    return height

def get_surface_height_parameter_for_height(height:'float') -> 'str':
    for height_range in SlotHeight.RANGES:
        if height <= height_range.upper_bound:
            break
    return height_range.parameter

def get_surface_height_parameter_for_object(obj:'GameObject', sim:'Optional[Sim]'=None) -> 'str':
    position = _get_object_position(obj)
    if position is None:
        return 'inventory'
    height = _calculate_surface_height_for_object_at_position(obj, position, sim)
    return get_surface_height_parameter_for_height(height)

def get_placement_height_parameter_for_height(height:'float') -> 'str':
    for height_range in PlacementHeight.RANGES:
        if height <= height_range.upper_bound:
            break
    return height_range.parameter

def get_placement_height_parameter_for_object(obj:'GameObject', sim:'Optional[Sim]'=None) -> 'str':
    position = _get_object_position(obj)
    if position is None:
        return 'inventory'
    height = _calculate_surface_height_for_object_at_position(obj, position, sim)
    return get_placement_height_parameter_for_height(height)

def get_slot_type_for_bone_name_hash(bone_name_hash):
    for slot_type in services.get_instance_manager(sims4.resources.Types.SLOT_TYPE).types.values():
        if slot_type.bone_name_hash == bone_name_hash:
            return slot_type

def get_slot_type_set_from_key(key):
    if key.instance:
        return services.get_instance_manager(sims4.resources.Types.SLOT_TYPE_SET).get(key)

class SlotType(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE)):
    INSTANCE_TUNABLES = {'bone_name_hash': OptionalTunable(tunable=TunableStringHash32(description="""
                  The name of the bone this slot is associated to.
                  """, default=None), enabled_name='referenced_by_animation', disabled_name='not_referenced_by_animation'), 'implies_owner_object_is_surface': Tunable(description="""
            This should be checked if the existence of this slot type on an
            object means that object will under some circumstances need to be 
            considered a surface. Surfaces are usually used as additional 
            actors in ASMs (for instance, the eat ASM has a table actor in 
            addition to the sitTemplate/chair and sim).
            
            Generally speaking, this should be checked when a sim might need to
            interact with this slot. Examples are food slots, deco slots sims
            can put things into, and similar.
            
            This should not be checked when a slot is used only for build-buy 
            or is un-interactable. Examples are slots for chairs (unless we add
            the ability for sims to place chairs), slots for modular furniture,
            and deco(rative) slots that are not sim-interactable.
            """, tunable_type=bool, default=True), 'implies_slotted_object_has_surface': Tunable(description="""
            This should be checked if the owner of this slot should be 
            considered a surface for any object using this SlotType. \"Using\" in
            this case means that the SlotType sets of the slotted object and
            the RuntimeSlot it is placed in both continue this SlotType.
            
            If an object shares multiple SlotTypes with the RuntimeSlot it is 
            placed in, only one of those SlotTypes need imply \"has_surface\" for
            it to be true.
            
            Objects that cannot support surfaces (such as non-posture-graph
            objects) will ignore this tuning.
            """, tunable_type=bool, default=True), 'implies_owner_object_is_routable_terrain': Tunable(description="""
            This should be checked if the owner of this slot should be considered terrain for routing purposes.
            
            e.g. a 1x1 slot of the treehouse with a violin slotted in.
            """, tunable_type=bool, default=False), 'shared_slot_object_tags': TunableTags(description="""
            For the purpose of interaction constraints expecting an object in a specific slottype , any object
            with one of the specified tags will be treated as slotted into all the slots of this type 
            that share the same position across all the parts of an object.
    
            e.g. a cut cake interaction requiring the cake in a animationSlot_SitShared will work on parts
            1, 7, and 8 even though the cake is slotted into the slot in part 8 because the slots all
            share the same position, and the cakes have the appropriate tag.
            """), 'use_as_joint': Tunable(description="""
            If enabled, hash of the slot name will also be used as joint hash when a child is added to the slot.
            e.g. ceramic on a pottery wheel should rotate with it's parent slot.
            """, tunable_type=bool, default=False)}

    @classproperty
    def slot_type(cls):
        return cls

    def __repr__(self):
        return '<SlotType: {} {}>'.format(type(self).__name__, self.bone_name_hash)

    def __str__(self):
        return '{}: {}'.format(type(self).__name__, self.bone_name_hash)

    @classproperty
    def is_deco_slot(cls):
        return cls.slot_type in DecorativeSlotTuning.DECORATIVE_SLOT_TYPES

class SlotTypeSet(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE_SET)):
    INSTANCE_TUNABLES = {'slot_types': TunableSet(TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE)), export_modes=ExportModes.All, description='The slot types comprising this set.'), 'search_radius': Tunable(float, 0.5, description='Number of meters to search for co-located slots with different orientations.', export_modes=ExportModes.All), 'user_facing': Tunable(description="""
                             True if this slot will be available for slotting 
                             objects by the player through livedrag or Build 
                             buy.  
                             False if its only through gameplay interactions.
                             """, tunable_type=bool, default=True, export_modes=ExportModes.All), 'prevent_sibling_intersection': Tunable(description="""
                             True if objects slotted to this slot should not follow
                             the normal rule of blindly allowing intersections with
                             other objects slotted to the same parent at different heights.
                             """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'allow_distant_relative_intersection': Tunable(description="""
                             True if objects slotted to this slot should be allowed to
                             overlap with other objects that are slotted to a common ancestor,
                             or slotted to something slotted to a common ancestor, etc.
                             """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'custom_error_text': sims4.localization.TunableLocalizedString(description="""
                             Override error text to display if an object fails placement due to not matching this slot
                             """, allow_none=True, export_modes=ExportModes.All), 'parent_snaps_to_child': Tunable(description="""
                             True if, when the user picks up and moves an object with this slot around, the parent will snap
                             to available nearby unslotted children. The child is slotted to the parent in-place (not moved)
                             """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'dont_propagate_ops': Tunable(description="""
                             True if object operations performed on the parent should not transfer to children slotted to this
                             slot. EG: If the parent is deleted or moved, the child is simply unparented and remains on the lot in place.
                             """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'force_full_footprint_checks': Tunable(description="""
                             True if the object being slotted needs to do full footprint checks with the parent, children, siblings and environment..
                             """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'client_only_parenting': Tunable(description="""
                             True if the object being slotted should bypass much of the server side parenting and hierarchy as possible..
                             """, tunable_type=bool, default=False, export_modes=ExportModes.All)}

class RuntimeSlot(collections.namedtuple('_RuntimeSlot', ('owner', 'slot_name_hash', 'slot_types', 'send_telemetry'))):

    @property
    def children(self):
        children = []
        for child in self.owner.children:
            if self.slot_name_hash == (child.location.slot_hash or child.location.joint_name_hash):
                children.append(child)
        return children

    @property
    def empty(self):
        return not bool(self.children)

    @property
    def decorative(self):
        return DecorativeSlotTuning.slot_types_are_all_decorative(self.slot_types)

    @property
    def location(self):
        joint_transform = get_joint_transform_from_rig(self.owner.rig, self.slot_name_hash)
        return sims4.math.Location(joint_transform, None, parent=self.owner, slot_hash=self.slot_name_hash)

    @property
    def transform(self):
        return self.location.world_transform

    @property
    def position(self):
        return self.transform.translation

    @property
    def routing_surface(self):
        if self.owner.provided_routing_surface is not None:
            return self.owner.provided_routing_surface
        return self.owner.routing_surface

    def get_slot_height_and_parameter(self, sim):
        position = self.position
        terrain_height = services.terrain_service.terrain_object().get_routing_surface_height_at(position.x, position.z, sim.routing_surface)
        height = position.y - terrain_height
        return (height, get_surface_height_parameter_for_height(height))

    def add_child(self, child, joint_name_or_hash=None):
        if joint_name_or_hash is None:
            child.set_parent(self.owner, self.location.transform, slot_hash=self.slot_name_hash)
        elif self.owner.is_sim:
            child.set_parent(self.owner, joint_name_or_hash=joint_name_or_hash)
        else:
            child.set_parent(self.owner, joint_name_or_hash=joint_name_or_hash, slot_hash=self.slot_name_hash)
        if self.send_telemetry:
            send_object_slotted_telemetry(child, self.owner, self.slot_name_or_hash)

    @property
    def is_enabled(self):
        return self.slot_name_hash not in self.owner.get_disabled_slot_hashes()

    def is_valid_for_placement(self, *, obj=DEFAULT, definition=DEFAULT, objects_to_ignore=DEFAULT):
        if obj is DEFAULT:
            obj = None
        elif obj in animation.posture_manifest._NOT_SPECIFIC_ACTOR:
            return Result(False, 'Cannot test placement for a non specific actor obj: {}'.format(obj))
        if definition is DEFAULT:
            definition = obj.definition
        if objects_to_ignore is DEFAULT:
            objects_to_ignore = None
        (result, errors) = build_buy.test_location_for_object(obj, definition.id, self.location, objects_to_ignore)
        return Result(result, errors)

    @property
    def slot_name_or_hash(self):
        if not self.slot_name_hash:
            return '(ROOT)'
        try:
            slot_name_or_hash = get_joint_name_for_hash_from_rig(self.owner.rig, self.slot_name_hash)
        except KeyError:
            slot_name_or_hash = '{:#010x}'.format(self.slot_name_hash)
        return slot_name_or_hash

    def is_deco_slot(self):
        for slot_type in self.slot_types:
            if not slot_type.is_deco_slot:
                return False
        return True

