# Decompiled with unpyc3
import random
from sims.sim_info_types import Age
from sims4.random import pop_weighted
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableList, TunableTuple, TunableReference, TunableRange, TunableMapping, TunableInterval, Tunable, TunableVariant, TunedInterval, OptionalTunable, TunableEnumEntry
import services
import sims4.math
import sims4.resources

class _QuirkCountFixed(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'count': Tunable(description="""
            The Sim is going to receive these many quirks from this set.
            """, tunable_type=int, default=1)}

    def __call__(self, sim_info, random):
        return self.count

class _QuirkCountDynamic(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'interval': TunableInterval(description="""
            The Sim is going to receive between these many quirks from this set.
            """, tunable_type=int, default_lower=0, default_upper=1, minimum=0), 'trait_modifiers': TunableMapping(description="""
            If the Sim is equipped with this trait, the available number of
            quirks is modified accordingly.
            
            NOTE: You can specify negative values to subtract from the count.
            """, key_type=TunableReference(description="""
                The Sim must have this trait in order for the modifier to be
                applied.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), value_type=TunableTuple(lower_bound_modifier=Tunable(description="""
                    The lower bound of the available quirk count is modified by
                    this amount.
                    """, tunable_type=int, default=1), upper_bound_modifier=Tunable(description="""
                    The upper bound of the available quirk count is modified by
                    this amount.
                    """, tunable_type=int, default=1)))}

    def __call__(self, sim_info, random):
        interval = self.interval
        for (trait, modifier) in self.trait_modifiers.items():
            if sim_info.has_trait(trait):
                interval = TunedInterval(interval.lower_bound + modifier.lower_bound_modifier, interval.upper_bound + modifier.upper_bound_modifier)
        if interval.lower_bound > interval.upper_bound:
            return interval.lower_bound
        return random.randint(interval.lower_bound, interval.upper_bound)

class TraitQuirkSet(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'_quirk_sets': TunableList(description="""
            A list of all the quirk sets for this Sim. One quirk from each set
            is assigned.
            """, tunable=TunableTuple(count=TunableVariant(description="""
                    Define how many quirks from this set the Sim is supposed to
                    receive.
                    """, fixed=_QuirkCountFixed.TunableFactory(), dynamic=_QuirkCountDynamic.TunableFactory(), default='fixed'), entries=TunableList(description="""
                    A quirk set. This Sim is guaranteed to have one and only one of
                    the quirks tuned here.
                    """, tunable=TunableTuple(description="""
                        A quirk entry. The weight is relative to other quirks in
                        this set.
                        """, quirk_trait=TunableReference(description="""
                            The trait representing this quirk.
                            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), quirk_relative_weight=TunableRange(description="""
                            The likelihood that this quirk is assigned relative to
                            other quirks in this quirk set.
                            """, tunable_type=float, default=1, minimum=sims4.math.EPSILON))), required_age=OptionalTunable(description="""
                    If tuned the quirks will require a specific age.    
                    """, tunable=TunableEnumEntry(description="""
                        The age required
                        """, tunable_type=Age, default=Age.ADULT))))}

    def add_quirks(self, sim_info):
        if not self._quirk_sets:
            return
        trait_tracker = sim_info.trait_tracker
        r = random.Random(sim_info.sim_id)
        for quirk_set in self._quirk_sets:
            if quirk_set.required_age and sim_info.age != quirk_set.required_age:
                continue
            quirk_count = quirk_set.count(sim_info, r)
            quirk_count_current = sum(1 for entry in quirk_set.entries if sim_info.has_trait(entry.quirk_trait))
            if quirk_count_current >= quirk_count:
                continue
            allowed_entries = [(entry.quirk_relative_weight, entry.quirk_trait) for entry in quirk_set.entries if trait_tracker.can_add_trait(entry.quirk_trait)]
            while allowed_entries:
                if quirk_count_current >= quirk_count:
                    break
                quirk_trait = pop_weighted(allowed_entries, random=r)
                if sim_info.add_trait(quirk_trait):
                    quirk_count_current += 1

def add_quirks(sim_info):
    sim_definition = sim_info.get_sim_definition(sim_info.extended_species)
    sim_definition._cls.trait_quirks.add_quirks(sim_info)

