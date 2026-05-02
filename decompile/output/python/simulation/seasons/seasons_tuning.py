# Decompiled with unpyc3
from seasons.seasons_enums import SeasonType, SeasonLength
from sims4.resources import Types
from sims4.tuning.tunable import TunableEnumEntry, TunableMapping, TunableReference, HasTunableSingletonFactory, AutoFactoryInit, TunableTuple
from tunable_time import TunableTimeOfWeek, Days, TunableTimeSpan
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType
import services

class StartingSeason(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'default_season': TunableEnumEntry(description="""
            First season player starts the game as, unless the condition in
            alternate season threshold is met.
            """, tunable_type=SeasonType, default=SeasonType.FALL), 'alternate_season': TunableTuple(description="""
            First season the player starts with upon introduction to Seasons,
            if the current time is past the threshold specified.
            """, season=TunableEnumEntry(tunable_type=SeasonType, default=SeasonType.SUMMER), threshold=TunableTimeOfWeek(description="""
                If, upon first introduction to Seasons gameplay, the player is past
                this time of the week, we will use the alternate season specified
                """, default_day=Days.WEDNESDAY))}

class SeasonsTuning:
    STARTING_SEASON = StartingSeason.TunableFactory()
    SEASON_LENGTH_OPTIONS = TunableMapping(description="""
        A mapping of individual season length options to the length of time
        they are set to.
        """, key_type=TunableEnumEntry(tunable_type=SeasonLength, default=SeasonLength.NORMAL, binary_type=EnumBinaryExportType.EnumUint32), value_type=TunableTimeSpan(description="""
            Length of this season option, in days.
            """, default_days=7, locked_args={'hours': 0, 'minutes': 0}, export_modes=ExportModes.All), tuple_name='SeasonLengthOptions', export_modes=ExportModes.All)
    SEASON_TYPE_MAPPING = TunableMapping(description="""
        A mapping of the season type to the season resource it will use.
        """, key_type=TunableEnumEntry(description="""
            The season.
            """, tunable_type=SeasonType, default=SeasonType.SUMMER), value_type=TunableReference(description="""
            Season resource that will be mapped to this season.
            """, manager=services.get_instance_manager(Types.SEASON), pack_safe=True))

