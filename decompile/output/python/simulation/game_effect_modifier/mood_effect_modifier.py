# Decompiled with unpyc3
import services
import sims4
from game_effect_modifier.base_game_effect_modifier import BaseGameEffectModifier
from game_effect_modifier.game_effect_type import GameEffectType
from sims4.tuning.tunable import HasTunableSingletonFactory, TunableMapping, AutoFactoryInit, TunableRange, TunableReference

class MoodEffectModifier(HasTunableSingletonFactory, AutoFactoryInit, BaseGameEffectModifier):
    FACTORY_TUNABLES = {'mood_effect_mapping': TunableMapping(key_type=TunableReference(description="""
                The mood this modifier is attached to.
                """, manager=services.get_instance_manager(sims4.resources.Types.MOOD), class_restrictions=('Mood',)), value_type=TunableRange(description="""
                The value multiplied on the weight of moods.
                Defaulted to half all effects
                """, tunable_type=float, default=0.5, minimum=0.0))}

    def __init__(self, **kwargs):
        super().__init__(GameEffectType.MOOD_EFFECT_MODIFIER, **kwargs)

    def get_modifier_by_category(self, category):
        if category not in self.mood_effect_mapping:
            return 1.0
        return self.mood_effect_mapping[category]

