# Decompiled with unpyc3
from sims4.tuning.tunable import TunableTuple, Tunable, TunableEnumEntry, OptionalTunable
import clock
import clock_telemetry_helper
import services
import sims4.log
logger = sims4.log.Logger('AdaptiveClockSpeed', default_owner='trevor')
with sims4.reload.protected(globals()):
    first_tick_above_threshold = None
    first_tick_below_threshold = None

class TunableAdaptiveSpeed(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(multipler_type=TunableEnumEntry(description="""
                The clock multiplier type that governs the speed
                multipliers used by the game.
                """, tunable_type=clock.ClockSpeedMultiplierType, default=clock.ClockSpeedMultiplierType.DEFAULT), threshold=Tunable(description="""
                A threshold to compare against the different between the
                sim_now and game_now clock ticks. This must be a non negative
                number. Units: ticks.
                """, tunable_type=int, default=10000), duration=Tunable(description="""
                The duration for which the game has to cross the threshold to
                consider switching the multipler_type. Tune this to zero to
                disable a duration before transition to the other multipliers.
                """, tunable_type=int, default=10000), **kwargs)

class AdaptiveClockSpeed:
    TIME_DIFFERENCE_THRESHOLD = OptionalTunable(description="""
        If enabled, the game will drop into the given time speed multipliers 
        when the difference in ticks between sim_now and game_clock_now
        goes beyond a threshold for a fixed duration.
        
        NOTE: This tuning is shared for all machine specifications and build
        configurations! Its important to note this distinction since you have
        to consider the wide range between the player's build and a GPE's build
        setup.
        """, tunable=TunableTuple(default_speed_multiplier=TunableAdaptiveSpeed(description="""
                The default clock speed multiplier. The game starts with this
                speed multiplier type and always attempts to come back to it if
                the sim_now and game_now clocks are close to each other.
                
                We switch to the reduced speed multiplier only after the
                simulation has deviated for beyond the tuned threshold
                consistently for the tuned duration.
                """), reduced_speed_multiplier=TunableAdaptiveSpeed(description="""
                The clock speed multiplier used when the difference in ticks
                between sim_now and game_now goes beyond the threshold
                consistently for a specified duration of ticks.
                
                Tune the threshold and duration that decide whether we have to
                switch back to the default speed multipliers.
                """)))

    @classmethod
    def update_adaptive_speed(cls):
        global first_tick_above_threshold, first_tick_below_threshold
        if not cls.TIME_DIFFERENCE_THRESHOLD:
            return
        game_clock = services.game_clock_service()
        game_speed = game_clock.clock_speed
        if game_speed == clock.ClockSpeedMode.NORMAL or game_speed == clock.ClockSpeedMode.PAUSED:
            first_tick_above_threshold = None
            first_tick_below_threshold = None
            return
        game_clock_now_ticks = game_clock.now().absolute_ticks()
        diff = game_clock_now_ticks - services.time_service().sim_now.absolute_ticks()
        (threshold, duration) = cls._get_threshold_and_duration(game_clock)
        phase_duration = None
        if diff > threshold:
            first_tick_below_threshold = None
            if first_tick_above_threshold is None:
                first_tick_above_threshold = game_clock_now_ticks
            phase_duration = game_clock_now_ticks - first_tick_above_threshold
            if phase_duration > duration:
                multiplier_type = cls.TIME_DIFFERENCE_THRESHOLD.reduced_speed_multiplier.multipler_type
                if game_clock._set_clock_speed_multiplier_type(multiplier_type):
                    first_tick_above_threshold = None
                    logger.info('[game_clock_now - sim_now] {} > {}. Switching speed multiplier type to {}.', diff, threshold, multiplier_type)
                    clock_telemetry_helper.report_game_clock_is_behind(game_speed, diff)
        else:
            first_tick_above_threshold = None
            if first_tick_below_threshold is None:
                first_tick_below_threshold = game_clock_now_ticks
            phase_duration = game_clock_now_ticks - first_tick_below_threshold
            if phase_duration > duration:
                multiplier_type = cls.TIME_DIFFERENCE_THRESHOLD.default_speed_multiplier.multipler_type
                if game_clock._set_clock_speed_multiplier_type(multiplier_type):
                    first_tick_below_threshold = None
                    logger.info('[game_clock_now - sim_now] {} < {}. Switching speed multiplier type to {}.', diff, threshold, multiplier_type)
        logger.debug('{!s:35} {:7} {} {:7} Duration: {}'.format(game_clock.clock_speed_multiplier_type, diff, '<' if diff < threshold else '>', threshold, phase_duration))

    @classmethod
    def _get_threshold_and_duration(cls, game_clock):
        if game_clock.clock_speed_multiplier_type == cls.TIME_DIFFERENCE_THRESHOLD.default_speed_multiplier:
            threshold = cls.TIME_DIFFERENCE_THRESHOLD.default_speed_multiplier.threshold
            duration = cls.TIME_DIFFERENCE_THRESHOLD.default_speed_multiplier.duration
        else:
            threshold = cls.TIME_DIFFERENCE_THRESHOLD.reduced_speed_multiplier.threshold
            duration = cls.TIME_DIFFERENCE_THRESHOLD.reduced_speed_multiplier.duration
        return (threshold, duration)

    @classmethod
    def get_debugging_metrics(cls):
        game_clock = services.game_clock_service()
        game_clock_now_ticks = game_clock.now().absolute_ticks()
        deviance = game_clock.now().absolute_ticks() - services.time_service().sim_now.absolute_ticks()
        (threshold, duration) = cls._get_threshold_and_duration(game_clock)
        phase_duration = None
        if deviance > threshold:
            if first_tick_above_threshold is not None:
                phase_duration = game_clock_now_ticks - first_tick_above_threshold
        elif first_tick_below_threshold is not None:
            phase_duration = game_clock_now_ticks - first_tick_below_threshold
        return (deviance, threshold, phase_duration, duration)

