# Decompiled with unpyc3
from drama_scheduler.drama_node import DramaNodeUiDisplayType
from sims4.common import Pack
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableList, TunableTuple, OptionalTunable, TunableRegionDescription, TunableEnumEntry, Tunable, TunableEnumSet
from sims4.tuning.tunable_base import ExportModes, GroupNames

class CalendarTuning:
    CALENDAR_FILTER_DATA = TunableList(description="""
        A List of Categories and Filters for use in filtering the Calendar data in the SchedulePane.
        """, tunable=TunableTuple(description="""
            A tuple of Category and the filters for the category.
            """, filters=TunableList(description="""
                Filter data used in the calendar
                """, tunable=TunableTuple(description="""
                    Defines a single filter in the Calendar's filter component.
                    """, filter_name=TunableLocalizedString(description="""
                        The name for this filter displayed in the calendar's filter component.
                        """), region_resource=OptionalTunable(description="""
                        If enabled, only entries from zones within this region will be captured by this fiter.
                        """, tunable=TunableRegionDescription(pack_safe=True)), entry_types=TunableEnumSet(description="""
                        The entries which will be captured by this filter.
                        """, enum_type=DramaNodeUiDisplayType, invalid_enums=[DramaNodeUiDisplayType.NO_UI]), is_birthday_filter=Tunable(description="""
                        If enabled, birthday entries will be captured by this filter.
                        """, tunable_type=bool, default=False), is_work_filter=Tunable(description="""
                        If enabled, work entries will be captured by this filter.
                        """, tunable_type=bool, default=False), is_favorite_filter=Tunable(description="""
                        If enabled, only favorited entries which also match the other criteria, will be captured by this filter.
                        """, tunable_type=bool, default=False), required_packs=TunableEnumSet(description="""
                        If any packs are tuned here, at least one of them must
                        be present for this filter to appear in the UI.
                        """, enum_type=Pack, enum_default=Pack.BASE_GAME), export_class_name='CalendarFilterTuple')), category_name=TunableLocalizedString(description="""
                The string to be used for the name of the category these filters belong to.
                """), export_class_name='CalendarCategoryTuple'), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI)

