# Decompiled with unpyc3
from cas.cas_enums import CASPaintPose, CASMode, CASMenuState, CASRandomizeFlag, SimRegion, CASEditMode, CASSkinToneType
from interactions.utils.tunable_icon import TunableIcon
from sims.occult.occult_enums import OccultType
from sims.outfits.outfit_enums import BodyType
from sims.sim_info_types import SpeciesExtended, Age, Gender
from sims4.common import Pack
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableEnumEntry, TunableTuple, TunableList, TunableMapping, Tunable, TunableVariant, TunablePackSafeReference, OptionalTunable, TunableEnumSet, TunableEnumFlags, TunableSet, TunableResourceKey, TunableReference, TunableRange
from sims4.tuning.tunable_base import ExportModes, GroupNames, EnumBinaryExportType
from tag import TunableTag, TunableTags
from tutorials.tutorial_tip import TutorialTipUiElement
import enum
import services
import sims4

class CASContextCriterion(TunableVariant):

    def __init__(self, **kwargs):
        super().__init__(species=TunableEnumSet(description="""
                Compare the current sim's species with this list.
                """, enum_type=SpeciesExtended, enum_default=SpeciesExtended.HUMAN, invalid_enums=(SpeciesExtended.INVALID,)), age=TunableEnumSet(description="""
                Compare the current sim's age with this list.
                """, enum_type=Age, enum_default=Age.YOUNGADULT), gender=TunableEnumSet(description="""
                Compare the current sim's gender with this list.
                """, enum_type=Gender, enum_default=Gender.MALE), occult_type=TunableEnumFlags(description="""
                Compare the current sim's occult type with this list.
                """, enum_type=OccultType, default=OccultType.HUMAN), active_occult_form=TunableEnumFlags(description="""
                Compare the current sim's active occult form with this list.
                (This is only if the sim has an occult form active.)
                """, enum_type=OccultType, default=OccultType.HUMAN), in_genetics_mode=Tunable(description="""
                Check if genetics mode is currently active.
                """, tunable_type=bool, default=False), is_mannequin=Tunable(description="""
                Check if the current sim is a mannequin.
                """, tunable_type=bool, default=False), is_fashion_mode=Tunable(description="""
                Check if currently in fashion mode.
                """, tunable_type=bool, default=False), is_new_sim=Tunable(description="""
                Check if this is a newly-made sim.
                """, tunable_type=bool, default=False), is_full_edit_mode=Tunable(description="""
                Check if full edit mode is enabled for the sim.
                """, tunable_type=bool, default=False), is_direct_manip_enabled=Tunable(description="""
                Check if direct manip is enabled for the sim.
                """, tunable_type=bool, default=False), has_paint_layer=Tunable(description="""
                Check if the current sim has a paint layer present.
                Note: This is currently only valid for pets.
                """, tunable_type=bool, default=False), allowed_packs=TunableEnumSet(description="""
                Will only be allowed for packs in this list.
                """, enum_type=Pack, enum_default=Pack.BASE_GAME), has_equipped_part=TunableEnumSet(description="""
                Compare the current Sim's equipped parts with this list.
                """, enum_type=BodyType, enum_default=BodyType.NONE), **kwargs)

class CASContextCriterionList(TunableList):

    def __init__(self, **kwargs):
        super().__init__(tunable=TunableTuple(criterion=CASContextCriterion(description="""
                    An element of CAS state to match against.
                    """), exclude_if_matched=Tunable(description="""
                    Whether the item this criteria applies to should be excluded
                    instead of included if this criteria is satisfied.
                    """, tunable_type=bool, default=False), export_class_name='CASContextCriterionListEntry'), **kwargs)

