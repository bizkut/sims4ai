# Decompiled with unpyc3
import services
from interactions.utils.tunable_icon import TunableIcon
from sims.sim_info_types import Age
from sims4.localization import TunableLocalizedString
from sims4.log import Logger
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableSet, TunableReference, TunableRange, Tunable, OptionalTunable, TunableEnumSet
from sims4.resources import Types as ResourceTypes
from sims4.tuning.tunable_base import ExportModes, GroupNames
logger = Logger('CasPreferences', default_owner='mjuskelis')

class CasPreferenceGroup(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(ResourceTypes.CAS_PREFERENCE_GROUP)):
    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            The name of this group.
            """, export_modes=ExportModes.ClientBinary), 'header_name': TunableLocalizedString(description="""
            The name of this group that we want to use in header contexts.
            """, export_modes=ExportModes.ClientBinary), 'detailed_description': TunableLocalizedString(description="""
            A description used to help explain what this group represents.
            Used as a tooltip for the group's tab in CAS.
            """, export_modes=ExportModes.ClientBinary), 'categories': TunableSet(description="""
            The categories that are in this group.
            """, tunable=TunableReference(description='\n                ', manager=services.get_instance_manager(ResourceTypes.CAS_PREFERENCE_CATEGORY), pack_safe=True, export_modes=ExportModes.All), export_modes=ExportModes.All), 'icon': TunableIcon(description="""
            The icon that represents this group.
            """, export_modes=ExportModes.ClientBinary), 'icon_selected': TunableIcon(description="""
            The icon to show when this group is selected.
            """, export_modes=ExportModes.ClientBinary), 'help_tooltip': TunableLocalizedString(description="""
            The tooltip to use on the help icon in CAS when this group
            is selected.
            
            Parameters:
            1. This group's capacity.
            2. This group's name.
            """, export_modes=ExportModes.ClientBinary), 'capacity': TunableRange(description="""
            The number of preferences from this group that can be selected.
            """, tunable_type=int, minimum=1, default=15, export_modes=ExportModes.All), 'telemetry_name': Tunable(description="""
            The telemetry name for this preference group. Defining this field will
            cause the number of traits on a given Sim to be counted for GAME:CASS:EXIT
            telemetry.
            """, tunable_type=str, default=None, export_modes=ExportModes.ClientBinary), 'timeline_label_name': Tunable(description="""
            The name of the label that we want to use for this preference group.
            This is used in several places in the UI.
            """, tunable_type=str, default='preference', tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'items_name_positive': TunableLocalizedString(description="""
            The name of the 'positive' items for this group,
            such as 'Likes'. Should be plural.
            """, export_modes=ExportModes.All), 'items_name_negative': TunableLocalizedString(description="""
            The name of the 'negative' items for this group,
            such as 'Dislikes'. Should be plural.
            """, export_modes=ExportModes.All), 'items_name_positive_header_formatted': TunableLocalizedString(description="""
            A version of Items Name Positive,
            formatted as a header.
            """, export_modes=ExportModes.ClientBinary), 'items_name_negative_header_formatted': TunableLocalizedString(description="""
            A version of Items Name Negative,
            formatted as a header.
            """, export_modes=ExportModes.ClientBinary), 'show_flair': Tunable(description="""
            If checked, it will turn on a flair (glow) to call player's attention to that group
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'none_selected_text': TunableLocalizedString(description="""
            The text we want to use for this preference group when a sim 
            has not selected any items for this group.
            """, export_modes=ExportModes.ClientBinary), 'ages': TunableEnumSet(description="""
            The allowed ages for this Preference Group.
            """, enum_type=Age, enum_default=None, export_modes=ExportModes.ClientBinary, allow_none=False), 'randomization_minimum_required_likes': TunableRange(description="""
            When randomizing, what are the minimum number of likes
            that must be selected?
            """, tunable_type=int, minimum=1, default=1, export_modes=ExportModes.All), 'randomization_minimum_required_dislikes': TunableRange(description="""
            When randomizing, what are the minimum number of dislikes
            that must be selected?
            """, tunable_type=int, minimum=1, default=1, export_modes=ExportModes.All), 'counter_text': TunableLocalizedString(description="""
            The text we want to use for this preference group to show the number
            of selected likes/dislikes for each category.
            """, export_modes=ExportModes.ClientBinary), 'like_button_text': TunableLocalizedString(description="""
            The text we want to use for this preference group to select that
            the sim likes the category.
            """, export_modes=ExportModes.ClientBinary), 'dislike_button_text': TunableLocalizedString(description="""
            The text we want to use for this preference group to select that
            the sim dislikes the category.
            """, export_modes=ExportModes.ClientBinary)}

    @classmethod
    def _verify_tuning_callback(cls):
        max_possible_preferences = 0
        minimum_needed = cls.randomization_minimum_required_likes + cls.randomization_minimum_required_dislikes
        for category in cls.categories:
            max_possible_preferences += category._randomization_number_of_preferences.upper_bound
        if max_possible_preferences < minimum_needed:
            logger.error("""Preference Group {} cannot satisfy its minimum requirements!
	Minimum Wanted: {},
	Max Possible from Categories: {}""", cls, minimum_needed, max_possible_preferences)

