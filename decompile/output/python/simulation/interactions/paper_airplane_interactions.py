# Decompiled with unpyc3
from __future__ import annotations
from interactions import ParticipantType
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from elements import Element
    from objects.script_object import ScriptObject
    from protocolbuffers.Math_pb2 import Transform
    from sims.sim import Sim
    from typing import *
from interactions.constraints import JigConstraint, Anywhere
from native.animation.arb import ClipEventType
from sims4.utils import flexmethod
import element_utils
import interactions.base.immediate_interaction
import interactions.base.super_interaction
import interactions.utils.outcome_enums
import sims4.collections
import sims4.localization
import sims4.log
import sims4.tuning.tunable
SCRIPT_EVENT_ID_SNAP = 101
logger = sims4.log.Logger('Throw Paper Airplane', default_owner='micfisher')

class ThrowPaperAirplaneSuperInteraction(interactions.base.super_interaction.SuperInteraction):

    def __init__(self, aop, context, *args, exit_functions=(), force_inertial=False, additional_post_run_autonomy_commodities=None, **kwargs):
        super().__init__(aop, context, *args, *(exit_functions, force_inertial, additional_post_run_autonomy_commodities), **kwargs)
        self._plane_relative_end_transform = None
        self.animation_handler = None

    def set_plane_transform(self, plane_transform:'Transform') -> 'None':
        self._plane_relative_end_transform = plane_transform

    @classmethod
    def _verify_tuning_callback(cls):
        super()._verify_tuning_callback()
        for constraints in cls._constraints.get(ParticipantType.Actor, ()):
            for constraint in constraints:
                if isinstance(constraint.value, JigConstraint):
                    return
        logger.error('Throw paper airplane requires a jig constraint to be tuned.')

    @flexmethod
    def _constraint_gen(cls, inst, sim:'Sim', target:'ScriptObject | None', *args, **kwargs) -> 'None':
        inst_or_cls = inst if inst is not None else cls
        if inst:
            for constraint in super(__class__, inst_or_cls)._constraint_gen(sim, target, *args, **kwargs):
                if isinstance(constraint, JigConstraint):
                    plane_transform = constraint._jig_definition.get_slots_resource(0).get_slot_transform_by_index(sims4.ObjectSlots.SLOT_CONTAINMENT, 0)
                    inst.set_plane_transform(plane_transform)
                yield constraint
        else:
            for constraint in super(__class__, inst_or_cls)._constraint_gen(sim, target, *args, **kwargs):
                yield constraint

    def build_basic_elements(self, sequence:'Element'=(), **kwargs) -> 'Element':
        sequence = super().build_basic_elements(sequence=sequence, **kwargs)
        sequence = element_utils.build_critical_section_with_finally(self._interaction_start, sequence, self._interaction_end)
        return sequence

    def _interaction_start(self, _:'Any') -> 'None':
        self.animation_handler = self.animation_context.register_event_handler(self.set_plane_final_position, ClipEventType.Script, handler_id=SCRIPT_EVENT_ID_SNAP)

    def _interaction_end(self, _:'Any') -> 'None':
        self.animation_handler.release()
        self.animation_handler = None

    def set_plane_final_position(self, _:'Any') -> 'None':
        if self._plane_relative_end_transform is None:
            return
        sim_position = self.sim.position
        sim_forward = self.sim.forward
        plane_vector_magnitude = self._plane_relative_end_transform.translation.magnitude()
        plane_intermediate = sims4.math.Vector3(plane_vector_magnitude*sim_forward.x, plane_vector_magnitude*sim_forward.y, plane_vector_magnitude*sim_forward.z)
        plane_position = sims4.math.Vector3(sim_position.x + plane_intermediate.x, sim_position.y + plane_intermediate.y, sim_position.z + plane_intermediate.z)
        self.target.move_to(translation=plane_position, orientation=self.sim.orientation, routing_surface=self.sim.routing_surface, parent=None, joint_name_or_hash=None, slot_hash=0)

