# Decompiled with unpyc3
from __future__ import annotations
from autonomy.autonomy_modifier import TunableAutonomyModifier
from event_testing.resolver import SingleSimResolver
from event_testing.tests import TunableTestSet
from game_effect_modifier.adventure_moments_success_modifier import AdventureMomentSuccessModifier
from game_effect_modifier.affordance_filter_modifier import AffordanceFilterModifier
from game_effect_modifier.affordance_reference_scoring_modifier import TunableAffordanceScoringModifier
from game_effect_modifier.continuous_statistic_modifier import ContinuousStatisticModifier
from game_effect_modifier.effective_skill_modifier import EffectiveSkillModifier
from game_effect_modifier.forbid_by_object_tags_pie_menu_modifier import ForbidByObjectTagsPieMenuModifier
from game_effect_modifier.game_effect_type import GameEffectType
from game_effect_modifier.mood_effect_modifier import MoodEffectModifier
from game_effect_modifier.object_sell_price_modifier import ObjectSellPriceModifier
from game_effect_modifier.pie_menu_modifier import PieMenuModifier
from game_effect_modifier.relationship_track_decay_locker import RelationshipTrackDecayLocker
from game_effect_modifier.relationship_track_decay_modifier import RelationshipTrackDecayModifier
from game_effect_modifier.sim_override_putdown_strategy_modifier import SimOverridePutDownStrategyModifier
from game_effect_modifier.statistic_static_modifier import StatisticStaticModifier
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableList, TunableTuple, TunableVariant
from singletons import EMPTY_SET
from whims.whim_modifiers import SatisfactionPointMultiplierModifier, SatisfactionPointPeriodicGainModifier
import sims4.log
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
logger = sims4.log.Logger('GameEffectModifiers')

class TunableGameEffectVariant(TunableVariant):

    def __init__(self, description='A single game effect modifier.', **kwargs):
        super().__init__(autonomy_modifier=TunableAutonomyModifier(), affordance_modifier=TunableAffordanceScoringModifier(), effective_skill_modifier=EffectiveSkillModifier.TunableFactory(), continuous_statistic_modifier=ContinuousStatisticModifier.TunableFactory(), relationship_track_decay_locker=RelationshipTrackDecayLocker.TunableFactory(), relationship_track_decay_modifier=RelationshipTrackDecayModifier.TunableFactory(), satisfaction_point_multiplier=SatisfactionPointMultiplierModifier.TunableFactory(), satisfaction_point_gain=SatisfactionPointPeriodicGainModifier.TunableFactory(), mood_effect_modifier=MoodEffectModifier.TunableFactory(), statistic_static_modifier=StatisticStaticModifier.TunableFactory(), pie_menu_modifier=PieMenuModifier.TunableFactory(), affordance_filters=AffordanceFilterModifier.TunableFactory(), adventure_moments_success_modifier=AdventureMomentSuccessModifier.TunableFactory(), forbid_by_object_tags_pie_menu_modifier=ForbidByObjectTagsPieMenuModifier.TunableFactory(), sim_override_put_down_strategy_modifier=SimOverridePutDownStrategyModifier.TunableFactory(), object_sell_price_modifier=ObjectSellPriceModifier.TunableFactory(), description=description, **kwargs)

