# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim import Sim
from _collections import defaultdict
from _weakrefset import WeakSet
from math import sqrt
from caches import cached
from distributor.ops import EndEnsemble, StartEnsemble, UpdateEnsemble
from distributor.system import Distributor
from ensemble.ensemble_interactions import EnsembleConstraintProxyInteraction
from event_testing.resolver import SingleSimResolver
from interactions.constraints import Circle, ANYWHERE
from sims import sim_info_utils
from sims.sim_info_types import Species
from sims4.tuning.geometric import TunableDistanceSquared
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableRange, Tunable, TunableList, TunableReference, OptionalTunable, TunableSet, TunableEnumEntry
from tunable_multiplier import TunableMultiplier
import id_generator
import routing
import services
import sims4.math
logger = sims4.log.Logger('Ensembles')

class Ensemble(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE)):
    ENSEMBLE_PRIORITIES = TunableList(description="""
        A list of ensembles by priority.  Those with higher guids will be
        considered more important than those with lower guids.
        
        IMPORTANT: All ensemble types must be referenced in this list.
        """, tunable=TunableReference(description="""
            A single ensemble.
            """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE), pack_safe=True))

    @staticmethod
    def get_ensemble_priority(ensemble_type):
        index = 0
        for ensemble in Ensemble.ENSEMBLE_PRIORITIES:
            if ensemble is ensemble_type:
                return index
            index += 1
        logger.error('Ensemble of type {} not found in Ensemble Priorities.  Please add the ensemble to ensemble.ensemble.', ensemble_type)

    INSTANCE_TUNABLES = {'max_ensemble_radius': TunableDistanceSquared(description="""
            The maximum distance away from the center of mass that Sims will
            receive an autonomy bonus for.
            
            If Sims are beyond this distance from the ensemble's center of mass,
            then they will autonomously consider to run any interaction from
            ensemble_autonomous_interactions.
            
            Any such interaction will have an additional constraint that is a
            circle whose radius is this value.
            """, default=1.0), 'ensemble_autonomy_bonus_multiplier': TunableRange(description="""
            The autonomy multiplier that will be applied for objects within the
            autonomy center of mass.
            """, tunable_type=float, default=2.0, minimum=1.0), 'ensemble_autonomous_interactions': TunableSet(description="""
            This is a set of self interactions that are generated for Sims part 
            of this ensemble.
            
            The interactions don't target anything and have an additional
            constraint equivalent to the circle defined by the ensemble's center
            of mass and radius.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True)), 'visible': Tunable(description="""
            If this ensemble is visible and displays to the UI.
            """, tunable_type=bool, default=True), 'rally': Tunable(description="""
            If this is True then this ensemble will offer rallying behavior.
            """, tunable_type=bool, default=True), 'center_of_mass_multiplier': TunableMultiplier.TunableFactory(description="""
            Define multipliers that control the weight that a Sim has when
            determining the ensemble's center of mass.
            """), 'max_limit': OptionalTunable(description="""
            If enabled this ensemble will have a maximum number of Sims that
            can be a part of it.
            """, tunable=TunableRange(description="""
                The maximum number of Sims that can be in this ensemble.
                """, tunable_type=int, default=8, minimum=2)), 'prohibited_species': TunableSet(description="""
            A set of species that cannot be added to this type of ensemble.
            """, tunable=TunableEnumEntry(description="""
                A species that cannot be added to this type of ensemble.
                """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,))), 'prohibited_traits': TunableList(description="""
            A list of traits that that Sims cannot have in order to be added to this type
            of ensemble.
            """, tunable=TunableReference(description="""
                A trait a Sim should NOT have.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True))}

    def __init__(self):
        self._guid = None
        self._sims = WeakSet()
        self._texture_override = 0
        self._tint_override = 0
        self._alpha_override = 0.0

    def __iter__(self):
        yield from self._sims

    def __len__(self):
        return len(self._sims)

    @property
    def guid(self):
        return self._guid

    @property
    def texture_override(self):
        return self._texture_override

    @property
    def tint_override(self):
        return self._tint_override

    @property
    def alpha_override(self):
        return self._alpha_override

    @classmethod
    def can_add_sim_to_ensemble(cls, sim):
        if sim.species in cls.prohibited_species:
            return False
        elif sim.sim_info.trait_tracker.has_any_trait(cls.prohibited_traits):
            return False
        return True

    def add_sim_to_ensemble(self, sim):
        if sim in self._sims:
            return
        self._sims.add(sim)
        if self.ensemble_autonomous_interactions:
            sim_info_utils.apply_super_affordance_commodity_flags(sim, self, self.ensemble_autonomous_interactions)
        if self.visible:
            op = UpdateEnsemble(self._guid, sim.id, True)
            Distributor.instance().add_op_with_no_owner(op)

    def remove_sim_from_ensemble(self, sim):
        self._sims.remove(sim)
        if self.ensemble_autonomous_interactions:
            sim_info_utils.remove_super_affordance_commodity_flags(sim, self)
        if self.visible:
            op = UpdateEnsemble(self._guid, sim.id, False)
            Distributor.instance().add_op_with_no_owner(op)

    def is_sim_in_ensemble(self, sim):
        return sim in self._sims

    def get_all_sims(self) -> '[Sim]':
        return self._sims

    def start_ensemble(self):
        self._guid = id_generator.generate_object_id()
        if self.visible:
            op = StartEnsemble(self._guid)
            Distributor.instance().add_op_with_no_owner(op)

    def end_ensemble(self):
        if self.ensemble_autonomous_interactions:
            for sim in self._sims:
                sim_info_utils.remove_super_affordance_commodity_flags(sim, self)
        self._sims.clear()
        if self.visible:
            op = EndEnsemble(self._guid)
            Distributor.instance().add_op_with_no_owner(op)

    def override_texture(self, texture_id):
        self._texture_override = texture_id
        for sim in self._sims:
            sim.sim_info.plumbbob_ensemble_texture_override = self._texture_override

    def override_tint(self, tint_color, alpha):
        self._tint_override = tint_color
        self._alpha_override = alpha
        (r, g, b, a) = sims4.color.to_rgba(self._tint_override)
        tint = sims4.math.Vector3(r, g, b)
        for sim in self._sims:
            sim.sim_info.plumbbob_ensemble_tint_override = (tint, self._alpha_override)

    @cached
    def _get_sim_weight(self, sim):
        return self.center_of_mass_multiplier.get_multiplier(SingleSimResolver(sim.sim_info))

    @cached
    def calculate_level_and_center_of_mass(self):
        sims_per_level = defaultdict(list)
        for sim in self._sims:
            sims_per_level[sim.level].append(sim)
        best_level = max(sims_per_level, key=lambda level: (len(sims_per_level[level]), -level))
        best_sims = sims_per_level[best_level]
        center_of_mass = sum((sim.position*self._get_sim_weight(sim) for sim in best_sims), sims4.math.Vector3.ZERO())/sum(self._get_sim_weight(sim) for sim in best_sims)
        return (best_level, center_of_mass)

    def is_within_ensemble_radius(self, obj):
        (level, center_of_mass) = self.calculate_level_and_center_of_mass()
        if obj.level != level:
            return False
        else:
            distance = (obj.position - center_of_mass).magnitude_squared()
            if distance > self.max_ensemble_radius:
                return False
        return True

    @cached
    def get_ensemble_multiplier(self, target):
        if self.is_within_ensemble_radius(target):
            return self.ensemble_autonomy_bonus_multiplier
        return 1

    def get_center_of_mass_constraint(self):
        if not self:
            logger.warn('No Sims in ensemble when trying to construct constraint.')
            return ANYWHERE
        (level, position) = self.calculate_level_and_center_of_mass()
        routing_surface = routing.SurfaceIdentifier(services.current_zone_id(), level, routing.SurfaceType.SURFACETYPE_WORLD)
        return Circle(position, sqrt(self.max_ensemble_radius), routing_surface)

    def get_ensemble_autonomous_interactions_gen(self, context, **interaction_parameters):
        if self.is_within_ensemble_radius(context.sim):
            return
        for ensemble_affordance in self.ensemble_autonomous_interactions:
            affordance = EnsembleConstraintProxyInteraction.generate(ensemble_affordance, self)
            yield from affordance.potential_interactions(context.sim, context, **interaction_parameters)

