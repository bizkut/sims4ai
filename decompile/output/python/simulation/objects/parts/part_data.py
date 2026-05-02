# Decompiled with unpyc3
import enum
import postures
from collections import OrderedDict
import copy
import services
from animation.tunable_animation_overrides import TunableAnimationOverrides
from objects.components.state_references import TunableStateValueReference
from sims4.localization import TunableLocalizedString
from sims4.resources import Types
from sims4.tuning.geometric import TunableVector2
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableList, OptionalTunable, Tunable, TunableMapping, TunableEnumEntry, TunableEnumFlags, TunableTuple, TunableSet, TunableReference, TunableRange
from sims4.tuning.tunable_base import TunableBase
import sims4.log
from sims4.tuning.tunable_hash import TunableStringHash32
from sims4.utils import constproperty
from singletons import EMPTY_SET
logger = sims4.log.Logger('Parts')

class PartAdjacency(enum.Int):
    IDENTITY = 0
    LEFT = 1
    RIGHT = 2

class _PartData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'part_definition': TunableReference(description="""
            The part definition associated with this part instance.
            
            The part definition defines supported postures and interactions,
            disallowed buffs and portal data.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_PART), class_restrictions=('ObjectPart',), pack_safe=True), 'disabling_states': TunableList(description="""
            A list of state values which, if active on this object, will
            disable this part.
            """, tunable=TunableStateValueReference(pack_safe=True)), 'disabling_model_suite_indices': TunableList(description="""
            A list of model suite \"state indices\" which, if active on
            this object, will disable this part.
            """, tunable=TunableRange(tunable_type=int, default=0, minimum=0)), 'adjacent_parts': TunableList(description="""
            The parts that are adjacent to this part. You must reference a part
            that is tuned in this mapping.
            
            An empty list indicates that no part is adjacent to this part.
            """, tunable=Tunable(tunable_type=str, default=None), unique_entries=True), 'overlapping_parts': TunableList(description="""
            The parts that are unusable when this part is in use. You must
            reference a part that is tuned in this mapping.
            """, tunable=Tunable(tunable_type=str, default=None), unique_entries=True), 'parts_to_transition_costs_modifier': TunableMapping(description="""
            The costs modifier of transition between parts of an object. 
            This modifier will be applied in addition to module tuning 
            INNER_NON_MOBILE_TO_NON_MOBILE_COINCIDENT_COST or 
            INNER_NON_MOBILE_TO_NON_MOBILE_COST.
            It is applied only between non-mobile to non-mobile posture transition. 
            Nice to have it if you want to modify transition costs between parts of an object.
            
            Warning: the calculated transition cost will be clamped to 
            MIN_INNER_NON_MOBILE_TO_NON_MOBILE_COST
            if this modifier makes the transition cost valued zero or negative.
            """, key_name='target part', key_type=Tunable(description="""
                The reference string to the target part.
                """, tunable_type=str, default=None), value_name='modifier', value_type=Tunable(description="""
                The cost modifier of transition, default to 0. positive
                if you want greater transition cost, negative it you
                want smaller transition cost.
                """, tunable_type=float, default=0)), 'subroot_index': OptionalTunable(description="""
            If enabled, this part will have a subroot index associated with it.
            This will affect the way Sims animate, i.e. they will animate
            relative to the position of the part, not relative to the object.
            """, tunable=Tunable(description="""
                The subroot suffix associated with this part.
                """, tunable_type=int, default=0, needs_tuning=False), enabled_by_default=True), 'anim_overrides': TunableAnimationOverrides(description="""
            Animation overrides for this part.
            """), 'is_mirrored': OptionalTunable(description="""
            Specify whether or not solo animations played on this part
            should be mirrored or not.
            """, tunable=Tunable(description="""
                If checked, mirroring is enabled. If unchecked,
                mirroring is disabled.
                """, tunable_type=bool, default=False)), 'forward_direction_for_picking': TunableVector2(description="""
            When you click on the object this part belongs to, this offset will
            be applied to this part when determining which part is closest to
            where you clicked.
            
            By default, the object's forward vector will be used. It should only
            be necessary to tune this value if multiple parts overlap at the
            same location (e.g. the single bed).
            """, default=TunableVector2.DEFAULT_Z, x_axis_name='x', y_axis_name='z'), 'disable_sim_aop_forwarding': Tunable(description="""
            If checked, Sims using this specific part will never forward
            AOPs.
            """, tunable_type=bool, default=False), 'disable_child_aop_forwarding': Tunable(description="""
            If checked, objects parented to this specific part will
            never forward AOPs.
            """, tunable_type=bool, default=False), 'restrict_autonomy_preference': Tunable(description="""
            If checked, this specific part can be used for use only autonomy preference
            restriction.
            """, tunable_type=bool, default=False), 'name': OptionalTunable(description="""
            Name of this part.  For use if the part name needs to be surfaced
            to the player.  (i.e. when assigning sim to specific side of bed.)
            """, tunable=TunableLocalizedString()), 'additional_part_posture_cost': Tunable(description="""
            A float that is added to the total cost of postures targeting this 
            part. A positive number will make this part more costly during 
            posture scoring, while a negative number will make this part more 
            preferable.
            """, tunable_type=float, default=0.0), 'current_body_target_cost_bonus': Tunable(description="""
            A float that is added to the cost of transitioning to this part
            if the sim's body target is currently this part. Negative numbers 
            will make this part more preferable, while positive numbers will
            make it less preferable.
            """, tunable_type=float, default=0.0), 'posture_transition_target_tag': OptionalTunable(description="""
            If enabled, a tag to apply to this part so that it is taken into
            account for posture transition preference scoring.  For example, 
            you could tune this part to be a DINING_SURFACE.  Any SI that is 
            set up to have posture preference scoring can override the score 
            for any objects/parts that are tagged with DINING_SURFACE.
    
            For a more detailed description of how posture preference scoring
            works, see the posture_target_preference tunable field description
            in SuperInteraction.
            """, tunable=TunableEnumEntry(tunable_type=postures.PostureTransitionTargetPreferenceTag, default=postures.PostureTransitionTargetPreferenceTag.INVALID))}

    @constproperty
    def is_old_part_data():
        return False

class TunablePartDataMapping(TunableMapping):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, key_type=Tunable(description="""
                A unique, arbitrary identifier for this part. Use this to define
                adjacent and overlapping parts.
                """, tunable_type=str, default=None), value_type=_PartData.TunableFactory(), **kwargs)

    @property
    def export_class(self):
        return 'TunableMapping'

    def load_etree_node(self, node, source, expect_error):
        value = super().load_etree_node(node, source, expect_error)
        value = OrderedDict(sorted(value.items()))
        index_map = {k: i for (i, k) in enumerate(value)}
        values = []
        for (k, v) in value.items():
            v = copy.copy(v)
            adjacent_parts = tuple(index_map[i] for i in v.adjacent_parts if i in index_map)
            setattr(v, 'adjacent_parts', adjacent_parts)
            overlapping_parts = tuple(index_map[i] for i in v.overlapping_parts if i in index_map)
            setattr(v, 'overlapping_parts', overlapping_parts)
            values.append(v)
        return tuple(values)

    def invoke_callback(self, instance_class, tunable_name, source, value):
        if not self._has_callback:
            return
        TunableBase.invoke_callback(self, instance_class, tunable_name, source, value)
        if value is not None:
            template = self._template.tunable_items['value']
            for tuned_value in value:
                template.invoke_callback(instance_class, tunable_name, source, tuned_value)

    def invoke_verify_tunable_callback(self, instance_class, tunable_name, source, value):
        if not self._has_verify_tunable_callback:
            return
        TunableBase.invoke_verify_tunable_callback(self, instance_class, tunable_name, source, value)
        if value is not None:
            template = self._template.tunable_items['value']
            for tuned_value in value:
                template.invoke_verify_tunable_callback(instance_class, tunable_name, source, tuned_value)

class DynamicPartData(_PartData):
    FACTORY_TUNABLES = {'adjacent_parts_by_direction': TunableMapping(description="""
            Parts, defined by their direction relative to the piece providing this part, that are adjacent.
            This is used to dynamically define adjacent parts of an object that consists of modular pieces.
            
            Dynamic parts can not be considered adjacent in gameplay unless EXPLICITLY defined here.
            """, key_type=TunableEnumEntry(description="""
                The adjacency of the pieces relative to the current piece.
                e.g. a Sit is adjacent to Sit to the left and right of it to support scoots. 
                Sit is also adjacent to a NapLeft or NapRight within the same piece. 
                """, tunable_type=PartAdjacency, default=PartAdjacency.IDENTITY), value_type=TunableSet(description="""
                The keys that are adjacent in this direction.
                """, tunable=TunableStringHash32(description="""
                    The key that the part must have.
                    """))), 'overlapping_parts_by_direction': TunableMapping(description="""
            Parts, defined by their direction relative to the piece providing this part, that overlap with this part.
            This is used to dynamically define overlapping parts of an object that consists of modular pieces.
            """, key_type=TunableEnumEntry(description="""
                The adjacency of the pieces relative to the current piece.
                e.g. a Sit will overlap with any other part that needs to use use the part on which it is situated.
                """, tunable_type=PartAdjacency, default=PartAdjacency.IDENTITY, invalid_enums=(PartAdjacency.IDENTITY,)), value_type=TunableTuple(distant_overlaps=TunableSet(description="""
                    In some cases, parts may be further away from each other, this allows an additional overlap of parts
                    that are not directly adjacent to each other.
                    
                    e.g. 
                    - NapRight_0 will take up the spot to the right of it.
                    - NapLeft_2 will take up the spot to the left of it.
                    There is no guarantee that there is a part to the direct right of NapRight_0, nor a part
                    directly to the left of NapLeft_2 that can be mutually reserved. (corner pieces) 
                    This allows us to tune parts that are 2 units away from it in adjacency. 
                    """, tunable=TunableStringHash32()), overlapping_parts=TunableSet(description="""
                    The keys that are overlapping in this direction.
                    """, tunable=TunableStringHash32(description="""
                        The key that the part must have.
                        """)))), 'required_adjacencies': TunableSet(description="""
            In order for this part to exist, it must have a pieces all of the provided directions.
            """, tunable=TunableEnumEntry(tunable_type=PartAdjacency, default=PartAdjacency.IDENTITY, invalid_enums=(PartAdjacency.IDENTITY,))), 'disabling_adjacencies': TunableList(description="""
            This part is not generated if adjacencies matching any of the provided adjacency sets exist. 
            """, tunable=TunableSet(description="""
                A set of adjacencies that cannot exist in order for this part to be created.
                e.g. a corner sofa piece cannot have a 'Sit' part if it has two pieces connected to it since we don't
                support sitting/scooting to the corner. 
                """, tunable=TunableEnumEntry(tunable_type=PartAdjacency, default=PartAdjacency.IDENTITY, invalid_enums=(PartAdjacency.IDENTITY,)))), 'provided_container_super_affordances': TunableList(description="""
            When this part is generated for its container object, these affordances will be available on it.
            
            For example, sectional sofas may be built in such a way that having a part a Sim can nap on just does
            not exist.  So for sectional sofas, nap related affordances would be defined here for nap-providing parts
            rather than directly on the sectional sofa object's super affordance tuning.
            """, tunable=TunableReference(description="""
                A super affordance on this object that can be run during preroll.
                """, manager=services.get_instance_manager(Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True), unique_entries=True), 'locked_args': {'adjacent_parts': EMPTY_SET, 'overlapping_parts': EMPTY_SET}}

