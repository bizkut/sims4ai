# Decompiled with unpyc3
from cas.cas_enums import CASEditMode
from distributor.system import Distributor
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.tuning.tunable import TunableList, TunableReference, TunableTuple, Tunable, TunableEnumEntry, OptionalTunable, TunableRange, TunableResourceKey, TunableVariant, TunablePackSafeReference, TunableMapping
from sims4.tuning.tunable_hash import TunableStringHash64
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from ui.ui_tuning import TunableUiMessage
from guidance.guidance_tip_enums import GuidanceTipPlatformFilter, GuidanceTipGameState, GuidanceTipGroupConditionType, GuidanceTipRuleBoolen, GuidanceTipMode, GuidanceTipOptionType, GuidanceTipRelaunchCategory
from tag import Tag
from tutorials.tutorial_tip_enums import TutorialTipUiElement
import distributor.ops
import enum
import services
import sims4.localization
import sims4.resources
import sims4.tuning.instances

class GuidanceTipUiMessage(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(ui_message_cmn=OptionalTunable(description="""
                Sends a message to the UI for a guidance tip.
                """, display_name='UI Message Common', tunable=TunableUiMessage(), tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), ui_message_ps4=OptionalTunable(description="""
                If set, overrides the ui_message_cmn to be specific to the PS4 platform
                """, display_name='UI Message PS4 override', tunable=TunableUiMessage(), tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), ui_message_xb1=OptionalTunable(description="""
                If set, overrides the ui_message_cmn to be specific to the XB1 platform
                """, display_name='UI Message XboxOne override', tunable=TunableUiMessage(), tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), **kwargs)

class GuidanceTipAction(TunableVariant):

    def __init__(self, **kwargs):
        super().__init__(ui_message=GuidanceTipUiMessage(description="""
                Sends a message to the UI when this action is executed.
                """, export_modes=ExportModes.ClientBinary), activate_guidance_item=TunablePackSafeReference(description="""
                Guidance Item to activate after this action is executed.
                """, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTip', export_modes=ExportModes.ClientBinary), tutorial_tip_group=TunablePackSafeReference(description="""
                Tutorial tip group to show when this this action is executed.
                """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP), class_restrictions='TutorialTipGroup', export_modes=ExportModes.ClientBinary), satisfy_item=TunablePackSafeReference(description="""
                Guidance item to satisfy when this this action is executed.
                """, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTip', export_modes=ExportModes.ClientBinary), unsatisfy_item=TunablePackSafeReference(description="""
                Guidance item to unsatisfy when this this action is executed.
                """, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTip', export_modes=ExportModes.ClientBinary), satisfy_guidance_item_group=TunablePackSafeReference(description="""
                Guidance item group to satisfy when this this action is executed.
                """, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTipGroup', export_modes=ExportModes.ClientBinary), unsatisfy_guidance_item_group=TunablePackSafeReference(description="""
                Guidance item group to unsatisfy when this this action is executed.
                """, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTipGroup', export_modes=ExportModes.ClientBinary), **kwargs)

class GuidanceTipActionGroup(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(actions_on_activate=TunableList(description="""
                The Actions which will be performed when this option is activated.
                """, tunable=GuidanceTipAction(), export_modes=ExportModes.ClientBinary), actions_on_success=TunableList(description="""
                The Actions which will be performed when a success is received by the running activate actions.
                """, tunable=GuidanceTipAction(), export_modes=ExportModes.ClientBinary), actions_on_cancel=TunableList(description="""
                The Actions which will be performed when a cancel is received by the running activate actions.
                """, tunable=GuidanceTipAction(), export_modes=ExportModes.ClientBinary), satisfy_on_activate=Tunable(description="""
                If enabled, the guidance item is satisfied when the actions are run.
                """, tunable_type=bool, default=False, export_modes=ExportModes.ClientBinary), satisfy_on_action_success=Tunable(description="""
                If enabled, the guidance item is satisfied when a success is received by the actions.
                """, tunable_type=bool, default=True, export_modes=ExportModes.ClientBinary), satisfy_on_action_cancel=Tunable(description="""
                If enabled, the guidance item is satisfied when a cancel is received by the actions.
                """, tunable_type=bool, default=False, export_modes=ExportModes.ClientBinary), **kwargs)

class GuidanceTipCriterion(TunableVariant):

    def __init__(self, **kwargs):
        super().__init__(boolean=TunableEnumEntry(description="""
                Always or never
                """, tunable_type=GuidanceTipRuleBoolen, default=GuidanceTipRuleBoolen.ALWAYS), platform_filter=TunableEnumEntry(description="""
                The platforms on which this criterion is valid
                """, tunable_type=GuidanceTipPlatformFilter, default=GuidanceTipPlatformFilter.ALL_PLATFORMS), guidance_mode=TunableEnumEntry(description="""
                The guidance mode on which this criterion is valid
                STANDARD allows this tip to be in the original / standard guidance mode.
                DISABLED means this criterion is valid in any mode.
                """, tunable_type=GuidanceTipMode, default=GuidanceTipMode.STANDARD), game_state=TunableEnumEntry(description="""
                The game state the client must be in for this criterion to be valid.
                """, tunable_type=GuidanceTipGameState, default=GuidanceTipGameState.GAMESTATE_NONE), guidance_tip_group_satisfied=TunableList(description="""
                The Tip Groups that must be complete for this criterion to be valid.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTipGroup')), guidance_tips_satisfied=TunableList(description="""
                A list of guidance tips that must be satisfied in order for this
                criteron to activate. If any tip in this list is not satisfied, this criterion will
                not activate.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTip')), ui_element_visible=TunableList(description="""
                The UI elements that are required to be visible in order for this criterion to be valid.
                """, tunable=TunableEnumEntry(tunable_type=TutorialTipUiElement, default=TutorialTipUiElement.UI_INVALID)), first_time_player=Tunable(description="""
                The player must be a first time player for this criterion to be valid.
                """, tunable_type=bool, default=True), feature_parameter=TunableStringHash64(description="""
                Checks the feature parameter value is present for this criterion to be valid.
                """, default='', export_to_binary=True), build_buy_object_tag=TunableEnumEntry(description="""
                An object tag. If one or more objects are placed on the zone lot during 
                the last build/buy session, this criterion will be satisfied.
                """, tunable_type=Tag, default=Tag.INVALID), game_option_setting=TunableTuple(description="""
                Checks named game option to see if the named setting's current
                value is the given number.
                """, setting_name=Tunable(description="""
                    The name of the game option setting to test.
                    """, tunable_type=str, default='', export_modes=ExportModes.ClientBinary), setting_value=Tunable(description="""
                    The expected value the game option should be for the
                    test to succeed.
                    """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary), export_class_name='GuidanceTipOptionSettingCriterion', export_modes=ExportModes.ClientBinary), cas_edit_mode=TunableEnumEntry(description="""
                The cas edit mode the client must be in for this criterion to be valid.
                """, tunable_type=CASEditMode, default=CASEditMode.DEFAULT), **kwargs)

class GuidanceTipRuleCriterionList(TunableList):

    def __init__(self, **kwargs):
        super().__init__(tunable=TunableTuple(criterion=GuidanceTipCriterion(description="""
                    A rule which can be tested against.
                    """, export_modes=ExportModes.ClientBinary), exclude_if_matched=Tunable(description="""
                    When set will NOT the result of the criterion.
                    """, tunable_type=bool, default=False, export_modes=ExportModes.ClientBinary), export_class_name='GuidanceTipRuleCriterionListEntry'), **kwargs)

class GuidanceTipRuleCriteriaGroupList(TunableList):

    def __init__(self, **kwargs):
        super().__init__(tunable=TunableTuple(description="""
                Defines groups of rules which are tested against to see if this 
                rule set should be considered activated.
                """, children_condition=TunableEnumEntry(description="""
                    The conditional logic applied to the criteria in this rule group.
                    AND means all of the rules in this group need to return \"true\" 
                    for the group to be considered complete.
                    OR means any of the rules in this group can return \"true\" 
                    for the group value to be considered true.
                    """, tunable_type=GuidanceTipGroupConditionType, default=GuidanceTipGroupConditionType.AND), parent_condition=TunableEnumEntry(description="""
                    The conditional logic applied to the group when comparing against 
                    other rule groups in this set.
                    """, tunable_type=GuidanceTipGroupConditionType, default=GuidanceTipGroupConditionType.AND), criteria=GuidanceTipRuleCriterionList(description="""
                    The criterion items to be matched.
                    """), export_class_name='GuidanceTipRuleCriteriaGroupListEntry'), **kwargs)

class GuidanceTipOption(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(display_rules=GuidanceTipRuleCriteriaGroupList(description="""
            The rules which must be satisfied for this option to be shown or disabled, or empty for always show.
            """, export_modes=ExportModes.ClientBinary), display_rules_disable_option=Tunable(description="""
            When enabled, if the display rules fail the option will be shown in the UI but will be disabled with a tooltip.
            """, tunable_type=bool, default=False, export_modes=ExportModes.ClientBinary), display_type=TunableEnumEntry(description="""
            The option layout display type.
            """, tunable_type=GuidanceTipOptionType, default=GuidanceTipOptionType.STANDARD, export_modes=ExportModes.ClientBinary), text=TunableLocalizedStringFactory(description="""
            The text to display for this option.
            """, allow_none=True, export_modes=ExportModes.ClientBinary), icon=TunableResourceKey(description="""
            The icon to be displayed for this option if the display type allows icons.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, export_modes=ExportModes.ClientBinary), tooltip=TunableLocalizedStringFactory(description="""
            The tooltip to display for this option button.
            """, allow_none=True, export_modes=ExportModes.ClientBinary), suppress_hide_on_activate=Tunable(description="""
            If enabled, the ui will not be hidden when the action is activated.
            """, tunable_type=bool, default=False, export_modes=ExportModes.ClientBinary), actions=GuidanceTipActionGroup(description="""
            The actions and satisfaction rules for when this option is selected.
            """, export_modes=ExportModes.ClientBinary))

class GuidanceTipGroup(metaclass=sims4.tuning.instances.HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP)):
    INSTANCE_TUNABLES = {'items': TunableList(description="""
            The items that are associated with this group.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTip', export_modes=ExportModes.ClientBinary)), 'group_condition': TunableEnumEntry(description="""
            The condition for completing this tip group. OR means any of the
            items in this group need to be completed for the group to be
            considered complete. AND means all of the items in this group need
            to be completed for the group to be considered complete.
            """, tunable_type=GuidanceTipGroupConditionType, default=GuidanceTipGroupConditionType.AND, export_modes=ExportModes.ClientBinary)}

    def __init__(self):
        raise NotImplementedError

GROUP_NAME_REQUIREMENTS = 'Activation Requirements'
GROUP_NAME_DISPLAY = 'Display'
GROUP_NAME_ACTIONS = 'Tip Actions'
GROUP_NAME_TIMEOUT = 'Timeout'

class GuidanceTip(metaclass=sims4.tuning.instances.HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP)):
    INSTANCE_TUNABLES = {'activation_rules': GuidanceTipRuleCriteriaGroupList(description="""
            The rules which must be satisfied for this tip to be considered as active.
            """, tuning_group=GROUP_NAME_REQUIREMENTS, export_modes=ExportModes.ClientBinary), 'auto_select_on_activate': Tunable(description="""
            If enabled, the guidance item will not display any UI and will automatically
            select and run the actions on the first option as soon as it activates.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_DISPLAY, export_modes=ExportModes.ClientBinary), 'relaunch_rules': GuidanceTipRuleCriteriaGroupList(description="""
            The rules which must be satisfied for this tip to be allowed to be relaunched.
            """, tuning_group=GROUP_NAME_REQUIREMENTS, export_modes=ExportModes.ClientBinary), 'title': TunableLocalizedStringFactory(description="""
            The title to be displayed in the guidance item UI.
            """, allow_none=True, tuning_group=GROUP_NAME_DISPLAY, export_modes=ExportModes.ClientBinary), 'text': TunableLocalizedStringFactory(description="""
            The text to be displayed in the guidance item UI.
            """, allow_none=True, tuning_group=GROUP_NAME_DISPLAY, export_modes=ExportModes.ClientBinary), 'icon': TunableResourceKey(description="""
            The icon to be displayed on the guidance item UI.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, tuning_group=GROUP_NAME_DISPLAY, export_modes=ExportModes.ClientBinary), 'options': TunableList(description="""
            The question options displayed in the UI for this tip
            """, tunable=GuidanceTipOption(), tuning_group=GROUP_NAME_DISPLAY, export_modes=ExportModes.ClientBinary), 'timeout': TunableRange(description="""
            How long, in seconds, until this tip times out, or 0 for no timeout.
            """, tunable_type=int, default=0, minimum=0, tuning_group=GROUP_NAME_TIMEOUT, export_modes=ExportModes.ClientBinary), 'satisfy_on_timeout': Tunable(description="""
            If enabled, the guidance item is satisfied when the timeout occurs.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_TIMEOUT, export_modes=ExportModes.ClientBinary), 'relaunch_text': TunableLocalizedStringFactory(description="""
            The text to display for this item in the relaunch menu
            """, allow_none=True, export_modes=ExportModes.ClientBinary), 'guidance_group_to_unsatisfy_on_relaunch': TunableReference(description="""
            The guidance item group which will ne unsatisfied when this item is relaunched
            """, manager=services.get_instance_manager(sims4.resources.Types.GUIDANCE_TIP), class_restrictions='GuidanceTipGroup', allow_none=True, export_modes=ExportModes.ClientBinary), 'priority': Tunable(description="""
            The order the items are shown when multiple items could activate at the same time.
            Higher values will be selected first. Items with equal values will be selected in an undefined order.
            """, tunable_type=int, default=0, tuning_group=GROUP_NAME_TIMEOUT, export_modes=ExportModes.ClientBinary), 'relaunch_item_sort_order': Tunable(description="""
            The order the items are shown in the relaunch menu.
            Higher values will be first. Items with equal values will be displayed in an undefined order.
            """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary), 'relaunch_item_category': TunableEnumEntry(description="""
            This allows the UI to group items in the relaunch menu into a submenu using this
            label as the button name. Categories are displayed at the end of the normal list,
            and the order of the categories is based on the item with the highest sort order
            in the category.
            """, tunable_type=GuidanceTipRelaunchCategory, default=GuidanceTipRelaunchCategory.UNCATEGORIZED, export_modes=ExportModes.ClientBinary, binary_type=EnumBinaryExportType.EnumUint32)}

    def __init__(self):
        raise NotImplementedError

    @classmethod
    def activate(cls):
        pass

    @classmethod
    def satisfy(cls):
        pass

    @classmethod
    def deactivate(cls):
        pass

class GuidanceTipTuning:
    RELAUNCH_CATEGORY_DATA = TunableMapping(description="""
        A mapping of guidance tip relaunch category to the localized
        string key to display for the category.
        """, key_name='category_enum_key', key_type=TunableEnumEntry(tunable_type=GuidanceTipRelaunchCategory, default=GuidanceTipRelaunchCategory.UNCATEGORIZED, export_modes=ExportModes.ClientBinary, binary_type=EnumBinaryExportType.EnumUint32), value_name='category_title', value_type=TunableLocalizedStringFactory(description="""
            The title string to use for the relaunch category.
            """, allow_none=True, export_modes=ExportModes.ClientBinary), tuple_name='GuidanceTipsRelaunchCategoryEntry', export_modes=ExportModes.ClientBinary)

