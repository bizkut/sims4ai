# Decompiled with unpyc3
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunablePackSafeReference, TunableVariant, TunableEnumEntry
import enum
import services
import sims4.log
logger = sims4.log.Logger('ButlerLootOps', default_owner='camilogarcia')

class ButlerSituationStates(enum.Int):
    DEFAULT = 1
    CLEANING = 2
    GARDENING = 3
    CHILDCARE = 4
    REPAIR = 5

class ButlerSituationStateChange(BaseLootOperation):
    FACTORY_TUNABLES = {'butler_situation': TunablePackSafeReference(description="""
            The Situation who's state will change.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION)), 'operation': TunableVariant(description="""
            Enable or disable operation for tuned tone.
            """, locked_args={'enable': True, 'disable': False}, default='enable'), 'situation_state': TunableEnumEntry(description="""
            Situation state for the butler that should be enabled or disabled
            depending on the operation.
            """, tunable_type=ButlerSituationStates, default=ButlerSituationStates.DEFAULT, invalid_enums=(ButlerSituationStates.DEFAULT,))}

    def __init__(self, *args, butler_situation, operation, situation_state, **kwargs):
        super().__init__(*args, **kwargs)
        self._butler_situation = butler_situation
        self._operation = operation
        self._situation_state = situation_state

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if subject is None:
            return
        situation_manager = services.get_zone_situation_manager()
        butler_situation = situation_manager.get_situation_by_type(self._butler_situation)
        if butler_situation is None:
            logger.error('Sim {} trying to switch situation state {} while not running the butler situation', subject, self._situation_state)
            return
        if self._operation:
            butler_situation.enable_situation_state(self._situation_state)
        else:
            butler_situation.disable_situation_state(self._situation_state)

