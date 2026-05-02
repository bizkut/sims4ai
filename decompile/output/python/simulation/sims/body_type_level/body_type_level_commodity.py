# Decompiled with unpyc3
from __future__ import annotations
import sims4
from sims.outfits.outfit_enums import BodyType
from sims.sim_info_types import SpeciesExtended, Age
from sims4.tuning.tunable import TunableRange, TunableList, TunableEnumEntry, TunableEnumSet
from statistics.commodity import TunableCommodityState, Commodity
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
logger = sims4.log.Logger('BodyTypeLevelCommodity', default_owner='skorman')
with sims4.reload.protected(globals()):
    BODY_TYPE_TO_LEVEL_COMMODITY = {}

class TunableBodyTypeLevelCommodityState(TunableCommodityState):

    def __init__(self, **kwargs):
        super().__init__(body_type_client_level=TunableRange(description="""
                The integer representation of this state (level) 
                on the client.
                """, tunable_type=int, minimum=0, default=0), **kwargs)

class BodyTypeLevelCommodity(Commodity):
    INSTANCE_TUNABLES = {'states': TunableList(description="""
             Commodity states based on thresholds. This should be ordered
             from lowest to highest value. If the higher the value the worse the
             commodity gets, check the field 'States Ordered Best To Worst'.
             """, tunable=TunableBodyTypeLevelCommodityState()), 'body_type': TunableEnumEntry(description="""
            The body type this commodity is associated with.
            """, tunable_type=BodyType, default=BodyType.NONE, invalid_enums=(BodyType.NONE,)), 'eligible_species': TunableEnumSet(description="""
            Only species in this list will have the commodity added to them.
            """, enum_type=SpeciesExtended, enum_default=SpeciesExtended.HUMAN, default_enum_list=frozenset((SpeciesExtended.HUMAN,))), 'ages_allowed': TunableEnumSet(description="""
            Valid ages for this commodity to exist in.""", enum_type=Age, enum_default=Age.ADULT, default_enum_list=[Age.BABY, Age.TODDLER, Age.CHILD, Age.TEEN, Age.YOUNGADULT, Age.ADULT, Age.ELDER])}

    @classmethod
    def _tuning_loaded_callback(cls):
        super()._tuning_loaded_callback()
        if cls.body_type in BODY_TYPE_TO_LEVEL_COMMODITY:
            logger.error('Multiple BodyTypeLevelCommodities found for BodyType {}. Please check tuning.', cls.body_type)
        BODY_TYPE_TO_LEVEL_COMMODITY[cls.body_type] = cls
        cls._level_to_commodity_state = {state.body_type_client_level: state for state in cls.commodity_states}

    @classmethod
    def _verify_tuning_callback(cls):
        client_level_values = [state.body_type_client_level for state in cls.states]
        if len(client_level_values) != len(set(client_level_values)):
            logger.error('Duplicate Body Type Client Levels found in commodity states for {}.', cls)

    def is_valid_for_age(self, age:'Age') -> 'bool':
        if age in self.ages_allowed:
            return True
        return False

    def _set_state(self, new_state_index, current_value, apply_state_enter_loot=False, send_client_update=True):
        new_state = self.commodity_states[new_state_index]
        sim = self.tracker.owner
        if sim is None or not sim.is_sim:
            logger.error('BodyTypeLevelCommodity {} has an owner that is not a sim, which is not allowed. Owner is {}.', self, sim)
            if self._current_state_index is None:
                self._current_state_index = self.get_state_index()
            return
        body_type_level_tracker = sim.body_type_level_tracker
        if body_type_level_tracker is None:
            if self._current_state_index is None:
                self._current_state_index = self.get_state_index()
            return
        body_type_level_tracker.request_client_level_change(self.body_type, new_state.body_type_client_level)
        super()._set_state(new_state_index, current_value, apply_state_enter_loot=apply_state_enter_loot, send_client_update=send_client_update)

    def set_level(self, level):
        if self._current_state_index is not None and self.commodity_states[self._current_state_index].body_type_client_level == level:
            return
        state = self._level_to_commodity_state.get(level)
        if state is None:
            logger.error('Could not set {} to level {} because no matching commodity state was found. Please check tuning.', self, level)
            return
        self.set_value(state.value)

    def get_level(self):
        if self._current_state_index is None:
            return 0
        return self.commodity_states[self._current_state_index].body_type_client_level

