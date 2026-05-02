# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from interactions.constraints import Constraint
from element_utils import build_critical_section
from interactions import ParticipantTypeObject
from interactions.constraint_variants import TunableGeometricConstraintVariant
from interactions.constraints import ANYWHERE
from interactions.utils.routing import get_route_element_for_path, PlanRoute
from sims4.tuning.tunable import TunableEnumEntry, TunableList, TunableMapping, HasTunableFactory, AutoFactoryInit
import element_utils
import elements
import routing
import sims4.log
logger = sims4.log.Logger('Routing', default_owner='rmccord')

class RouteToLocationElement(elements.ParentElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'route_constraints': TunableMapping(description="""
            A list of constraints and the participant they are relative to
            that the Sim will route to fulfill when this element runs. 
            """, key_name='relative_participant', key_type=TunableEnumEntry(description="""
                The participant tuned here will have this constraint 
                applied to them.
                """, tunable_type=ParticipantTypeObject, default=ParticipantTypeObject.Object), value_name='constraints', value_type=TunableList(description="""
                Constraints relative to the relative participant.
                """, tunable=TunableGeometricConstraintVariant(description="""
                    A constraint that must be fulfilled in order to interact
                    with this object.
                    """), minlength=1), minlength=1)}

    def __init__(self, interaction, sequence=(), total_constraint=ANYWHERE, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.interaction = interaction
        self.sequence = sequence
        self._total_constraint = total_constraint

    def behavior_element(self, timeline):
        if self._total_constraint is ANYWHERE:
            for (relative_participant, constraints) in self.route_constraints.items():
                relative_object = self.interaction.get_participant(relative_participant)
                if relative_object is None:
                    continue
                for constraint in constraints:
                    relative_constraint = constraint.create_constraint(self.interaction.sim, relative_object, objects_to_ignore=[relative_object])
                    self._total_constraint = self._total_constraint.intersect(relative_constraint)
                    if not self._total_constraint.valid:
                        logger.error('Routing Element cannot resolve constraints for {}', self.interaction)
                        return False
                        yield
        sim = self.interaction.sim
        goals = []
        handles = self._total_constraint.get_connectivity_handles(sim)
        for handle in handles:
            goals.extend(handle.get_goals())
        if not goals:
            return False
            yield
        route = routing.Route(sim.routing_location, goals, routing_context=sim.routing_context)
        plan_primitive = PlanRoute(route, sim, interaction=self.interaction)
        result = yield from element_utils.run_child(timeline, plan_primitive)
        if not result:
            return False
            yield
        if not (plan_primitive.path.nodes and plan_primitive.path.nodes.plan_success):
            return False
            yield
        route = get_route_element_for_path(sim, plan_primitive.path, interaction=self.interaction)
        result = yield from element_utils.run_child(timeline, build_critical_section(route))
        return result
        yield

    def _run(self, timeline):
        child_element = build_critical_section(self.sequence, self.behavior_element)
        return timeline.run_child(child_element)

    def _exited_pipeline(self, *args, **kwargs):
        pass

