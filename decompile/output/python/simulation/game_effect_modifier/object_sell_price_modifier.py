# Decompiled with unpyc3
from __future__ import annotations
from game_effect_modifier.base_game_effect_modifier import BaseGameEffectModifier
from game_effect_modifier.game_effect_type import GameEffectType
from sims4.tuning.tunable import HasTunableSingletonFactory, TunableMapping, Tunable, AutoFactoryInit
from tag import TunableTag
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from tag import Tag

class ObjectSellPriceModifier(HasTunableSingletonFactory, AutoFactoryInit, BaseGameEffectModifier):
    FACTORY_TUNABLES = {'sell_price_modifiers': TunableMapping(description="""
            A mapping of object tags to sale price modifiers.
            """, key_type=TunableTag(description="""
                Items with this tag will have the multiplier applied.
                """), value_type=Tunable(description="""
                The sale price modifier to apply to the objects as a multiplier.
                """, tunable_type=float, default=1.0), key_name='tag', value_name='price_modifier')}

    def __init__(self, **kwargs) -> 'None':
        super().__init__(GameEffectType.OBJECT_SELL_PRICE_MODIFIER, **kwargs)

    def get_sell_price_modifier_value(self, object_tags:'Set[Tag]') -> 'float':
        total_modifier = 1.0
        for (tag, price_modifier) in self.sell_price_modifiers.items():
            if tag in object_tags:
                total_modifier *= price_modifier
        return total_modifier

    def apply_modifier(self, sim_info:'SimInfo') -> 'None':
        inventory_component = sim_info.get_sim_instance().inventory_component
        if not inventory_component:
            return
        all_modifiers = sim_info.get_sell_price_modifiers()
        modifier_tags = self.sell_price_modifiers.keys()
        for obj in inventory_component:
            current_value = obj.current_value
            if current_value == 0:
                continue
            obj_tags = obj.get_tags()
            if obj_tags.isdisjoint(modifier_tags):
                continue
            total_modifier = self.get_sell_price_modifier_value(obj_tags)
            for modifier in all_modifiers:
                total_modifier *= modifier.get_sell_price_modifier_value(obj_tags)
            new_value = round(current_value*total_modifier)
            inventory_component.visible_storage.distribute_inventory_value_update_message(obj, new_value)

    def remove_modifier(self, sim_info:'SimInfo', handle) -> 'None':
        if not sim_info.is_instanced():
            return
        inventory_component = sim_info.get_sim_instance().inventory_component
        if not inventory_component:
            return
        all_modifiers = sim_info.get_sell_price_modifiers()
        modifier_tags = self.sell_price_modifiers.keys()
        for obj in inventory_component:
            current_value = obj.current_value
            if current_value == 0:
                continue
            if all_modifiers:
                obj_tags = obj.get_tags()
                if obj_tags.isdisjoint(modifier_tags):
                    continue
                total_modifier = 1.0
                for modifier in all_modifiers:
                    if modifier is not self:
                        total_modifier *= modifier.get_sell_price_modifier_value(obj_tags)
                new_value = round(current_value*total_modifier)
            else:
                new_value = current_value
            inventory_component.visible_storage.distribute_inventory_value_update_message(obj, new_value)

