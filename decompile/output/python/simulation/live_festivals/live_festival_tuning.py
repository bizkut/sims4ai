# Decompiled with unpyc3
from live_events.live_event_service import LiveEventName
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, Tunable, TunableTuple, TunableWorldDescription, TunableLotDescription, TunableResourceKey, TunableRange, TunableEnumEntry
from sims4.tuning.tunable_base import ExportModes
import enum
import sims4.resources
logger = sims4.log.Logger('Live Festival Tuning', default_owner='asantos')

class LiveFestivalEventState(enum.Int):
    ACTIVE = 0
    DISABLED = 1

class LiveFestivalTuning:

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value, **kwargs):
        for (festival_key, festival_data) in value.items():
            if festival_data.live_event_name != festival_key.name:
                logger.error('Live festival {} has field Live Event Name set different to its key name.', festival_key.name, owner='asantos')

    LIVE_FESTIVAL_EVENT_DATA = TunableMapping(description="""
        Defines event data for live events.
        """, key_type=TunableEnumEntry(description="""
            Festival event key.
            """, tunable_type=LiveEventName, default=LiveEventName.DEFAULT, invalid_enums=(LiveEventName.DEFAULT,)), value_type=TunableTuple(description="""
            Defines a live festival event
            """, name=TunableLocalizedString(description="""
                User-facing name for festival to be displayed in UI.
                """), street=TunableWorldDescription(description="""
                Reference to the street associated with this festival.
                """, pack_safe=True), lot=TunableLotDescription(description="""
                Reference to the lot associated with this festival.
                """, pack_safe=True), start_date=TunableTuple(description="""
                Date and time (UTC) for when the event is expected to start.
                """, display_name='Start Date (UTC)', export_class_name='TunableChallengeDateTuple', year=TunableRange(description="""
                    Year
                    """, tunable_type=int, default=2021, minimum=2014), month=TunableRange(description="""
                    Month
                    """, tunable_type=int, default=1, minimum=1, maximum=12), day=TunableRange(description="""
                    Day
                    """, tunable_type=int, default=1, minimum=1, maximum=31), hour=TunableRange(description="""
                    Hour (24-hour)
                    """, tunable_type=int, default=0, minimum=0, maximum=23), minute=TunableRange(description="""
                    Minute
                    """, tunable_type=int, default=0, minimum=0, maximum=59)), end_date=TunableTuple(description="""
                Date and time (UTC) for when the event is expected to end.
                """, display_name='End Date (UTC)', export_class_name='TunableChallengeDateTuple', year=TunableRange(description="""
                    Year
                    """, tunable_type=int, default=2021, minimum=2014), month=TunableRange(description="""
                    Month
                    """, tunable_type=int, default=1, minimum=1, maximum=12), day=TunableRange(description="""
                    Day
                    """, tunable_type=int, default=1, minimum=1, maximum=31), hour=TunableRange(description="""
                    Hour (24-hour)
                    """, tunable_type=int, default=0, minimum=0, maximum=23), minute=TunableRange(description="""
                    Minute
                    """, tunable_type=int, default=0, minimum=0, maximum=59)), festival_time=TunableTuple(description="""
                In-game time of festival.
                """, day=TunableRange(description="""
                    Day of week, 0 = sunday, 6 = saturday.
                    """, tunable_type=int, default=0, minimum=0, maximum=6), hour=TunableRange(description="""
                    Hour (24-hour)
                    """, tunable_type=int, default=0, minimum=0, maximum=23), duration=Tunable(description="""
                    Duration of festival (estimated) in minutes.
                    """, tunable_type=int, default=0), export_class_name='LiveFestivalEventDate'), street_description_image=TunableResourceKey(description="""
                An image which is shown on the map street description tooltip
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), live_event_name=Tunable(description="""
                The name of this live festival, as defined by the PMs in the UM message that triggers it.
                This is needed so client can map festivals to their names from the UM messages.
                This should be the same as the name picked as the key for this festival.
                """, tunable_type=str, default='', allow_empty=False), state=TunableEnumEntry(description="""
                The active state of the event
                """, tunable_type=LiveFestivalEventState, default=LiveFestivalEventState.ACTIVE), export_class_name='LiveFestivalEvent'), verify_tunable_callback=_verify_tunable_callback, export_modes=ExportModes.ClientBinary, tuple_name='LiveFestivalEventMap')

