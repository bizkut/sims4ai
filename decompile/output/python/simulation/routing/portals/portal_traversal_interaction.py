# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from scheduling import Timeline
    from objects.script_object import ScriptObject
    from sims.sim import Sim
    from typing import *
    from interactions.constraints import Constraint
from interactions.constraints import PortalConstraint, Position
from sims4.utils import flexmethod
import interactions.base.immediate_interaction
import interactions.base.super_interaction
import interactions.utils.outcome_enums
import sims4.log
import sims4.tuning.tunable
from sims4.tuning.tunable import AutoFactoryInit
from interactions import ParticipantType
from interactions.utils.routing_elements import RouteToLocationElement
from objects.components.types import PORTAL_COMPONENT
from element_utils import build_critical_section_with_finally
from singletons import DEFAULT
logger = sims4.log.Logger('Portal Traversal Interaction', default_owner='hbabaran')

class PortalTraversalInteraction(interactions.base.super_interaction.SuperInteraction):
    PORTAL_COST_ZERO = 0
    WAYPOINT_COUNT = 2

    def __init__(self, *args, **kwargs) -> 'None':
        super().__init__(*args, **kwargs)
        self.waypoint_count = self.WAYPOINT_COUNT
        self._target_portal_component = None
        self._portal_constraint = None
        self._chosen_portal_id = None
        self._portal_end_constraint = None
        self._prev_portal_cost = None
        self._cost_was_sim_specific = None

    @flexmethod
    def _constraint_gen(cls, inst, sim:'Sim', target:'ScriptObject | None', *args, **kwargs) -> 'Iterator[Constraint]':
        inst_or_cls = inst if inst is not None else cls
        if inst:
            for constraints in cls._constraints.get(ParticipantType.Actor, ()):
                for constraint in constraints:
                    if isinstance(constraint.value, PortalConstraint):
                        inst._setup_interaction(target, constraint.value)
                        break
        return super(__class__, inst_or_cls)._constraint_gen(sim, target, *args, **kwargs)

    def _setup_interaction(self, target:'ScriptObject', portal_constraint:'PortalConstraint') -> 'None':
        if target is None or target.is_in_inventory() or target.is_sim:
            logger.error('PortalTraversalInteraction tuned on an invalid target! {}', self.interaction)
            return
        if len(portal_constraint.portals) != 1:
            logger.error('PortalTraversalInteraction has zero or multiple portals tuned on its Portal Constraint. All but the first will be ignored. {}', self.interaction)
            if not portal_constraint.portals:
                return
        self._target_portal_component = target.get_component(PORTAL_COMPONENT)
        if self._target_portal_component is None:
            logger.error('PortalTraversalInteraction tuned on a target without a portal component! {}', self.interaction)
            return
        self._portal_constraint = portal_constraint

    def perform_gen(self, timeline:'Timeline') -> 'Iterator[Tuple[bool, Optional[str]]]':
        interaction_constraint = self.sim.transition_controller.get_final_constraint(self.sim)
        portal_traversal_type = self._portal_constraint.portals[0].portal_type.value.traversal_type
        portal_component = self._target_portal_component
        for portal_id in portal_component._portals.keys():
            portal_instance = portal_component.get_portal_by_id(portal_id)
            if portal_instance.portal_template.traversal_type == portal_traversal_type:
                (portal_entry, portal_exit) = portal_instance.get_portal_locations(portal_id)
                if portal_entry.position.x == interaction_constraint.average_position.x and portal_entry.position.z == interaction_constraint.average_position.z and portal_entry.routing_surface == interaction_constraint.routing_surface:
                    self._chosen_portal_id = portal_id
                    self._portal_end_constraint = Position(portal_exit.position, routing_surface=portal_exit.routing_surface, los_reference_point=DEFAULT)
                    break
        return super().perform_gen(timeline)

    def _set_portal_cost_for_sim(self, _) -> 'None':
        portal_instance = self._target_portal_component.get_portal_by_id(self._chosen_portal_id)
        (self._prev_portal_cost, self._cost_was_sim_specific) = portal_instance.get_portal_cost_for_sim(self._chosen_portal_id, self.sim)
        portal_instance.set_portal_cost_override(self.PORTAL_COST_ZERO, self.sim)

    def _reset_portal_cost_for_sim(self, _) -> 'None':
        if self._target_portal_component is not None:
            portal_instance = self._target_portal_component.get_portal_by_id(self._chosen_portal_id)
            if portal_instance is not None:
                if portal_instance.get_portal_cost_for_sim(self._chosen_portal_id, self.sim)[0] != self.PORTAL_COST_ZERO:
                    logger.error('PortalTraversalInteraction: attempted reset of non-zero portal cost for sim. We should be setting and resetting portal traversal cost atomically. Leaving portal in error state! portal_id: {}, target: {}, interaction: {}', self._chosen_portal_id, self._target, self.interaction)
                    return
                if self._cost_was_sim_specific:
                    portal_instance.set_portal_cost_override(self._prev_portal_cost, self.sim, is_sim_specific=True)
                else:
                    portal_instance.clear_portal_cost_override(self.sim, is_sim_specific=True)

    def build_basic_content(self, sequence:'Any'=(), **kwargs) -> 'Any':
        sequence = super().build_basic_content(sequence=sequence, **kwargs)
        if self._portal_end_constraint is not None:
            route_to_location = RouteToLocationElement(self, sequence=sequence, total_constraint=self._portal_end_constraint, route_constraints=AutoFactoryInit.AUTO_INIT_IGNORE_VALUE)
            sequence = build_critical_section_with_finally(sequence, self._set_portal_cost_for_sim, route_to_location, self._reset_portal_cost_for_sim)
        return sequence

