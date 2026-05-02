# Decompiled with unpyc3
import operator
from interactions.utils.tunable_icon import TunableIcon
from seasons.seasons_enums import SeasonSegment
from sims4 import random
from sims4.localization import TunableLocalizedString
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable, TunableTuple, TunableMapping, TunableEnumEntry, TunableInterval, Tunable, TunableList, TunableReference
from sims4.tuning.tunable_base import ExportModes, GroupNames
from snippets import define_snippet
from weather.weather_enums import PrecipitationType, WeatherOption, WeatherType, WeatherTypeGroup
import services
import sims4.log
from weather.weather_tuning import TuningPrescribedWeatherType
logger = sims4.log.Logger('forecast', default_owner='iobaid')

class WeatherForecast(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.WEATHER_FORECAST)):
    INSTANCE_TUNABLES = {'calendar_icon': TunableIcon(description="""
            The small icon for this forecast.
            """, export_modes=ExportModes.All), 'calendar_icon_large': TunableIcon(description="""
            The large icon for this forecast.
            """, export_modes=ExportModes.All), 'calendar_icon_mascot': TunableIcon(description="""
            Optional icon to use as the forecast mascot in the calendar.
            """, allow_none=True, export_modes=ExportModes.All), 'forecast_description': TunableLocalizedString(description="""
            The description for this forecast.
            """, export_modes=ExportModes.All), 'forecast_name': TunableLocalizedString(description="""
            The name for this forecast.
            """, export_modes=ExportModes.All), 'prescribed_weather_type': OptionalTunable(description="""
            The types of prescribed weather this forecast counts as
            """, tunable=TuningPrescribedWeatherType()), 'weather_event_time_blocks': TunableMapping(description="""
            The weather events that make up this forecast.  Key is hour of day
            that event would start, value is a list of potential events
            """, key_type=Tunable(tunable_type=int, default=0), value_type=TunableList(description="""
                List of the weather events that can occur in this time block
                """, tunable=TunableTuple(description="""
                    A tuple of information for the weather event.
                    """, weather_event=TunableReference(description="""
                        The weather event.
                        """, manager=services.get_instance_manager(sims4.resources.Types.WEATHER_EVENT), class_restrictions=('WeatherEvent',), pack_safe=True), duration=TunableInterval(description="""
                        Minimum and maximum time, in sim hours, this event can last.
                        """, tunable_type=float, default_lower=1, default_upper=4), weight=Tunable(description="""
                        Weight of this event being selected.
                        """, tunable_type=int, default=1)))), 'weather_ui_override': TunableMapping(description="""
            If set, this overrides the weather type that is shown for the
            specified group.
            """, key_type=TunableEnumEntry(tunable_type=WeatherTypeGroup, default=WeatherTypeGroup.UNGROUPED, invalid_enums=(WeatherTypeGroup.UNGROUPED,)), value_type=TunableEnumEntry(tunable_type=WeatherType, default=WeatherType.UNDEFINED, invalid_enums=(WeatherType.UNDEFINED,)), tuning_group=GroupNames.SPECIAL_CASES)}

    @classmethod
    def get_weather_event(cls, options, thunder_snow_storms_option):
        weather_schedule = []
        for (beginning_hour, event_list) in cls.weather_event_time_blocks.items():
            weather_schedule.append((beginning_hour, event_list))
        weather_schedule.sort(key=operator.itemgetter(0))
        time_of_day = services.time_service().sim_now
        hour_of_day = time_of_day.hour()
        entry = weather_schedule[-1]
        weather_events = entry[1]
        for entry in weather_schedule:
            if entry[0] <= hour_of_day:
                weather_events = entry[1]
            else:
                break
        weighted_events = [(weather_event.weight, weather_event) for weather_event in weather_events if is_prescribed_weather_supported(weather_event.weather_event.prescribed_weather_type, options, thunder_snow_storms_option)]
        if not weighted_events:
            weighted_events = [(weather_event.weight, weather_event) for weather_event in weather_events]
            logger.error("Could not randomly select weather from the forecast's schedule for hour {} as all weathers in the time block were disabled. Does the forecast {} have missing prescribed type?", hour_of_day, cls)
        chosen_weather_event = random.weighted_random_item(weighted_events)
        if chosen_weather_event is None:
            return (None, None)
        return (chosen_weather_event.weather_event, chosen_weather_event.duration.random_float())

    @classmethod
    def is_snowy(cls):
        if cls.prescribed_weather_type is None:
            return False
        return cls.prescribed_weather_type.snow or cls.prescribed_weather_type.blizzard

    @classmethod
    def is_rainy(cls):
        if cls.prescribed_weather_type is None:
            return False
        return cls.prescribed_weather_type.rain or cls.prescribed_weather_type.storm

(TunableWeatherForecastListReference, TunableWeatherForecastListSnippet) = define_snippet('weather_forcast_list', TunableList(tunable=TunableTuple(description="""
            A tuple of forecast and weight.
            """, forecast=TunableReference(description="""
                The weather forecast.
                """, manager=services.get_instance_manager(sims4.resources.Types.WEATHER_FORECAST), class_restrictions=('WeatherForecast',), pack_safe=True), weight=Tunable(description="""
                Weight of this forecast being selected.
                """, tunable_type=int, default=1))))
(TunableWeatherSeasonalForecastsReference, TunableWeatherSeasonalForecastsSnippet) = define_snippet('weather_seasonal_forecasts', TunableMapping(key_type=TunableEnumEntry(description="""
            The part of the season.
            """, tunable_type=SeasonSegment, default=SeasonSegment.MID), value_type=TunableWeatherForecastListReference(description="""
            Potential forecasts for this part of the season.
            """, pack_safe=True)))

def is_prescribed_weather_supported(prescribed_weather_type, options, thunder_snow_storms_enabled, snow_safe=True, rain_safe=True):
    if prescribed_weather_type is None:
        return True
    if prescribed_weather_type.rain and (not rain_safe or options[PrecipitationType.RAIN] == WeatherOption.WEATHER_DISABLED):
        return False
    if prescribed_weather_type.snow and (not snow_safe or options[PrecipitationType.SNOW] == WeatherOption.WEATHER_DISABLED):
        return False
    if prescribed_weather_type.storm and (not rain_safe or options[PrecipitationType.RAIN] == WeatherOption.DISABLE_STORMS):
        return False
    if prescribed_weather_type.blizzard and (not snow_safe or options[PrecipitationType.SNOW] == WeatherOption.DISABLE_STORMS):
        return False
    elif prescribed_weather_type.thunder_snow_storms and not (snow_safe and thunder_snow_storms_enabled):
        return False
    return True

