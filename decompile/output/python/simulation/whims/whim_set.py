# Decompiled with unpyc3
from __future__ import annotations
from aspirations.aspiration_tuning import AspirationBasic
from aspirations.aspiration_types import AspriationType
from event_testing import objective_tuning
from event_testing.resolver import DoubleSimResolver
from interactions import ParticipantType
from relationships.relationship_tests import TunableRelationshipTest
from relationships.relationship_enums import RelationshipType
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.instances import lock_instance_tunables
from sims4.tuning.tunable import TunableEnumEntry, TunableVariant, OptionalTunable, TunableRange
from sims4.utils import classproperty, constproperty, blueprintmethod, blueprintproperty
from statistics.commodity import RuntimeCommodity, CommodityTimePassageFixupType
import services
import sims4.tuning.tunable
from whims.whim import TunableWeightedWhimCollection
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
logger = sims4.log.Logger('Whimset', default_owner='jjacobson')

class GeneTargetFactory(sims4.tuning.tunable.TunableFactory):

    @staticmethod
    def factory(sim_info, relationship):
        family_member_sim_id = sim_info.get_relation(relationship)
        if family_member_sim_id is None:
            return
        else:
            family_member_sim_info = services.sim_info_manager().get(family_member_sim_id)
            if family_member_sim_info is not None and (family_member_sim_info.is_baby or family_member_sim_info.is_instanced()):
                return family_member_sim_info

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(description="""
            This option tests for completion of a tuned Achievement.
            """, relationship=TunableEnumEntry(RelationshipType, RelationshipType.PARENT), **kwargs)

class RelationTargetFactory(sims4.tuning.tunable.TunableFactory):

    @staticmethod
    def factory(sim_info, relationship_test):
        relationship_match = None
        for relation in sim_info.relationship_tracker:
            relation_sim_info = services.sim_info_manager().get(relation.get_other_sim_id(sim_info.sim_id))
            if relation_sim_info is not None and (relation_sim_info.is_baby or relation_sim_info.is_instanced()):
                resolver = DoubleSimResolver(sim_info, relation_sim_info)
                relationship_match = resolver(relationship_test)
                if relationship_match:
                    return relation_sim_info

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(description="""
            This option tests for completion of a tuned Achievement.
            """, relationship_test=TunableRelationshipTest(description="""
                The relationship state that this goal will complete when
                obtained.
                """, locked_args={'subject': ParticipantType.Actor, 'tooltip': None, 'target_sim': ParticipantType.TargetSim, 'num_relations': 0}), **kwargs)

class TunableWhimSetTargetVariant(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, genealogy_target=GeneTargetFactory(), relationship_target=RelationTargetFactory(), default='genealogy_target', **kwargs)

class WhimSetBaseMixin:
    INSTANCE_TUNABLES = {'force_target': OptionalTunable(description="""
            Upon WhimSet activation, use this option to seek out and set a
            specific target for this set. If the desired target does not exist
            or is not instanced on the lot, WhimSet will not activate.
            """, tunable=TunableWhimSetTargetVariant()), 'initial_whims': TunableWeightedWhimCollection(description="""
            List of initial weighted whims. This list is only considered if this whimset hasn't had any initial whim selected before.
            """), 'secondary_target': OptionalTunable(description="""
            Upon WhimSet activation, define a Sim that is used as a flavor
            target, such that text can reference it. For example, a Dare whim
            might use this field such that a \"Flirt with Bobby\" whim has a
            \"(From Being Dared by Frank)\" origin.
            """, tunable=TunableWhimSetTargetVariant()), 'whims': TunableWeightedWhimCollection(description="""
            List of weighted whims.
            """), 'whim_reason': TunableLocalizedStringFactory(description="""
            The reason that shows in the whim tooltip for the reason that this
            whim was chosen for the sim.
            
            0 (Number): The most relevant numerical value pertaining to the
            completion of this goal. This is usually the number of iterations
            required to complete it although it could also be other values such as
            the price of the item that the user is required to purchase.
            
            1 (Sim): The Sim who owns the goal.
            
            2 (Sim): The Sim the goal is directed at.
            
            3 (Sim): The goal's secondary SimInfo, if one exists.
            """)}

    @constproperty
    def aspiration_type():
        return AspriationType.WHIM_SET

    @blueprintmethod
    def get_priority(self, sim_info:'SimInfo'):
        raise NotImplementedError

    @blueprintmethod
    def activate(self, whims_tracker, chained, target):
        pass

    @blueprintproperty
    def found_whim_types(self):
        whim_types = set()
        for entry in self.whims:
            if entry is not None and entry.whim is not None:
                whim_types.add(entry.whim.type)
        return whim_types

