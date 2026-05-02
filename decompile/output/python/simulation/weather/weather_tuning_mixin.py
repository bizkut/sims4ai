# Decompiled with unpyc3
import enum
from seasons.seasons_enums import SeasonType
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry
from weather.weather_enums import SnowBehavior
from weather.weather_forecast import TunableWeatherSeasonalForecastsReference, TunableWeatherForecastListReference

class WeatherTuningMixin:
    INSTANCE_TUNABLES = {'weather': TunableMapping(description="""
            Forecasts for this location for the various seasons
            """, key_type=TunableEnumEntry(description="""
                The Season.
                """, tunable_type=SeasonType, default=SeasonType.SPRING), value_type=TunableWeatherSeasonalForecastsReference(description="""
                The forecasts for the season by part of season
                """, pack_safe=True)), 'weather_no_seasons': TunableWeatherForecastListReference(description="""
            Forecast(s) for this location for players without EP05 installed
            """, pack_safe=True, allow_none=True), 'snow_behavior': TunableMapping(description="""
            Snow behavior for this location for the various seasons
            Defaults to NO_SNOW if not tuned for the current season
            If set to PERMANENT, it will also set initial water to frozen
            and windows to frosted
            """, key_type=TunableEnumEntry(description="""
                The Season.
                """, tunable_type=SeasonType, default=SeasonType.SPRING), value_type=TunableEnumEntry(description="""
                How snow behaves during this season at this location
                """, tunable_type=SnowBehavior, default=SnowBehavior.NO_SNOW)), 'snow_behavior_no_seasons': TunableEnumEntry(description="""
            How snow behaves during this season at this location
            """, tunable_type=SnowBehavior, default=SnowBehavior.NO_SNOW)}

