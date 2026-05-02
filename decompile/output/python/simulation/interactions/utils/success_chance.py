# Decompiled with unpyc3
from event_testing.tests import TunableTestSet
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunablePercent, TunableList, TunableTuple, TunableRange

class SuccessChance(HasTunableSingletonFactory, AutoFactoryInit):
    ONE = None
    FACTORY_TUNABLES = {'base_chance': TunablePercent(description="""
            The basic chance of success.
            """, default=100), 'multipliers': TunableList(description="""
            A list of multipliers to apply to base_chance.
            """, tunable=TunableTuple(multiplier=TunableRange(description="""
                    The multiplier to apply to base_chance if the associated
                    tests pass.
                    """, tunable_type=float, default=1, minimum=0), tests=TunableTestSet(description="""
                    A series of tests that must pass in order for multiplier to
                    be applied.
                    """)))}

    def get_chance(self, participant_resolver):
        chance = self.base_chance
        for multiplier_data in self.multipliers:
            if multiplier_data.tests.run_tests(participant_resolver):
                chance *= multiplier_data.multiplier
        return min(chance, 1)

    def __hash__(self):
        return hash(self.base_chance) ^ hash(self.multipliers)

    def __eq__(self, other_chance):
        if type(self) is not type(other_chance):
            return False
        return self.base_chance == other_chance.base_chance and self.multipliers == other_chance.multipliers

    def __ne__(self, other_chance):
        return not self.__eq__(other_chance)

SuccessChance.ONE = SuccessChance(base_chance=1, multipliers=())