class GameEffectModifiers(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'_game_effect_modifiers': TunableList(description="""
            A list of game effect modifiers.
            """, tunable=TunableGameEffectVariant()), '_tested_game_effect_modifiers': TunableList(description="""
            A list of game effect modifiers and tests.
            Modifiers must pass their tests to be applied.
            """, tunable=TunableTuple(description="""
                A game effect modifier and a test set.
                Modifiers must pass their test set to be applied.
                """, game_effect_modifier=TunableGameEffectVariant(), test_set=TunableTestSet()))}

    def __init__(self, owner, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._owner = owner
        self._modifier_map = {}

    def on_add(self):
        for modifier in self._game_effect_modifiers:
            self._append_modifier(modifier)
        for tested_modifier in self._tested_game_effect_modifiers:
            resolver = SingleSimResolver(self._owner)
            result = tested_modifier.test_set.run_tests(resolver)
            if result:
                self._append_modifier(tested_modifier.game_effect_modifier)

    def _append_modifier(self, modifier:'TunableGameEffectVariant') -> 'None':
        modifier_type = modifier.modifier_type
        if modifier_type not in self._modifier_map:
            self._modifier_map[modifier_type] = []
        handle = modifier.apply_modifier(self._owner)
        self._modifier_map[modifier_type].append((modifier, handle))

    def on_remove(self, on_destroy=False):
        if not on_destroy:
            for modifiers in self._modifier_map.values():
                for (modifier, handle) in modifiers:
                    modifier.remove_modifier(self._owner, handle)
        self._modifier_map.clear()

    def _get_modifiers(self, modifier_type):
        if modifier_type in self._modifier_map:
            return tuple(modifier for (modifier, _) in self._modifier_map[modifier_type])
        return ()

    def get_affordance_scoring_modifier(self, affordance, resolver):
        return sum(modifier.get_score_for_type(affordance, resolver) for modifier in self._get_modifiers(GameEffectType.AFFORDANCE_MODIFIER))

    def get_affordance_success_modifier(self, affordance, resolver):
        return sum(modifier.get_success_for_type(affordance, resolver) for modifier in self._get_modifiers(GameEffectType.AFFORDANCE_MODIFIER))

    def get_affordance_new_pie_menu_icon_and_parent_name(self, affordance, resolver):
        icon = None
        parent = None
        icon_tag = None
        parent_tag = None
        for modifier in self._get_modifiers(GameEffectType.AFFORDANCE_MODIFIER):
            (new_icon, new_parent, new_tag) = modifier.get_new_pie_menu_icon_and_parent_name_for_type(affordance, resolver)
            if new_icon is not None:
                if icon is not None and icon is not new_icon:
                    logger.error('different valid pie menu icons specified in {}', self._owner, owner='nabaker')
                else:
                    icon = new_icon
                    if icon_tag is None:
                        icon_tag = new_tag
                    else:
                        icon_tag &= new_tag
            if new_parent is not None:
                if parent is not None and parent is not new_parent:
                    logger.error('different valid pie menu parent name specified in {}', self._owner, owner='nabaker')
                else:
                    parent = new_parent
                    if parent_tag is None:
                        parent_tag = new_tag
                    else:
                        parent_tag &= parent_tag
        return (icon, parent, icon_tag, parent_tag)

    def get_affordance_basic_extras_reversed_gen(self, affordance, resolver):
        for modifier in self._get_modifiers(GameEffectType.AFFORDANCE_MODIFIER):
            yield from reversed(modifier.get_basic_extras_for_type(affordance, resolver))

    def get_effective_skill_modifier(self, skill):
        return sum(modifier.get_modifier_value(skill) for modifier in self._get_modifiers(GameEffectType.EFFECTIVE_SKILL_MODIFIER))

    def get_mood_category_weight_mapping(self):
        mood_modifier_map = {}
        for modifier in self._get_modifiers(GameEffectType.MOOD_EFFECT_MODIFIER):
            for (mood, value) in modifier.mood_effect_mapping.items():
                total_modifier = mood_modifier_map.get(mood, 1)*value
                mood_modifier_map[mood] = total_modifier
        return mood_modifier_map

    def has_pie_menu_modifiers(self):
        return GameEffectType.PIE_MENU_MODIFIER in self._modifier_map

    def has_forbid_by_object_tags_pie_menu_modifiers(self) -> 'bool':
        return GameEffectType.FORBID_BY_OBJECT_TAGS_PIE_MENU_MODIFIER in self._modifier_map

    def apply_forbid_by_object_tags_pie_menu_modifiers(self, aop):
        if aop.affordance.cheat or aop.affordance.debug:
            return
        game_object = aop.target
        for modifier in self._get_modifiers(GameEffectType.FORBID_BY_OBJECT_TAGS_PIE_MENU_MODIFIER):
            if not modifier.is_game_object_allowed(game_object) and modifier.suppression_tooltip is not None:
                return modifier.suppression_tooltip

    def test_pie_menu_modifiers(self, affordance):
        if affordance.cheat or affordance.debug:
            return (True, None)
        else:
            for modifier in self._get_modifiers(GameEffectType.PIE_MENU_MODIFIER):
                if not modifier.affordance_is_allowed(affordance):
                    if modifier.suppression_tooltip is not None:
                        return (True, modifier.suppression_tooltip)
                    return (False, None)
        return (False, None)
        return (True, None)

    def has_affordance_filter_modifiers(self):
        return GameEffectType.AFFORDANCE_FILTER_MODIFIER in self._modifier_map

    def get_affordance_filters_for_actor(self):
        if GameEffectType.AFFORDANCE_FILTER_MODIFIER not in self._modifier_map:
            return EMPTY_SET
        return tuple(modifier.as_actor for (modifier, _handle) in self._modifier_map[GameEffectType.AFFORDANCE_FILTER_MODIFIER] if modifier.as_actor is not None)

    def get_affordance_filters_for_target(self):
        if GameEffectType.AFFORDANCE_FILTER_MODIFIER not in self._modifier_map:
            return EMPTY_SET
        return tuple(modifier.as_target for (modifier, _handle) in self._modifier_map[GameEffectType.AFFORDANCE_FILTER_MODIFIER] if modifier.as_target is not None)

    def get_object_sell_price_modifiers(self) -> 'GameEffectType':
        return self._get_modifiers(GameEffectType.OBJECT_SELL_PRICE_MODIFIER)

