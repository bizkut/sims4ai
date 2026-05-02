# Decompiled with unpyc3
import services
import sims4
from clock import ClockSpeedMultiplierType
from interactions.liability import Liability
from sims4.tuning.tunable import AutoFactoryInit, HasTunableFactory, TunableEnumEntry
logger = sims4.log.Logger('ChangeClockSpeedsLiability', default_owner='jmorrow')

class ChangeClockSpeedsLiability(Liability, HasTunableFactory, AutoFactoryInit):
    LIABILITY_TOKEN = 'ChangeClockSpeedLiability'
    FACTORY_TUNABLES = {'clock_speed_multipliers_override': TunableEnumEntry(description="""
             The clock speed multipliers to override the GameClock with for
             the duration of the interaction. See \"Clock Speed Type Multiplier Map\"
             in clock.tuning.
             """, tunable_type=ClockSpeedMultiplierType, default=ClockSpeedMultiplierType.DEFAULT)}

    def __init__(self, interaction, **kwargs):
        super().__init__(**kwargs)
        self._interaction = interaction

    def on_run(self):
        game_clock = services.game_clock_service()
        success = game_clock.set_clock_speed_multiplier_type_override(self.clock_speed_multipliers_override)
        if not success:
            logger.error('Trying to add multiple ClockSpeedMultiplierType overrides at the same time. This is not supported.', owner='jmorrow')

    def release(self):
        game_clock = services.game_clock_service()
        game_clock.clear_clock_speed_multiplier_type_override()

    def should_transfer(self, continuation):
        return False

