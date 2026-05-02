# Decompiled with unpyc3
from sims4.localization import TunableLocalizedString
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableTuple, TunableEnumEntry, TunableList, TunableMapping, TunableReference
from tag import TunableTag
from tunable_time import TunableTimeSpan
import services

class TrendType(DynamicEnum):
    INVALID = 0

class TrendTuning:
    TREND_DATA = TunableList(description="""
        A list of data about trends.
        """, tunable=TunableTuple(description="""
            The data about this trend.
            """, trend_tag=TunableTag(description="""
                The tag for this trend.
                """, filter_prefixes=('func_trend',)), trend_type=TunableEnumEntry(description="""
                The type of this trend.
                """, tunable_type=TrendType, default=TrendType.INVALID, invalid_enums=(TrendType.INVALID,)), trend_name=TunableLocalizedString(description="""
                The name for this trend. This will show up in a bulleted
                list when a player researches current trends.
                """)))
    TREND_REFRESH_COOLDOWN = TunableTimeSpan(description="""
        The amount of time it takes before trends refresh.
        """, default_days=2)
    TREND_TIME_REMAINING_DESCRIPTION = TunableMapping(description="""
        A mapping of thresholds, in Sim Hours, to descriptions used when
        describing the amount of time remaining in the study trends
        notification.
        """, key_name='sim_hours', key_type=int, value_name='description_string', value_type=TunableLocalizedString())
    TODDLER_CHILD_TREND = TunableTag(description="""
        The tag we use to indicate Toddler or Child trends.
        """, filter_prefixes=('func_trend',))
    CELEBRITY_TREND = TunableTag(description="""
        The tag we use to indicate Celebrity Trends.
        """, filter_prefixes=('func_trend',))
    TRENDLESS_VIDEO_DEFINITION = TunableReference(description="""
        The object definition to use if a Sim records a trendless video.
        """, manager=services.definition_manager(), pack_safe=True)

