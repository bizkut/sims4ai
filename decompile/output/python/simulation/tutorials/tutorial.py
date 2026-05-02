# Decompiled with unpyc3
from distributor.ops import OpenTutorial
from distributor.system import Distributor
from event_testing import tests_with_data
from interactions.utils.interaction_elements import XevtTriggeredElement
from relationships.relationship_tests import TunableRelationshipTest
from sims4.localization import TunableLocalizedString
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableTuple, TunableResourceKey, TunableList, TunableReference, TunableVariant, Tunable, TunableEnumEntry, HasTunableFactory, AutoFactoryInit, OptionalTunable
from sims4.tuning.tunable_base import ExportModes
import aspirations.aspiration_tests
import enum
import event_testing
import gameplay_scenarios.scenario_tests
import objects.object_tests
import services
import sims4
import sims.sim_info_tests
import statistics.skill_tests
import world.world_tests
from tag import TunableTag, TunableTags
LESSON_TAG_FILTER_PREFIXES = ('lesson',)
LESSON_TAG_UNCATEGORIZED = 'Lesson_Uncategorized'
TELEMETRY_LESSONS_SOURCE_INTERACTION = 'interaction'

class TunableTutorialTestVariant(TunableVariant):

    def __init__(self, description='A tunable test supported for use as an objective.', **kwargs):
        super().__init__(statistic=event_testing.statistic_tests.StatThresholdTest.TunableFactory(), skill_tag=statistics.skill_tests.SkillTagThresholdTest.TunableFactory(), trait=sims.sim_info_tests.TraitTest.TunableFactory(), relationship=TunableRelationshipTest(), object_purchase_test=objects.object_tests.ObjectPurchasedTest.TunableFactory(), simoleon_value=event_testing.test_variants.TunableSimoleonsTest(), event_ran=event_testing.test_variants.EventRanSuccessfullyTest.TunableFactory(), familial_trigger_test=tests_with_data.TunableFamilyAspirationTriggerTest(), situation_running_test=event_testing.test_variants.TunableSituationRunningTest(), crafted_item=objects.object_tests.CraftedItemTest.TunableFactory(), motive=event_testing.statistic_tests.MotiveThresholdTest.TunableFactory(), collection_test=event_testing.test_variants.TunableCollectionThresholdTest(), ran_away_action_test=tests_with_data.TunableParticipantRanAwayActionTest(), ran_interaction_test=tests_with_data.TunableParticipantRanInteractionTest(), started_interaction_test=tests_with_data.TunableParticipantStartedInteractionTest(), unlock_earned=event_testing.test_variants.TunableUnlockedTest(), simoleons_earned=tests_with_data.TunableSimoleonsEarnedTest(), household_size=event_testing.test_variants.HouseholdSizeTest.TunableFactory(), has_buff=sims.sim_info_tests.BuffTest.TunableFactory(), selected_aspiration_test=aspirations.aspiration_tests.SelectedAspirationTest.TunableFactory(), selected_aspiration_track_test=aspirations.aspiration_tests.SelectedAspirationTrackTest.TunableFactory(), object_criteria=objects.object_tests.ObjectCriteriaTest.TunableFactory(), location=world.world_tests.LocationTest.TunableFactory(), buff_added=sims.sim_info_tests.BuffAddedTest.TunableFactory(), has_career=event_testing.test_variants.HasCareerTestFactory.TunableFactory(), career_promotion=event_testing.test_variants.CareerPromotedTest.TunableFactory(), lot_owner=event_testing.test_variants.LotOwnerTest.TunableFactory(), satisfaction_points=sims.sim_info_tests.SatisfactionPointTest.TunableFactory(), scenario_goal_completed=gameplay_scenarios.scenario_tests.ScenarioGoalCompletedTest.TunableFactory(), scenario_phase_triggered=gameplay_scenarios.scenario_tests.ScenarioPhaseTriggeredTest.TunableFactory(), export_modes=ExportModes.ServerXML, description=description, **kwargs)

class TutorialPlatformFilter(enum.Int):
    ALL_PLATFORMS = 0
    DESKTOP_ONLY = 1
    CONSOLE_ONLY = 2

