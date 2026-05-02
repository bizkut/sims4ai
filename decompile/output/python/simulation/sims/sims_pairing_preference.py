# Decompiled with unpyc3
from __future__ import annotations
from operator import itemgetter
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim import Sim
import itertools
from event_testing.resolver import SingleSimResolver, DoubleSimResolver
from event_testing.tests import TunableTestSet
from sims.sims_priority_selection import SimsPrioritySelection
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableList, TunableTuple, Tunable, OptionalTunable, TunableInterval

class SimsPairingPreference(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'criteria': TunableList(description="""
            Contain the tests that the sims need to validate to receive a score. The biggest the score, the more chance to pair with this sim 
            """, tunable=TunableTuple(tests=TunableTestSet(description="""
                    A set of tests. If the test pass, the pair will add the random value score
                    """), random_score=TunableInterval(description="""
                    Value that will be added to the pairing score, increasing his chance to be paired
                    """, tunable_type=float, default_upper=1.0, default_lower=1.0))), 'consider_distance_between_sims': Tunable(description="""
            If enable, the distance betweens sims will determine the better fit between equal pairing
            """, tunable_type=bool, default=True)}

    def create_pairs(self, all_sims:'List[Sim]') -> '(List[Sim, Sim], List[Sim])':
        scores = []
        for (sim_a, sim_b) in itertools.combinations(all_sims, 2):
            resolver = DoubleSimResolver(sim_a.sim_info, sim_b.sim_info)
            partner_score = 0.0
            for criteria in self.criteria:
                if criteria.tests.run_tests(resolver):
                    partner_score += criteria.random_score.random_float()
            distance = 0
            if self.consider_distance_between_sims:
                distance = (sim_a.transform.translation - sim_b.transform.translation).magnitude() + abs(sim_a.transform.translation.y - sim_b.transform.translation.y)
            scores.append((sim_a, sim_b, partner_score, distance))
        sorted_scores = sorted(scores, key=lambda x: (x[2], -x[3]), reverse=True)
        pairs = []
        selected_sims = set()
        for (sim_a, sim_b, score, distance) in sorted_scores:
            if not sim_a in selected_sims:
                if sim_b in selected_sims:
                    continue
                pairs.append((sim_a, sim_b))
                selected_sims.add(sim_a)
                selected_sims.add(sim_b)
        unselected_sims = set(all_sims) - selected_sims
        return (pairs, unselected_sims)

