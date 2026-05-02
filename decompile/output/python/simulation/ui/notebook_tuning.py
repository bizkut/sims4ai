# Decompiled with unpyc3
from interactions.utils.tunable_icon import TunableIconAllPacks
from sims4.localization import TunableLocalizedString
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableTuple, OptionalTunable, Tunable, TunableReference
import enum
import services
import sims4.resources
logger = sims4.log.Logger('Notebook', default_owner='camilogarcia')

class NotebookCategories(DynamicEnum, partitioned=True):
    INVALID = 1

class NotebookSubCategories(DynamicEnum, partitioned=True):
    INVALID = 1

class NotebookEntryType(enum.Int):
    EXPANDABLE_DATA = 0
    NUMBERED_DATA = 1
    ICON_DESCRIPTION_DATA = 2
    EXPANDABLE_SINGLE = 3
    NOTEBOOK_EXPANDABLE_SECRET_SCANDAL = 4

class NotebookTuning:
    NOTEBOOK_CATEGORY_MAPPING = TunableMapping(description="""
        A mapping from a notebook category ID to its shared category tuning 
        data.
        """, key_type=TunableEnumEntry(description="""
            Category type.
            """, tunable_type=NotebookCategories, default=NotebookCategories.INVALID, pack_safe=True), value_type=TunableTuple(description="""
            Global data associated to a notebook category.
            """, category_name=TunableLocalizedString(description="""
                Name corresponding a the notebook category.
                """), category_description=OptionalTunable(description="""
                Description corresponding to the notebook category.
                """, tunable=TunableLocalizedString()), category_icon=TunableIconAllPacks(description="""
                Icon to display on the notebook UI corresponding to a category.
                """, allow_none=True), category_large_icon=TunableIconAllPacks(description="""
                Large version of the icon to display on the notebook UI corresponding to a category.
                """), display_subcategory_title=Tunable(description="""
                If True, it will be displayed the selected subcategory name.
                """, tunable_type=bool, default=False), subcategories=TunableMapping(description="""
                A mapping from a notebook category ID to its global tuning data.
                """, key_type=TunableEnumEntry(description="""
                    Subcategory type.
                    """, tunable_type=NotebookSubCategories, default=NotebookSubCategories.INVALID, pack_safe=True), value_type=TunableTuple(description="""
                    Mapping of subcategory ID to the shared subcategory data.
                    """, subcategory_name=TunableLocalizedString(description="""
                        Name corresponding to a notebook subcategory.
                        """), subcategory_icon=TunableIconAllPacks(description="""
                        Icon to display on the notebook UI corresponding to a 
                        subcategory.
                        """, allow_none=True), subcategory_tooltip=TunableLocalizedString(description="""
                        Tooltip to be displayed when a player mouses over a
                        subcategory icon.
                        """, allow_none=True), is_sortable=OptionalTunable(description="""
                        If enabled, entries of subcategory will be presented 
                        sorted alphabetically.
                        """, tunable=TunableTuple(include_new_entry=Tunable(description="""
                                If checked, the entries that has new entry
                                tag will be sorted.
                                """, tunable_type=bool, default=False))), format_type=TunableEnumEntry(description="""
                        Type of entry this notification will look like no the UI.
                        - Expandable data corresponds to rows of data that expands into
                          subitems.  For example: Scientist serums will have an expandable
                          option to display the ingredients for the serums.
                        - Numbered data corresponds to a list of items to be numbered
                          as they become available.  For example: Detective notes get 
                          displayed a a numbered list.
                        - Icon description data corresponds at an entry of an icon with
                          some text describing it.  For example detective evidence.
                        """, tunable_type=NotebookEntryType, default=NotebookEntryType.EXPANDABLE_DATA), show_max_entries=OptionalTunable(Tunable(description="""
                        If this is tuned, UI will use this value to display
                        the amount of missing entries for a subcategory.
                        For example if we tune this value to 3 and we 
                        unlock a notebook entry UI will display the data
                        for the one entry that was unlocked but will display
                        an empty UI field showing the player its missing 
                        two more.
                        """, tunable_type=int, default=1)), entry_list_texts=TunableTuple(description="""
                        Text that will be shown in entry list.
                        """, has_list_text=OptionalTunable(description="""
                            Text that will be shown when entry has list.
                            """, tunable=TunableLocalizedString()), no_list_text=OptionalTunable(description="""
                            Text that will be shown when entry has no list.
                            """, tunable=TunableLocalizedString()))))))

    @classmethod
    def get_category_id(cls, subcategory_id):
        for (key, value) in cls.NOTEBOOK_CATEGORY_MAPPING.items():
            for subcat_id in value.subcategories:
                if subcat_id == subcategory_id:
                    return key

class NotebookCustomTypeTuning:
    BAIT_NOTEBOOK_ENTRY = TunableReference(description="""
        Reference to the notebook entry tuning which will correspond to the 
        fishing bait notebook entry where we will get all the shared 
        tunables.
        """, manager=services.get_instance_manager(sims4.resources.Types.NOTEBOOK_ENTRY), class_restrictions='NotebookEntryBait')

