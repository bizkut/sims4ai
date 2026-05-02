# Decompiled with unpyc3
from sims4.tuning.tunable import TunableMapping, Tunable, TunableInterval, TunableReference, AutoFactoryInit, HasTunableSingletonFactory, TunableEnumEntry
from sims4.tuning.tunable_base import SourceQueries
from statistics.statistic_categories import StatisticCategory
import services
import sims4.resources

class TunableStatAsmParam(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'level_ranges': TunableMapping(description="""
            The value mapping of the stat range to stat value or user value. If
            use_user_value is True, the range should be user value, otherwise
            stat value.
            """, key_type=Tunable(description="""
                The asm parameter for Sim's stat level.
                """, tunable_type=str, default=None, source_query=SourceQueries.SwingEnumNamePattern.format('statLevel')), value_type=TunableInterval(description="""
                Stat value fall into the range (inclusive).
                """, tunable_type=float, default_lower=1, default_upper=1)), 'asm_param_name': Tunable(description="""
            The asm param name.
            """, tunable_type=str, default='statLevel'), 'use_user_value': Tunable(description="""
            Whether use the user value or stat value to decide the asm_param.
            """, tunable_type=bool, default=True), 'use_effective_skill_level': Tunable(description="""
            If true, the effective skill level of the Sim will be used for 
            the asm_param.
            """, tunable_type=bool, default=True), 'always_apply': Tunable(description="""
            If checked, this parameter is always applied on any ASM involving the
            owning Sim.
            """, tunable_type=bool, default=False)}

    def get_asm_param(self, stat):
        stat_value = stat.get_user_value() if self.use_user_value else stat.get_value()
        if stat.is_skill and self.use_effective_skill_level:
            stat_value = stat.tracker.owner.get_effective_skill_level(stat)
        return self.get_asm_param_for_value(stat_value)

    def get_asm_param_for_value(self, stat_value):
        asm_param_value = None
        for (range_key, stat_range) in self.level_ranges.items():
            if stat_value >= stat_range.lower_bound and stat_value <= stat_range.upper_bound:
                asm_param_value = range_key
                break
        return (self.asm_param_name, asm_param_value)

class CommodityDecayModifierMapping(TunableMapping):

    def __init__(self, description=''):
        (super().__init__(description=description, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity', 'RankedStatistic'), description="""
                    The stat the modifier will apply to.
                    """, pack_safe=True), value_type=Tunable(float, 0, description='Multiply statistic decay by this value.')),)

    @property
    def export_class(self):
        return 'TunableMapping'

class StatisticCategoryModifierMapping(TunableMapping):

    def __init__(self, description=''):
        super().__init__(description=description, key_type=TunableEnumEntry(description="""
                The category of statistics to add the modifier to.
                """, tunable_type=StatisticCategory, default=StatisticCategory.INVALID), value_type=Tunable(description="""
                The value to multiply by the decay of the statistic by.
                """, tunable_type=float, default=1.0))

