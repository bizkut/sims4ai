# Decompiled with unpyc3
import services
import sims4
from developmental_milestones.developmental_milestone_enums import MilestoneDataClass
from event_testing.tests import TunableTestSet
from interactions.utils.tunable_icon import TunableIcon
from sims.sim_info_types import Age
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory, TunableList
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableEnumSet, TunableSet, TunableReference, OptionalTunable, TunableTuple, TunableList, TunablePercent, TunableMapping, TunableEnumEntry, TunableResourceKey
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType
logger = sims4.log.Logger('DevelopmentalMilestones', default_owner='shipark')

class DevelopmentalMilestoneCategory(DynamicEnum):
    INVALID = -1

class DevelopmentalMilestone(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.DEVELOPMENTAL_MILESTONE)):
    LIFETIME_MILESTONE_PANEL_FILTERS = TunableList(description="""
        Terms used to filter milestone categories shown in the Lifetime Milestone Panel.
        """, tunable=TunableTuple(ages=TunableEnumSet(description="""
                The ages used as filter terms for the filter button.
                """, enum_type=Age, enum_default=Age.INFANT, export_modes=ExportModes.All, allow_empty_set=True), icon=TunableIcon(description="""
                The icon of the filter button.
                """, export_modes=ExportModes.All), name=TunableLocalizedString(description="""
                The name of the filter term for display in the UI. Example: \"Children and Teens\"
                """, export_modes=sims4.tuning.tunable_base.ExportModes.All), export_class_name='LifetimeMilestoneFilterTerm'), export_modes=ExportModes.All)
    VIEW_MILESTONES_LOOT = TunableList(description="""
        A list of loots to apply to the active sim when the view milestones command is run from the UI.
        """, tunable=TunableReference(description="""
            Loot applied to the active sim.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    RETROACTIVE_MILESTONES = TunableList(description="""
        A list of loots to apply to the sim. The loot list will be applied
        to the Sim when:
        1) the Sim is first initialized and the EP13 content is available.
        2) EP13 is reinstalled
        3) LOD update occurs
        """, tunable=TunableReference(description="""
            Loot applied to the sim to grant initial milestones.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    DEVELOPMENTAL_MILESTONE_UNLOCK_OVERRIDES = TunableMapping(description="""
        A mapping between milestone and its data class. Useful if any event sequencing behavior needs to be specialized. 
        Discuss with a GPE before tuning.
        """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.DEVELOPMENTAL_MILESTONE), pack_safe=True), value_type=TunableEnumEntry(tunable_type=MilestoneDataClass, default=MilestoneDataClass.DEFAULT))
    DEVELOPMENTAL_MILESTONE_CATEGORIES = TunableMapping(description="""
        A mapping of developmental milestone categories enums to corresponding display data.
        """, key_type=TunableEnumEntry(description="""
            The category type.
            """, tunable_type=DevelopmentalMilestoneCategory, default=DevelopmentalMilestoneCategory.INVALID, invalid_enums=(DevelopmentalMilestoneCategory.INVALID,), binary_type=EnumBinaryExportType.EnumUint32, export_modes=sims4.tuning.tunable_base.ExportModes.All), value_type=TunableTuple(description="""
            Category display data.
            """, export_class_name='DevelopmentalMilestoneCategoryTuple', ages=TunableSet(description="""
                Ages valid for this category.
                """, tunable=TunableEnumEntry(tunable_type=Age, default=Age.ADULT, export_modes=ExportModes.All)), name=TunableLocalizedStringFactory(description="""
                The name of this Developmental Milestone.
                """, export_modes=sims4.tuning.tunable_base.ExportModes.All), tooltip=TunableLocalizedStringFactory(description="""
                Hovertip text to show in the UI.
                """, export_modes=sims4.tuning.tunable_base.ExportModes.All), icon=TunableResourceKey(description="""
                The icon to be displayed next to this category in the UI.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, export_modes=sims4.tuning.tunable_base.ExportModes.All), sim_info_panel_default_icon=TunableResourceKey(description="""
                The icon to use on the Sim Info panel when there are new 
                Milestones displayed in this category.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, export_modes=sims4.tuning.tunable_base.ExportModes.All), sim_info_panel_over_icon=TunableResourceKey(description="""
                The icon to use on the Sim Info panel when there are new 
                Milestones displayed in this category and the mouse is
                over the button.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, export_modes=sims4.tuning.tunable_base.ExportModes.All)), tuple_name='DevelopmentalMilestoneCategoryMapping', export_modes=sims4.tuning.tunable_base.ExportModes.All)
    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            Name of this milestone.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'category': TunableEnumEntry(description="""
            Category where this milestone appears in the UI.
            """, tunable_type=DevelopmentalMilestoneCategory, default=DevelopmentalMilestoneCategory.INVALID, invalid_enums=(DevelopmentalMilestoneCategory.INVALID,), binary_type=EnumBinaryExportType.EnumUint32, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'ui_sort_order': Tunable(description="""
            A tuned value that determines the order in which milestones are listed in the UI.
            """, tunable_type=int, default=0, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'ages': TunableEnumSet(description="""
            Milestone is limited to the specified age state(s).
            """, enum_type=Age, enum_default=Age.INFANT, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'prerequisite_milestones': TunableSet(description="""
            Milestones that must be completed before this milestone becomes available.
            If none are tuned, it is available at the beginning of the age state.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.DEVELOPMENTAL_MILESTONE))), 'goal': TunableReference(description="""
            The goal that must be completed to unlock the milestone.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL)), 'commodity': OptionalTunable(description="""
            The commodity used to track progress toward unlocking this milestone.
            This commodity is added to the Sim when the milestone becomes available,
            and is removed when it is either completed or the Sim advances to the next age state.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',))), 'is_primary_milestone': OptionalTunable(description="""
            Primary milestones are visible in the UI when they are active but not yet unlocked.
            Non-primary milestones are only visible in the UI after they are unlocked.
            """, tunable=TunableTuple(export_class_name='DevelopmentalMilestoneIsPrimaryMilestone', hint_text=TunableLocalizedString(description="""
                    Displayed in UI hovertip when the milestone is not yet completed.
                    """), revealable_name=OptionalTunable(description="""
                    If tuned, use this name when the milestone is in the revealable state. Otherwise,
                    use the default name.
                    """, tunable=TunableLocalizedStringFactory(description="""
                        Revealable name of the milestone.
                        """)), tests=TunableTestSet(description="""
                    If the tuned tests pass for the Sim, then the milestone will display
                    as revealable in the UI, otherwise it will not.
                    """, export_modes=sims4.tuning.tunable_base.ExportModes.ServerXML)), enabled_name='True', disabled_name='False', export_modes=sims4.tuning.tunable_base.ExportModes.All), 'icon': TunableIcon(description="""
            Icon to show in the UI when this milestone is completed.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'unlocked_text': TunableLocalizedString(description="""
            Text to show in the UI hovertip after the milestone is completed.
            
            Supported tokens:
            {0} = Actor Sim (Sim the milestone unlocked for) - e.g. {0.SimFirstName} 
            {1} = Target Sim - e.g. {1.SimName}
            {2} = Target Object Name - e.g. {2.ObjectName}
            {3.String} = Unlocked In Lot Name
            {4.String} = Unlocked In Region Name
            {5.String} = Career Display Name (Career the milestone unlocked for)
            {6.String} = Career Level (Career Level the milestone unlocked for)
            {7.String} = Death Type (Death Type the milestone unlocked for)
            {8.String} = Trait Display Name (Trait the milestone unlocked for)
            {9.String} = Small Business name (Small Business the milestone unlocked for)
            {10.String} = Dynasty name (Dynasty the milestone unlocked for)
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'unlocked_text_no_context': TunableLocalizedString(description="""
            Text to show in the UI hovertip after the milestone is completed if contextual information is not available.
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'unlocked_text_target_sim_header': TunableLocalizedString(description="""
            Text to show above the target sim's icon in the UI hovertip after the milestone
            is completed. e.g. With, Married To
            
            Only works if the tuned unlocked_text uses the supported token {1} = Target Sim.
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'loot': TunableList(description="""
            Optional loot to apply when this milestone is awarded.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True)), 'treat_unlocked_at_age_percentage': OptionalTunable(description="""
            This milestone will be treated as unlocked for unplayed Sims and also auto-assigned to Sims if they become
            part of an active household if the Sim's percentage of current age state is at or above this tuned percent.
            """, tunable=TunablePercent(default=0), enabled_name='Percent'), 'repeatable': Tunable(description="""
            If True, the milestone will reset after it is completed.
            """, tunable_type=bool, default=False), 'retroactive_only': Tunable(description="""
            If True, the milestone is only activated once, during the tracker's
            initial startup, and will be shut down after retroactive loot is applied.
            """, tunable_type=bool, default=False)}
    developmental_milestone_tuning_cache = None

    @staticmethod
    def age_milestones_gen(age):
        milestones = DevelopmentalMilestone.developmental_milestone_tuning_cache.get(age)
        if milestones is not None:
            for milestone in milestones:
                yield milestone

    @classmethod
    def _verify_tuning_callback(cls):
        for milestone in cls.prerequisite_milestones:
            if milestone is cls:
                logger.error('Developmental Milestone {} has itself listed as a prerequisite.', cls, owner='miking')

def build_developmental_milestone_cache(manager):
    DevelopmentalMilestone.developmental_milestone_tuning_cache = {}
    for developmental_milestone in services.get_instance_manager(sims4.resources.Types.DEVELOPMENTAL_MILESTONE).types.values():
        for age_enum in developmental_milestone.ages:
            milestones = DevelopmentalMilestone.developmental_milestone_tuning_cache.get(age_enum)
            if milestones is None:
                milestones = []
                DevelopmentalMilestone.developmental_milestone_tuning_cache[age_enum] = milestones
            milestones.append(developmental_milestone)

services.get_instance_manager(sims4.resources.Types.DEVELOPMENTAL_MILESTONE).add_on_load_complete(build_developmental_milestone_cache)
