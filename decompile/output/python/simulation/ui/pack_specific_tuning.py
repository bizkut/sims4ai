# Decompiled with unpyc3
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableEnumFlags, TunableMapping, TunableReference, TunableTuple, OptionalTunable
from sims4.tuning.tunable_base import ExportModes
from venues.venue_enums import VenueFlags
import services
import sims4.resources
logger = sims4.log.Logger('PackSpecificTuning', default_owner='stjulien')

def verify_venue_tuning(instance_class, tunable_name, source, value, **kwargs):
    venue_manager = services.get_instance_manager(sims4.resources.Types.VENUE)
    remapped_keys = venue_manager.remapped_keys
    if remapped_keys is not None:
        for (stripped_key, pack_specific_key) in remapped_keys.items():
            if pack_specific_key.group != 0:
                venue_tuning = venue_manager.get(stripped_key)
                if venue_tuning is not None and (not venue_tuning.hide_from_buildbuy_ui and venue_tuning.gallery_upload_venue_type is None) and value.get(venue_tuning) is None:
                    logger.error('PackSpecificTuning for venue is missing. {}', venue_tuning)

class PackSpecificTuning:
    VENUE_PACK_TUNING = TunableMapping(description="""
        Venue tuning that is needed by UI when that venue's pack is not installed.
        """, key_name='venue_id', key_type=TunableReference(description="""
            Reference to the venue that this data represents
            """, manager=services.get_instance_manager(sims4.resources.Types.VENUE), pack_safe=True), value_name='data', value_type=TunableTuple(description="""
            Venue data that is shown in the UI when this venue's pack is not installed.
            """, gallery_download_venue=OptionalTunable(description="""
                If tuned, the tuned venue tuning will be substituted if this
                venue is downloaded from the gallery by a player who is not
                entitled to it. The default behavior is to substitute the
                generic venue. This tuned venue will also determine download
                compatibility (for instance, only residential venues can be 
                downloaded to owned residential venues).
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.VENUE))), venue_name=TunableLocalizedStringFactory(description="""
                Name that will be displayed for the venue when the pack containing 
                that venue is not installed
                """), venue_flags=TunableEnumFlags(description="""
                Venue flags used to mark a venue with specific properties.
                """, enum_type=VenueFlags, allow_no_flags=True, default=VenueFlags.NONE), export_class_name='VenueDataTuple'), tuple_name='VenuePackTuning', export_modes=ExportModes.All, verify_tunable_callback=verify_venue_tuning)

