# Decompiled with unpyc3
from game_effect_modifier.base_game_effect_modifier import BaseGameEffectModifier
from game_effect_modifier.game_effect_type import GameEffectType
from sims.sim_info_lod import SimInfoLODLevel
from sims4.repr_utils import standard_repr
from sims4.tuning.tunable import HasTunableSingletonFactory, TunableRange, Tunable, TunablePackSafeReference, TunableTuple, TunableVariant
import enum
import services
import sims4.log
logger = sims4.log.Logger('statistics', default_owner='nabaker')

class StatisticStaticModifierOption(enum.Int):
    CEILING = ...
    FLOOR = ...
    DELTA = ...
    NORMALIZE = ...
    MULTIPLY = ...

class StatisticStaticModifier(HasTunableSingletonFactory, BaseGameEffectModifier):
    FACTORY_TUNABLES = {'statistic': TunablePackSafeReference(description="""
            \"The statistic we are operating on.""", manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Statistic',)), 'modifier': TunableVariant(description="""
            How we want to modify the statistic. 
            """, ceiling=TunableTuple(description="""
                Cap the value at the specified number.
                """, number=Tunable(description="""
                    The number to cap the value at. Can be negative.
                    """, tunable_type=int, default=0), priority=TunableRange(description="""
                    The priority in which to apply the modifier.
                    Higher values are applied later.
                    """, tunable_type=int, default=2, minimum=2), locked_args={'option': StatisticStaticModifierOption.CEILING}), floor=TunableTuple(description="""
                floor the value at the specified number.
                """, number=Tunable(description="""
                    The number to floor the value at. Can be negative.
                    """, tunable_type=int, default=0), priority=TunableRange(description="""
                    The priority in which to apply the modifier.
                    Higher values are applied later.
                    """, tunable_type=int, default=2, minimum=2), locked_args={'option': StatisticStaticModifierOption.FLOOR}), delta=TunableTuple(description="""
                Modify the value by the specified number.
                """, number=Tunable(description="""
                    The number to modify the value by. Can be negative.
                    """, tunable_type=int, default=0), locked_args={'option': StatisticStaticModifierOption.DELTA, 'priority': 0}), normalize=TunableTuple(description="""
                Normalize (i.e. move towards default) the value by the specified number.
                """, number=Tunable(description="""
                    The number to modify the value by. Can be negative.
                    """, tunable_type=int, default=0), locked_args={'option': StatisticStaticModifierOption.NORMALIZE, 'priority': 1}), multiply=TunableTuple(description="""
                Multiply the value by the specified number.
                """, number=Tunable(description="""
                    The number to modify the value by. Can be negative.
                    """, tunable_type=float, default=0), priority=TunableRange(description="""
                    The priority in which to apply the modifier.
                    Higher values are applied later.
                    """, tunable_type=int, default=2, minimum=2), locked_args={'option': StatisticStaticModifierOption.MULTIPLY}), default='delta')}

    def __init__(self, statistic, modifier, **kwargs):
        super().__init__(GameEffectType.STATISTIC_STATIC_MODIFIER)
        self._statistic = statistic
        self._option = modifier.option
        self._number = modifier.number
        self.priority = modifier.priority

    def __repr__(self) -> str:
        return super().__repr__()

    def apply_modifier(self, sim_info):
        if self._statistic is None:
            return
        stat = sim_info.get_statistic(self._statistic, add=True)
        if stat is None:
            if sim_info.lod != SimInfoLODLevel.MINIMUM:
                logger.warn('Unable to add statistic: {} to sim: {} for statistic_static_modifier.  Perhaps statistic min lod value should be lower', self._statistic, sim_info)
            return
        stat.add_statistic_static_modifier(self)

    def remove_modifier(self, sim_info, handle):
        if self._statistic is None:
            return
        stat = sim_info.get_statistic(self._statistic)
        if stat is None:
            return
        stat.remove_statistic_static_modifier(self)

    def apply(self, value, default_value):
        if self._option == StatisticStaticModifierOption.NORMALIZE:
            if value > default_value:
                value -= self._number
                if value < default_value:
                    value = default_value
            else:
                value += default_value
                if value > default_value:
                    value = default_value
            return value
        if self._option == StatisticStaticModifierOption.DELTA:
            return value + self._number
        if self._option == StatisticStaticModifierOption.CEILING:
            if value > self._number:
                value = self._number
            return value
        if self._option == StatisticStaticModifierOption.FLOOR:
            if value < self._number:
                value = self._number
            return value
        if self._option == StatisticStaticModifierOption.MULTIPLY:
            return value*self._number
        else:
            logger.error("Unsupported statistic modifier option '{}'", self._option)
            return value

