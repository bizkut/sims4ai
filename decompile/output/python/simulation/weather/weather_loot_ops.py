# Decompiled with unpyc3
import sims4
from interactions.utils.loot_basic_op import BaseLootOperation
from seasons.seasons_enums import SeasonType, SeasonSetSource
from sims4.tuning.tunable import TunableInterval, OptionalTunable, TunableEnumEntry, TunableSimMinute, TunableReference
from weather.weather_forecast import TunableWeatherSeasonalForecastsReference
import services

class WeatherStartEventLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'weather_event': TunableReference(description="""
            The weather event to start.
            """, manager=services.get_instance_manager(sims4.resources.Types.WEATHER_EVENT), class_restrictions=('WeatherEvent',)), 'duration': TunableInterval(description="""
            How long the event should last, in hours.
            """, tunable_type=float, minimum=1.0, default_lower=1.0, default_upper=2.0)}

    def __init__(self, *args, weather_event, duration, **kwargs):
        super().__init__(*args, **kwargs)
        self.weather_event = weather_event
        self.duration = duration

    def _apply_to_subject_and_target(self, subject, target, resolver):
        weather_service = services.weather_service()
        if weather_service is not None:
            weather_service.start_weather_event(self.weather_event, self.duration.random_float())

class WeatherSetOverrideForecastLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'weather_forecast': OptionalTunable(description="""
            The forecast to use as override.
            """, tunable=TunableWeatherSeasonalForecastsReference(), disabled_name='reset_to_default')}

    def __init__(self, *args, weather_forecast, **kwargs):
        super().__init__(*args, **kwargs)
        self.weather_forecast = weather_forecast

    def _apply_to_subject_and_target(self, subject, target, resolver):
        weather_service = services.weather_service()
        if weather_service is not None:
            weather_service.set_override_forecast(self.weather_forecast)

class WeatherSetSeasonLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'season': TunableEnumEntry(description="""
            The target season.
            """, tunable_type=SeasonType, default=SeasonType.WINTER), 'interpolation_time': TunableSimMinute(description="""
            The time over which the interpolation to the new season should
            occur.
            """, default=20)}

    def __init__(self, *args, season, interpolation_time, **kwargs):
        super().__init__(*args, **kwargs)
        self.season = season
        self.interpolation_time = interpolation_time

    def _apply_to_subject_and_target(self, subject, target, resolver):
        season_service = services.season_service()
        if season_service is not None:
            season_service.reset_region_season_params()
            season_service.set_season(self.season, SeasonSetSource.LOOT, interp_time=self.interpolation_time)