class CASContextCriteria(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(match_any=CASContextCriterionList(description="""
                Any criteria in this list can be matched to consider this
                collection of criteria satisfied. Any criteria in match_all
                must also be matched.
                """), match_all=CASContextCriterionList(description="""
                All criteria in this list must be matched to consider this
                collection of criteria satisfied.
                """), **kwargs)

class CASMenuItemIconSet(TunableTuple):

    def __init__(self, description='', **kwargs):
        super().__init__(default_icon=TunableIcon(description="""
                Icon to display for this menu item.
                """), selected_icon=TunableIcon(description="""
                Icon to use for the selected state of the item.
                If not specified, will fall back to the default icon.
                """, allow_none=True), new_content_icon=TunableIcon(description="""
                Icon to use when there is new content related to this item.
                If not specified, will fall back to the default icon.
                """, allow_none=True), description=description, **kwargs)

class CASMenuItem(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.CAS_MENU_ITEM)):

    class RemoveActions(enum.Int):
        DISALLOW_REMOVAL = 0
        REMOVE_PART = 1
        REMOVE_PAINT_LAYER = 2
        REMOVE_PART_AND_PAINT_LAYER = 3

    INSTANCE_TUNABLES = {'icons': CASMenuItemIconSet(description="""
            Default icons to use for the menu item.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'icon_overrides': TunableList(description="""
            List of possible overrides for the icons for this menu item.
            Each override will be evaluated in the order listed, the last
            override to satisfy its criteria will be used.
            """, tunable=TunableTuple(override_criteria=CASContextCriterionList(description="""
                    Criteria to determine when this set of icons should be used.
                    """), icons=CASMenuItemIconSet(description="""
                    Icons to use instead of the default icons.
                    Note that you must specify all the desired icons here, even
                    if they differ from the defaults.  For example, if you wish
                    to only override the selected icon, you still need to specify
                    the default icon here as well.
                    """), export_class_name='CASMenuItemIconOverride'), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'name': TunableLocalizedStringFactory(description="""
            Item name
            """, export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'actions': TunableTuple(description="""
            Actions to perform when this menu item is selected.
            """, change_menu_state=OptionalTunable(TunableTuple(description="""
                MenuState to change into. This value must be supported by the
                code, so this will most likely be provided by an engineer.
                To be deprecated.  It is part of the old system.
                """, menu_type=TunableEnumEntry(tunable_type=CASMenuState.MenuType, default=CASMenuState.MenuType.NONE), menu_mode=TunableEnumEntry(tunable_type=CASMenuState.MenuMode, default=CASMenuState.MenuMode.NONE), menu_section=TunableEnumEntry(tunable_type=CASMenuState.MenuSection, default=CASMenuState.MenuSection.NONE), menu_item=TunableEnumEntry(tunable_type=CASMenuState.MenuItem, default=CASMenuState.MenuItem.NONE), export_class_name='CASMenuState')), display_ui_widget=OptionalTunable(Tunable(description="""
                Name of a UI widget that should be shown when this item is selected.
                """, tunable_type=str, default='')), export_class_name='CASMenuItemActions', export_modes=ExportModes.ClientBinary), 'remove_action': TunableEnumEntry(description="""
            What action to perform when the remove button is clicked, if present.
            """, tunable_type=RemoveActions, default=RemoveActions.REMOVE_PART, export_modes=ExportModes.ClientBinary), 'audio_component_name': Tunable(description="""
            Optional name to associate with this item for the UI audio system.
            """, tunable_type=str, default='', allow_empty=True, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'disable_reasons': TunableList(description="""
            List of possible conditions under which this menu item should appear disabled.
            """, tunable=TunableTuple(criteria=CASContextCriterionList(description="""
                    Criteria which defines when this menu item should be disabled for
                    the given reason.
                    """), reason=TunableLocalizedStringFactory(description="""
                    The reason for disabling this menu item.
                    """), export_class_name='CASMenuItemDisableReason'), tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'sim_click_activations': TunableList(description="""
            Defines a list of areas on the sim that when clicked should cause
            this menu item to become selected.
            """, tunable=TunableTuple(criteria=CASContextCriteria(description="""
                    Criteria to determine if this click source should be enabled.
                    """), click_source=TunableVariant(description="""
                    The possible areas on which a sim might be clicked.
                    
                    Note: Clothing is only a valid option for pet sims.
                    """, locked_args={'clothing': True}, body_types=TunableEnumSet(description="""
                        Areas corresponding to sim BodyTypes.
                        """, enum_type=BodyType, enum_default=BodyType.NONE), sim_regions=TunableEnumSet(description="""
                        Areas corresponding to SimRegions.
                        """, enum_type=SimRegion, enum_default=SimRegion.INVALID)), export_class_name='CASMenuItemSimClickActivation'), export_modes=ExportModes.ClientBinary), 'part_tags': TunableSet(description="""
            Tags to use for what parts to include in the displayed catalog.
            (09/26/2017 - Currently only one tag is supported but will be expanded to multiple later.)
            """, tunable=TunableTag(), maxlength=1, export_modes=ExportModes.ClientBinary), 'part_tags_exclude': TunableSet(description="""
            Tags to use for what parts to exclude in the displayed catalog.
            (11/10/2022 - Currently only one tag is supported but will be expanded to multiple later.)
            """, tunable=TunableTag(), maxlength=1, export_modes=ExportModes.ClientBinary)}

class CASMenu(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.CAS_MENU)):
    INSTANCE_TUNABLES = {'cas_mode': TunableEnumEntry(description="""
            The CAS mode for which this menu should be used.
            """, tunable_type=CASMode, default=CASMode.BODY, export_modes=ExportModes.ClientBinary), 'criteria': CASContextCriteria(description="""
            List of criteria to determine when this menu should be used.
            If more than one menu has its criteria met, the menu with the larger
            number of criteria will be used.
            """, export_modes=ExportModes.ClientBinary), 'items': TunableList(description="""
            List of menu items.
            """, tunable=TunableTuple(description="""
                A menu item and its inclusion (and/or exclusion) criteria.
                """, criteria=CASContextCriteria(description="""
                    Include this item in the list of available menu items when all specified
                    criteria are met.  If no criteria are defined, this item is always included.
                    """), item=TunablePackSafeReference(description="""
                    Reference to a menu item for inclusion in this list.
                    """, manager=services.get_instance_manager(Types.CAS_MENU_ITEM)), sub_items=TunableList(description="""
                    Show the sub-menu, including this list of items.
                    """, tunable=TunableTuple(description="""
                        A sub-menu item and its inclusion (and/or exclusion) criteria.
                        """, criteria=CASContextCriteria(description="""
                            Include this item in the list of available menu items when all specified
                            criteria are met.  If no criteria are defined, this item is always included.
                            """), item=TunablePackSafeReference(description="""
                            Reference to a menu item for inclusion in this list.
                            """, manager=services.get_instance_manager(Types.CAS_MENU_ITEM)), export_class_name='CASSubMenuEntry')), export_class_name='CASMenuEntry'), export_modes=ExportModes.ClientBinary)}

class CASAddSimAction(enum.Int):
    ACTION_NONE = 0
    ACTION_CATEGORY = 1
    ACTION_ADD_SIM = 2
    ACTION_GENETICS = 3
    ACTION_GALLERY = 4
    ACTION_LIBRARY = 5
    ACTION_STORY = 6

class CASStoriesTuning:
    CAS_STORIES = TunableTuple(description="""
            Tuning for the CAS Stories sim-creation flow.
            """, questions_per_pack=TunableMapping(description="""
                Mapping between the number of packs available and the number of
                base game questions and questions per pack that should be asked.
                """, key_type=Tunable(description="""
                    The number of available packs.
                    """, tunable_type=int, default=0), value_type=TunableTuple(description="""
                    The number of questions that should be asked.
                    """, base_game_questions=Tunable(description="""
                        The number of base game questions to ask.
                        """, tunable_type=int, default=0), per_pack_questions=Tunable(description="""
                        The number of pack questions to ask per pack.
                        """, tunable_type=int, default=0), export_class_name='CasStoriesQuestionCountTuple'), tuple_name='CasStoriesQuestionsPerPackKeyValue'), funds_traits=TunableMapping(description="""
                Mapping between specific traits and the amount of starting
                household funds to give to a sim with that trait.
                """, key_type=TunableReference(description="""
                    Reference to the trait.
                    """, manager=services.get_instance_manager(Types.TRAIT)), value_type=Tunable(description="""
                    The household starting funds.
                    """, tunable_type=int, default=0), tuple_name='CasStoriesFundsPerTraitKeyValue'), additional_sims_funds_percentage=TunableRange(description="""
                If additional CAS Stories sims are added to a household, this is
                the percentage of their normal funding to add to the household
                funds as additonal funding. For instance, if we have 1 sim with
                a 10,000 simoleon trait and a second sim with a 5,000 simoleon
                trait and this is tuned to .5, the resulting household income
                would be 10,000 + .5 * 5,000 = 12,500.
                """, tunable_type=float, default=0.75, minimum=0, maximum=1), silouetted_sim_info=TunableResourceKey(description="""
                The SimInfo file to use for the silouetted sim in CAS Stories.
                """, default=None, resource_types=(sims4.resources.Types.SIMINFO,)), export_modes=ExportModes.ClientBinary, export_class_name='CasStoriesTuning')

class CASTuning:
    CAS_SKINTONE_TYPE_FILTERS = TunableList(description="""
        A list of skin tone type buttons data for its filtering
        """, tunable=TunableTuple(description="""
            Tuning for branded logo to use.
            """, skintone_type=TunableEnumEntry(description="""
                type to filter by
                """, tunable_type=CASSkinToneType, default=CASSkinToneType.ALL), icon=TunableIcon(description="""
                Icon to be displayed on the item
                """), icon_selected=TunableIcon(description="""
                Icon to be displayed on the item when selected
                """), tooltip=TunableLocalizedString(description="""
                Localized name of this type.
                """), export_class_name='CasSkinToneTypesEntry'), export_modes=ExportModes.ClientBinary)
    CAS_SPECIES_PAINT_POSES = TunableMapping(description="""
        A mapping of species type to data that is required for the paint pose ui
        """, key_type=TunableEnumEntry(description="""
            The species type that this entry applies to.
            """, tunable_type=SpeciesExtended, default=SpeciesExtended.HUMAN, invalid_enums=(SpeciesExtended.INVALID,)), value_type=TunableList(description="""
            A list of CasPaintPostTuples
            """, tunable=TunableTuple(description="""
                Data required for each UI Paint pose button.
                """, icon=TunableIcon(description="""
                    Icon to be displayed on the button for the pose
                    """, tuning_group=GroupNames.UI), icon_selected=TunableIcon(description="""
                    Icon to be displayed on the button when the pose button is selected
                    """, tuning_group=GroupNames.UI), pose=TunableEnumEntry(description="""
                    The pose to play when the button is pressed
                    """, tunable_type=CASPaintPose, default=CASPaintPose.NONE), occults_blacklist=TunableEnumSet(description="""
                    Pose won't be shown if current occult form is in this list
                    """, enum_type=OccultType, enum_default=OccultType.HUMAN), export_class_name='CasPaintPoseTuple')), export_modes=ExportModes.ClientBinary, tuple_name='CasPaintPoseKeyValue')
    CAS_VOICES_DATA = TunableMapping(description="""
        A mapping of species type to data required for the personality panel ui.
        """, key_type=TunableEnumEntry(description="""
            The species type that this entry applies to.
            """, tunable_type=SpeciesExtended, default=SpeciesExtended.HUMAN, invalid_enums=(SpeciesExtended.INVALID,)), value_type=TunableMapping(description="""
            A mapping of age type to data required for displaying voices in the ui.
            """, key_type=TunableEnumEntry(description="""
                The age that this entry applies to.
                """, tunable_type=Age, default=Age.ADULT), value_type=TunableList(description="""
                a list of voice data for this species at this age.
                """, tunable=TunableTuple(description="""
                    data required to display this voice in the ui.
                    """, icon=TunableIcon(description="""
                        Icon to be displayed as voice button.
                        """, tuning_group=GroupNames.UI), icon_selected=TunableIcon(description="""
                        Icon to be displayed as voice button when it is selected.
                        """, tuning_group=GroupNames.UI), tooltip=TunableLocalizedString(description="""
                        Localized name of this voice.
                        """), export_class_name='CasVoicesDataTuple')), tuple_name='CasVoicesAgeKeyValue'), export_modes=ExportModes.ClientBinary, tuple_name='CasVoicesSpeciesKeyValue')
    CAS_RANDOMIZE_FILTERS = TunableMapping(description="""
        An Ordered list of randomization menu items that will appear in the randomization panel ui in CAS. 
        The list is filtered by the criteria on each menu item.
        """, key_type=Tunable(description="""
            An integer value used to set the specific order of the menu items
            in the ui. The lower numbers are displayed first in the ui.
            """, tunable_type=int, default=0), value_type=TunableTuple(description="""
            A randomization menu item and its inclusion (and/or exclusion) criteria.
            """, criteria=CASContextCriterionList(description="""
                Use this menu item if all of the specified criteria are met.
                """), flags=TunableList(description="""
                A list of randomization flags for this item.
                """, tunable=TunableEnumEntry(description="""
                    A randomization flag.
                    """, tunable_type=CASRandomizeFlag, default=CASRandomizeFlag.RANDOMIZE_BY_MENUSTATE)), name=TunableLocalizedString(description="""
                The name of this menu item displayed in the ui.
                """), required_flags=TunableList(description="""
                A list of randomization flags that are required to be enabled 
                in order for this menu item to be enabled. 
                """, tunable=TunableEnumEntry(description="""
                    A randomization flag.
                    """, tunable_type=CASRandomizeFlag, default=CASRandomizeFlag.RANDOMIZE_BY_MENUSTATE)), export_class_name='CasRandomizeItemTuple'), tuple_name='CasRandomizeItemsKeyValue', export_modes=(ExportModes.ClientBinary,))
    CAS_COPY_FILTERS = TunableList(description="""
        An Ordered list of copy menu items that will appear in the randomization panel ui in CAS. 
        The list is filtered by the criteria on each menu item.
        """, tunable=TunableTuple(description="""
            A copy menu item and its inclusion (and/or exclusion) criteria.
            """, criteria=CASContextCriterionList(description="""
                Use this menu item if all of the specified criteria are met.
                """), flags=TunableList(description="""
                A list of copy flags for this item.
                """, tunable=TunableEnumEntry(description="""
                    A copy flag.
                    """, tunable_type=CASRandomizeFlag, default=CASRandomizeFlag.RANDOMIZE_BY_MENUSTATE)), name=TunableLocalizedString(description="""
                The name of this menu item displayed in the ui.
                """), required_flags=TunableList(description="""
                A list of copy flags that are required to be enabled 
                in order for this menu item to be enabled. 
                """, tunable=TunableEnumEntry(description="""
                    A copy flag.
                    """, tunable_type=CASRandomizeFlag, default=CASRandomizeFlag.RANDOMIZE_BY_MENUSTATE)), export_class_name='CasCopyItemEntry'), export_modes=(ExportModes.ClientBinary,))
    CAS_ADD_SIM_MENU_DATA = TunableMapping(description="""
        An ordered mapping of menu data used for the Add Sim portion of CAS.
        """, key_name='index', key_type=Tunable(description="""
            The order in which these entries should be added. 1 is first, 2 is
            second, etc.
            """, tunable_type=int, default=0), value_name='data', value_type=TunableTuple(description="""
            Data associated with an add Sim button in CAS.
            """, criteria=CASContextCriterionList(description="""
                Only add this menu item if the criteria are met.
                """), parent_index=Tunable(description="""
                The index of the parent entry if this is a child to another
                entry in the list. 0 if this entry has no parent.
                """, tunable_type=int, default=0), tooltip=TunableLocalizedString(description="""
                The tooltip when hovering over this entry.
                """, allow_none=True), icon=TunableResourceKey(description="""
                The icon for this entry.
                """, allow_none=True, pack_safe=True), icon_selected=TunableResourceKey(description="""
                The icon when this entry is selected.
                """, allow_none=True, pack_safe=True), audio_name=Tunable(description="""
                The audio to play when this entry is selected.
                """, tunable_type=str, default='', allow_empty=True), flair_name=Tunable(description="""
                Flair to apply to this entry (for instance, god rays).
                """, tunable_type=str, default='', allow_empty=True), tutorial_control_enum=TunableEnumEntry(description="""
                The enum used for tutorial controls. UI_INVALID should be
                used if this entry has no tutorial control.
                """, tunable_type=TutorialTipUiElement, default=TutorialTipUiElement.UI_INVALID), action=TunableEnumEntry(description="""
                The action to take when clicking this entry.
                """, tunable_type=CASAddSimAction, default=CASAddSimAction.ACTION_NONE), species=TunableEnumEntry(description="""
                The species for this entry. Species.INVALID indicates no
                preference or it's not relevant to this menu entry.
                """, tunable_type=SpeciesExtended, default=SpeciesExtended.INVALID), occult_type=TunableEnumFlags(description="""
                The occult type for this entry, if any.
                """, enum_type=OccultType, allow_no_flags=True), limit_genetics_species=TunableEnumSet(description="""
                Species in this list will only be allowed through if the action
                for this entry is GENETICS. This is very likely only going to be
                used for pet genetics.
                """, enum_type=SpeciesExtended, enum_default=SpeciesExtended.INVALID, allow_empty_set=True), export_class_name='CasAddSimMenuData'), tuple_name='CasAddSimMenuDataKeyValue', export_modes=(ExportModes.ClientBinary,))
    CAS_PROHIBITED_TAGS_BY_MODE = TunableMapping(description="""
        Any item with any of these tags are filtered out of CAS catalog views for the associated edit mode.
        """, key_name='edit_mode', key_type=TunableEnumEntry(description="""
            The edit mode that has a restriction.
            """, tunable_type=CASEditMode, default=CASEditMode.DEFAULT, binary_type=EnumBinaryExportType.EnumUint32), value_name='excluded_tags', value_type=TunableTags(description="""
            The tags that are not allowed for the associated edit mode,
            """, filter_prefixes=('Uniform', 'OutfitCategory', 'Style', 'Situation', 'CASCategory'), binary_type=EnumBinaryExportType.EnumUint32), tuple_name='CasProhibitedTagsByModeKeyValue', export_modes=(ExportModes.ClientBinary,))

