# Decompiled with unpyc3
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableReference, Tunable, TunableResourceKey, TunableEnumEntry, TunableMapping, TunableTuple
from sims4.tuning.tunable_base import ExportModes
import enum
import services
import sims4.resources

class SpecialPieMenuCategoryType(enum.Int):
    NO_CATEGORY = 0
    MORE_CATEGORY = 1

class PieMenuCategory(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY)):
    INSTANCE_TUNABLES = {'_display_name': TunableLocalizedStringFactory(description="""
            Localized name of this category""", export_modes=ExportModes.All), '_icon': TunableResourceKey(description="""
            Icon to be displayed in the pie menu
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, export_modes=ExportModes.All), '_collapsible': Tunable(description="""
            If enabled, when this category only has one item inside, that item will show on the pie menu without going through this category.
            If disabled, the user will always go through this category, regardless of the number of entries within.""", tunable_type=bool, default=True, export_modes=ExportModes.All), '_parent': TunableReference(description="""
            Parent category.
            """, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY), allow_none=True, export_modes=ExportModes.All), '_special_category': TunableEnumEntry(description="""
            Designate this category as a special category.  Most will be NO_CATEGORY.
            """, tunable_type=SpecialPieMenuCategoryType, default=SpecialPieMenuCategoryType.NO_CATEGORY, export_modes=ExportModes.All), '_display_priority': Tunable(description="""
            The display priority of this category.
            """, tunable_type=int, default=1, export_modes=ExportModes.All), 'mood_overrides': TunableMapping(description="""
            If sim matches mood, tooltip and display name of category will
            be updated with tuned values.
            """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.MOOD)), value_type=TunableTuple(name_override=TunableLocalizedStringFactory(description="""
                   Localized name of this category
                   """, allow_none=True), tooltip=TunableLocalizedStringFactory(description="""
                   Tooltip for the new category.
                   """, allow_none=True), export_class_name='text_overrides'), key_value_type=None, key_name='mood', value_name='override_data', tuple_name='mood_to_override_data', export_modes=(ExportModes.ClientBinary,)), 'always_show_disabled_interactions': Tunable(description="""
            If enabled, display all disabled interactions under this category, 
            even if they all have the same disabled tooltip.
            """, tunable_type=bool, default=False, export_modes=ExportModes.All)}