class AspirationWhimSet(WhimSetBaseMixin, AspirationBasic):
    INSTANCE_TUNABLES = {'objectives': sims4.tuning.tunable.TunableList(description="""
            A Set of objectives for completing an aspiration.""", tunable=sims4.tuning.tunable.TunableReference(description="""
                One objective for an aspiration""", manager=services.get_instance_manager(sims4.resources.Types.OBJECTIVE)), unique_entries=True), 'activated_priority': sims4.tuning.tunable.TunableRange(description="""
            Priority for this set to be chosen if triggered by contextual events.""", tunable_type=int, minimum=0, maximum=10, default=6), 'priority_decay_rate': sims4.tuning.tunable.TunableRange(description="""
            The decay rate of a whimset's priority.  A whimset's priority will
            only decay when a whim of that whimset is active.  A whimset's
            priority will converge to the whimset's base priority.
            """, tunable_type=float, default=0.01, minimum=0.0), 'timeout_retest': sims4.tuning.tunable.TunableReference(description="""
            Tuning an objective here will re-test the WhimSet for contextual
            relevance upon active timer timeout; If the objective test passes,
            the active timer will be refreshed. Note you can only use tests
            without data passed in, other types will result in an assert on
            load.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECTIVE), allow_none=True), 'chained_priority': sims4.tuning.tunable.TunableRange(description="""
            Priority for this set to be chosen if triggered by a previous whim set.""", tunable_type=int, minimum=0, maximum=15, default=11)}
    priority_commodity = None

    @blueprintmethod
    def _tuning_loaded_callback(self) -> 'None':
        commodity = RuntimeCommodity.generate(self.tuning_name)
        commodity.decay_rate = self.priority_decay_rate
        commodity.convergence_value = 0
        commodity.remove_on_convergence = False
        commodity.visible = False
        if self.activated_priority > self.chained_priority:
            commodity.max_value_tuning = self.activated_priority
        else:
            commodity.max_value_tuning = self.chained_priority
        commodity.min_value_tuning = 0
        commodity.initial_value = 0
        commodity._time_passage_fixup_type = CommodityTimePassageFixupType.DO_NOT_FIXUP
        self.priority_commodity = commodity

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        if self.activated_priority == 0 and self.chained_priority == 0:
            logger.error('No priority tuned for value greater than 0 in {}', self)
        for objective in self.objectives:
            if objective.objective_completion_type == objective_tuning.SimInfoStatisticObjectiveTrack:
                logger.error("{} Objective in {} Whim Set tuned with incorrect Objective test type; use 'iterations', 'unique_locations', or 'unique targets'.", objective, self)
            if not objective.resettable:
                logger.error('{} Objective in {} Whim Set tuned as a Whim Aspiration Objective but not tuned as resettable. All Aspriation Whim Set objectives must be resettable.', objective, self)
        if self.timeout_retest is not None and (self.timeout_retest.objective_test.USES_EVENT_DATA or self.timeout_retest.objective_test.USES_DATA_OBJECT):
            logger.error('Bad Tuning! {} Objective Test {} in Whim Set being used as a timeout_retest cannot use event or object data.', self.timeout_retest.objective_test, self)

    @blueprintmethod
    def get_priority(self, sim_info:'SimInfo') -> 'float':
        whimset_priority_stat = sim_info.get_statistic(self.priority_commodity, add=False)
        if whimset_priority_stat is None:
            return 0
        return whimset_priority_stat.get_user_value()

lock_instance_tunables(AspirationWhimSet, do_not_register_events_on_load=False, screen_slam=None)

class ObjectivelessWhimSet(WhimSetBaseMixin, AspirationBasic):
    INSTANCE_TUNABLES = {'priority': TunableRange(description="""
            The priority of this whim set.
            """, tunable_type=float, minimum=0, default=5)}
    REMOVE_INSTANCE_TUNABLES = ('objective_completion_type',)

    @blueprintmethod
    def get_priority(self, sim_info:'SimInfo') -> 'float':
        return self.priority

    @constproperty
    def update_on_load():
        return False

    @blueprintproperty
    def deactivate_on_completion(self) -> 'bool':
        return False

lock_instance_tunables(ObjectivelessWhimSet, do_not_register_events_on_load=True, objectives=(), screen_slam=None)
