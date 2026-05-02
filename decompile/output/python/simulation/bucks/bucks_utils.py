# Decompiled with unpyc3
from bucks.bucks_enums import BucksType, BucksTrackerType
import services
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableTuple, OptionalTunable, TunableEnumSet, TunableReference
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType
import sims4

class BucksUtils:
    BUCK_TYPE_TO_TRACKER_MAP = TunableMapping(description="""
        Maps a buck type to the tracker that uses that bucks type.
        """, key_type=TunableEnumEntry(tunable_type=BucksType, default=BucksType.INVALID, invalid_enums=BucksType.INVALID, pack_safe=True), key_name='Bucks Type', value_type=BucksTrackerType, value_name='Bucks Tracker')
    BUCK_TYPE_TO_DISPLAY_DATA = TunableMapping(description="""
        For each supplied Bucks, a set of UI display data to be used when displaying
        information related to this bucks in the UI.
        """, key_type=TunableEnumEntry(tunable_type=BucksType, default=BucksType.INVALID, invalid_enums=BucksType.INVALID, pack_safe=True), key_name='Bucks Type', value_type=TunableTuple(description="""
            A set of UI display data for one bucks type.
            """, ui_name=TunableLocalizedStringFactory(), cost_string=OptionalTunable(description="""
                Format for displaying interaction names on interactions that
                have this buck as a cost. 0.String is the interaction name. 1 will be the the cost
                amount.
                """, tunable=TunableLocalizedStringFactory()), gain_string=OptionalTunable(description="""
                Format for displaying interaction names on interactions that
                have this buck as a gain. 0.String is the interaction name. 1 will be the the gain
                amount.
                """, tunable=TunableLocalizedStringFactory()), value_string=OptionalTunable(description="""
                A string like \"{0.Money}\" that will be used in UI to display a
                value of this currency.
                """, tunable=TunableLocalizedStringFactory()), headline=OptionalTunable(description="""
                If enabled when this buck updates we will display
                a headline update to the UI for selectable sims.
                """, tunable=TunableReference(description="""
                    The headline that we want to send down.
                    """, manager=services.get_instance_manager(sims4.resources.Types.HEADLINE)))), value_name='Bucks UI Data')
    WALLET_BUCK_TYPES = TunableEnumSet(description="""
        A list of buck types whose values will be displayed in the wallet
        tooltip.
        """, enum_type=BucksType, invalid_enums=BucksType.INVALID, pack_safe=True, export_modes=ExportModes.ClientBinary, binary_type=EnumBinaryExportType.EnumUint32)

    @classmethod
    def get_tracker_for_bucks_type(cls, bucks_type, owner_id=None, add_if_none=False):
        bucks_tracker_type = BucksUtils.BUCK_TYPE_TO_TRACKER_MAP.get(bucks_type)
        if owner_id is None:
            active_household = services.active_household()
            if active_household is not None:
                return active_household.bucks_tracker
        elif bucks_tracker_type == BucksTrackerType.HOUSEHOLD:
            sim_info = services.sim_info_manager().get(owner_id)
            if sim_info is None:
                active_household = services.active_household()
                if active_household is not None:
                    return active_household.bucks_tracker
            elif sim_info.household is not None:
                return sim_info.household.bucks_tracker
        elif bucks_tracker_type == BucksTrackerType.CLUB:
            club_service = services.get_club_service()
            if club_service is None:
                return
            club = club_service.get_club_by_id(owner_id)
            if club is not None:
                return club.bucks_tracker
        elif bucks_tracker_type == BucksTrackerType.SIM:
            sim_info = services.sim_info_manager().get(owner_id)
            if sim_info is not None:
                return sim_info.get_bucks_tracker(add_if_none=add_if_none)
        elif bucks_tracker_type == BucksTrackerType.SMALL_BUSINESS:
            business_service = services.business_service()
            if business_service is not None:
                manager = business_service.get_business_manager_for_sim(owner_id)
                if manager is not None:
                    return manager.get_bucks_tracker()
        elif bucks_tracker_type == BucksTrackerType.DYNASTY:
            dynasty_service = services.dynasty_service()
            if dynasty_service is not None:
                dynasty = dynasty_service.get_sim_dynasty(owner_id)
                if dynasty is not None:
                    return dynasty.bucks_tracker