class TunableTutorialSlideTuple(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(description='The text for this slide.', text=TunableLocalizedString(), image=TunableResourceKey(description="""
                             The image for this slide.
                             """, default=None, resource_types=sims4.resources.CompoundTypes.IMAGE), platform_filter=TunableEnumEntry(description="""
                            The platforms on which this slide is shown.
                            """, tunable_type=TutorialPlatformFilter, default=TutorialPlatformFilter.ALL_PLATFORMS, export_modes=ExportModes.ClientBinary), image_console=TunableResourceKey(description="""
                             The image for this slide on console.  If unset the Image will be used as a fallback.
                             """, default=None, allow_none=True, resource_types=sims4.resources.CompoundTypes.IMAGE, display_name='Image (Console)', export_modes=ExportModes.ClientBinary), image_console_jp=TunableResourceKey(description="""
                             The image for this slide on console for the JP SKU.  Fallback order is: Image (Console), Image.
                             """, default=None, allow_none=True, resource_types=sims4.resources.CompoundTypes.IMAGE, display_name='Image (Console; JP)', export_modes=ExportModes.ClientBinary), **kwargs)

class TutorialCategory(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL)):
    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            Name of the tutorial category.
            """, export_modes=ExportModes.All), 'tag': TunableTag(description="""
            The lesson tag associated with this category.
            """, filter_prefixes=LESSON_TAG_FILTER_PREFIXES, export_modes=ExportModes.All), 'intro': TunableReference(description="""
            Introductory lesson associated with this category.
            """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL), allow_none=True, class_restrictions=('Tutorial',), export_modes=ExportModes.ClientBinary), 'content': TunableTags(description="""
            Set of lesson tags contained within this category.
            """, filter_prefixes=LESSON_TAG_FILTER_PREFIXES, export_modes=ExportModes.All), 'ui_sort_order': Tunable(description="""
                Order in which this category is sorted against other categories.
                If two categories have the same sort order, the ordering is undefined.
                """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary)}

class TutorialSubcategory(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL)):
    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            Name of the tutorial subcategory.
            """, export_modes=ExportModes.ClientBinary), 'tag': TunableTag(description="""
            The lesson tag associated with this subcategory.
            """, filter_prefixes=LESSON_TAG_FILTER_PREFIXES, export_modes=ExportModes.ClientBinary), 'intro': TunableReference(description="""
            Introductory lesson associated with this subcategory.
            """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL), allow_none=True, class_restrictions=('Tutorial',), export_modes=ExportModes.ClientBinary), 'ui_sort_order': Tunable(description="""
                Order in which this subcategory is sorted against other subcategories within the same category.
                If two subcategories within a category have the same sort order, the ordering is undefined.
                """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary)}

class Tutorial(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL)):
    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            Name of the tutorial. i.e. if this is a tutorial about Build/Buy
            you might put \"Build Buy Mode\"
            """, export_modes=ExportModes.ClientBinary), 'category': TunableReference(description="""
            The tutorial category in which this tutorial belongs.
            This field has been deprecated in favor of tags. Only used as a fallback if the tags collection is empty.
            """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL), class_restrictions=TutorialCategory, allow_none=True, deprecated=True, export_modes=ExportModes.ClientBinary), 'slides': TunableList(description="""
            These are the slides (images with a description) that create the
            story for this tutorial. They will be shown in the order they are
            provided, so the first slide in this list will be the first slide
            of the tutorial.
            """, tunable=TunableTutorialSlideTuple(), export_modes=ExportModes.ClientBinary), 'ui_sort_order': Tunable(description="""        
            Order in which this lesson is sorted against other lessons or subcategories within the same
            category or subcategory.
            If two lessons within a sub/category have the same sort order, the ordering is undefined.
            """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary), 'tags': TunableTags(description="""
            Set of lesson tags associated with this lesson.
            """, filter_prefixes=LESSON_TAG_FILTER_PREFIXES, export_modes=ExportModes.ClientBinary)}

class TutorialOpenElement(XevtTriggeredElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'tutorial': OptionalTunable(description="""
            If enabled, we open the tutorial selected here, otherwise we open the default tutorial.
            """, tunable=TunableReference(description="""
                The tutorial that we want to open.
                """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL), class_restrictions=Tutorial))}

    def _do_behavior(self):
        op = OpenTutorial(self.tutorial.guid64 if self.tutorial is not None else None, TELEMETRY_LESSONS_SOURCE_INTERACTION)
        Distributor.instance().add_op_with_no_owner(op)
        return True

