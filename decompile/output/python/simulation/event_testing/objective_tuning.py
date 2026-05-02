# Decompiled with unpyc3
from bucks.currency_tests import BucksTest
from business import business_tests
from clubs.club_tests import ClubTest
from crafting.photography_tests import TookPhotoTest
from drama_scheduler.drama_node_tests import FestivalRunningTest
from event_testing import TargetIdTypes
from event_testing.event_data_const import ObjectiveDataStorageType
from event_testing.objective_enums import ObjectiveCategoryType
from event_testing.resolver import SingleSimResolver
from event_testing.results import TestResultNumeric
from event_testing.test_events import TestEvent
from event_testing.tests import TunableTestSet
from interactions import ParticipantType, ParticipantTypeSingleSim, ParticipantTypeSim, ParticipantTypeActorTargetSim
from interactions.utils.tunable_icon import TunableIcon
from objects.mixins import SuperAffordanceProviderMixin, TargetSuperAffordanceProviderMixin
from relationships.relationship_tests import TunableRelationshipTest, RelationshipBitTest
from seasons.season_tests import SeasonTest
from sims import unlock_tracker_tests
from sims.sim_info_types import Age
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, OptionalTunable, TunableEnumSet, Tunable, TunableList
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import constproperty
from vfx import TunablePlayEffectVariant
import aspirations.aspiration_tests
import enum
import event_testing.results as results
import event_testing.test_variants
import event_testing.tests
import event_testing.tests_with_data as tests_with_data
import objects.object_tests
import services
import sims.sim_info_tests
import sims4.log
import sims4.tuning.tunable
import statistics.skill_tests
import tag
import world.world_tests
import zone_tests
from sims4.tuning.instances import TuningClassMixin
from sims4.utils import blueprintmethod, blueprintproperty
logger = sims4.log.Logger('ObjectiveTuning', default_owner='jjacobson')

class ParticipantTypeActorHousehold(enum.IntFlags):
    Actor = ParticipantType.Actor
    ActiveHousehold = ParticipantType.ActiveHousehold

class ParticipantTypeTargetAllRelationships(enum.IntFlags):
    TargetSim = ParticipantType.TargetSim
    AllRelationships = ParticipantType.AllRelationships

class TunableObjectiveTestVariant(TunableVariant):

    def __init__(self, description='A tunable test supported for use as an objective.', **kwargs):
        super().__init__(at_work=event_testing.test_variants.AtWorkTest.TunableFactory(locked_args={'subject': ParticipantType.Actor, 'tooltip': None}), bucks_test=BucksTest.TunableFactory(locked_args={'subject': ParticipantType.Actor, 'tooltip': None}), buff_added=sims.sim_info_tests.BuffAddedTest.TunableFactory(locked_args={'tooltip': None}), career_attendence=tests_with_data.TunableCareerAttendenceTest(locked_args={'tooltip': None}), career_promoted=event_testing.test_variants.CareerPromotedTest.TunableFactory(locked_args={'tooltip': None}), career_test=event_testing.test_variants.TunableCareerTest.TunableFactory(locked_args={'subjects': ParticipantType.Actor, 'tooltip': None}), collected_item_test=event_testing.test_variants.CollectedItemTest.TunableFactory(locked_args={'tooltip': None}), collection_test=event_testing.test_variants.TunableCollectionThresholdTest(locked_args={'who': ParticipantType.Actor, 'tooltip': None}), crafted_item=objects.object_tests.CraftedItemTest.TunableFactory(locked_args={'tooltip': None}), familial_trigger_test=tests_with_data.TunableFamilyAspirationTriggerTest(locked_args={'tooltip': None}), generation_created=tests_with_data.GenerationTest.TunableFactory(locked_args={'tooltip': None}), has_buff=sims.sim_info_tests.BuffTest.TunableFactory(locked_args={'subject': ParticipantType.Actor, 'tooltip': None}), household_size=event_testing.test_variants.HouseholdSizeTest.TunableFactory(locked_args={'participant': ParticipantType.Actor, 'tooltip': None}), in_multiple_moods=event_testing.tests_with_data.InMultipleMoodsTest.TunableFactory(locked_args={'tooltip': None}), inventory=objects.object_tests.InventoryTest.TunableFactory(locked_args={'tooltip': None}), mood_test=sims.sim_info_tests.MoodTest.TunableFactory(locked_args={'who': ParticipantTypeSim.Actor, 'tooltip': None}), object_criteria=objects.object_tests.ObjectCriteriaTest.TunableFactory(locked_args={'tooltip': None}), object_purchase_test=objects.object_tests.ObjectPurchasedTest.TunableFactory(locked_args={'tooltip': None}), object_relationship_test=objects.object_tests.ObjectRelationshipTest.TunableFactory(locked_args={'sims': ParticipantType.Actor, 'tooltip': None}), occupied_rental_unit_test=tests_with_data.OccupiedRentalUnitTest.TunableFactory(locked_args={'tooltip': None}), offspring_created_test=tests_with_data.OffspringCreatedTest.TunableFactory(locked_args={'tooltip': None}), ran_away_action_test=tests_with_data.TunableParticipantRanAwayActionTest(locked_args={'participant': ParticipantTypeActorTargetSim.Actor, 'tooltip': None}), ran_interaction_test=tests_with_data.TunableParticipantRanInteractionTest(locked_args={'participant': ParticipantType.Actor, 'tooltip': None}), relationship=TunableRelationshipTest(participant_type_override=(ParticipantTypeTargetAllRelationships, ParticipantTypeTargetAllRelationships.AllRelationships), locked_args={'tooltip': None}), relationship_bit=RelationshipBitTest.TunableFactory(locked_args={'subject': ParticipantType.Actor, 'target': ParticipantType.TargetSim, 'tooltip': None}), rental_unit_star_rating_test=business_tests.RentalUnitStarRatingTest.TunableFactory(locked_args={'tooltip': None}), season_test=SeasonTest.TunableFactory(locked_args={'tooltip': None}), selected_aspiration_test=aspirations.aspiration_tests.SelectedAspirationTest.TunableFactory(locked_args={'who': ParticipantTypeSingleSim.Actor, 'tooltip': None}), selected_aspiration_track_test=aspirations.aspiration_tests.SelectedAspirationTrackTest.TunableFactory(locked_args={'who': ParticipantTypeSingleSim.Actor, 'tooltip': None}), simoleons_earned=tests_with_data.TunableSimoleonsEarnedTest(locked_args={'tooltip': None}), simoleon_value=event_testing.test_variants.TunableSimoleonsTest(locked_args={'tooltip': None}), situation_running_test=event_testing.test_variants.TunableSituationRunningTest(locked_args={'tooltip': None}), skill_tag=statistics.skill_tests.SkillTagThresholdTest.TunableFactory(locked_args={'who': ParticipantType.Actor, 'tooltip': None}), business_lifetime_customers_served=tests_with_data.TunableBusinessLifetimeCustomersServedTest(locked_args={'tooltip': None}), statistic=event_testing.statistic_tests.StatThresholdTest.TunableFactory(locked_args={'who': ParticipantType.Actor, 'tooltip': None}), ranked_statistic=event_testing.statistic_tests.RankedStatThresholdTest.TunableFactory(locked_args={'who': ParticipantType.Actor, 'tooltip': None}), total_interacted_objects_value_test=event_testing.test_variants.TotalInteractedObjectValueTest.TunableFactory(locked_args={'tooltip': None}), total_simoleons_earned=event_testing.test_variants.TunableTotalSimoleonsEarnedTest(locked_args={'tooltip': None}), total_interaction_time_elapsed_by_tag=tests_with_data.TunableTotalTimeElapsedByTagTest(locked_args={'tooltip': None}), total_relationship_bit=tests_with_data.TunableTotalRelationshipBitTest(locked_args={'tooltip': None}), total_simoleons_earned_by_tag=tests_with_data.TunableTotalSimoleonsEarnedByTagTest(locked_args={'tooltip': None}), total_time_played=event_testing.test_variants.TunableTotalTimePlayedTest(locked_args={'tooltip': None}), total_zones_traveled=tests_with_data.TunableTotalTravelTest(locked_args={'tooltip': None}), trait=sims.sim_info_tests.TraitTest.TunableFactory(participant_type_override=(ParticipantTypeActorHousehold, ParticipantTypeActorHousehold.Actor), locked_args={'tooltip': None}), unlock_earned=event_testing.test_variants.TunableUnlockedTest(locked_args={'participant': ParticipantType.Actor, 'tooltip': None}), unlock_tracker_amount=sims.unlock_tracker_tests.UnlockTrackerAmountTest.TunableFactory(locked_args={'subject': ParticipantType.Actor, 'tooltip': None}), whim_completed_test=tests_with_data.WhimCompletedTest.TunableFactory(locked_args={'tooltip': None}), zone=zone_tests.ZoneTest.TunableFactory(locked_args={'tooltip': None}), location_test=world.world_tests.LocationTest.TunableFactory(location_tests={'is_outside': False, 'is_natural_ground': False, 'is_in_slot': False, 'is_on_level': False}), club_tests=ClubTest.TunableFactory(locked_args={'tooltip': None, 'club': ClubTest.CLUB_FROM_EVENT_DATA, 'room_for_new_members': None, 'subject_passes_membership_criteria': None, 'subject_can_join_more_clubs': None}), photo_taken=TookPhotoTest.TunableFactory(description="""
                A test for player taken photos.
                """), purchase_perk_test=event_testing.test_variants.PurchasePerkTest.TunableFactory(description="""
                A test for which kind of perk is being purchased.
                """), club_bucks_earned=event_testing.test_variants.TotalClubBucksEarnedTest.TunableFactory(description="""
                A test for how many club bucks have been earned by the Sim.
                """, locked_args={'tooltip': None}), time_in_club_gatherings=event_testing.test_variants.TimeInClubGatheringsTest.TunableFactory(description="""
                A test for how much total time a Sim has spent in club 
                gatherings.
                """, locked_args={'tooltip': None}), event_ran_successfully=event_testing.test_variants.EventRanSuccessfullyTest.TunableFactory(description="""
                This is a simple test that always returns true whenever one of
                the tuned test events is processed.
                """, locked_args={'tooltip': None}), festival_running=FestivalRunningTest.TunableFactory(description="""
                This is a test that triggers when the festival begins.
                """, locked_args={'tooltip': None}), bucks_perk_unlocked=event_testing.test_variants.BucksPerkTest.TunableFactory(description="""
                A test for which kind of bucks perk is being unlocked
                """, locked_args={'tooltip': None}), description=description, **kwargs)

class _ObjectiveCompletionType(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'increment_vfx': OptionalTunable(description="""
            If enabled, we will play an effect when this objective type
            increments its data.
            """, tunable=TunablePlayEffectVariant(description="""
                Effect to play on the Sim when they increment the data for this
                objective completion type.
                
                Note: This effect should be one shot and not expect any sort of
                lifetime.
                """))}

    def on_increment_objective_data(self, event_data_tracker):
        if self.increment_vfx and not event_data_tracker.simless:
            sim_info = event_data_tracker.owner_sim_info
            if sim_info is not None:
                sim = sim_info.get_sim_instance()
                if sim is not None:
                    vfx = self.increment_vfx(sim)
                    vfx.start_one_shot()

    def get_number_required(self, test):
        raise NotImplementedError

    def get_if_money(self, test):
        return False

    @property
    def data_type(self):
        raise NotImplementedError

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        raise NotImplementedError

    def check_objective_validity(self, objective):
        pass

    def check_if_should_test(self, resolver):
        return not resolver.on_zone_load

    @constproperty
    def should_test_on_zone_load():
        return False

class SimInfoStatisticObjectiveTrack(_ObjectiveCompletionType):

    def get_number_required(self, test):
        return sims4.math.MAX_INT32

    @property
    def data_type(self):
        return ObjectiveDataStorageType.CountData

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result and additional_result:
            data_object.add_objective_value(objective, 1)
            self.on_increment_objective_data(event_data_tracker)
        count = data_object.get_objective_count(objective)
        return results.TestResultNumeric(False, 'Objective: not possible because sim info panel member.', current_value=count, goal_value=0, is_money=False)

class _IterationsObjectiveTrack(_ObjectiveCompletionType):
    FACTORY_TUNABLES = {'iterations_required_to_pass': sims4.tuning.tunable.TunableRange(description="""
            The number of times that the objective test must pass in order
            for the objective to be considered complete.
            """, tunable_type=int, default=1, minimum=1)}

    def get_number_required(self, test):
        return self.iterations_required_to_pass

    @property
    def data_type(self):
        return ObjectiveDataStorageType.CountData

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result and additional_result:
            stack_count = resolver.event_kwargs.get('stack_count', 1) if resolver.event_kwargs is not None else 1
            data_object.add_objective_value(objective, stack_count)
            self.on_increment_objective_data(event_data_tracker)
        count = data_object.get_objective_count(objective)
        if count < self.get_number_required(objective.objective_test):
            return results.TestResultNumeric(False, 'Objective: not possible because sim info panel member.', current_value=count, goal_value=self.iterations_required_to_pass, is_money=False)
        return results.TestResult.TRUE

class _UniqueTargetsObjectiveTrack(_ObjectiveCompletionType):
    FACTORY_TUNABLES = {'unique_targets_required_to_pass': sims4.tuning.tunable.TunableRange(description="""
            The number of unique targets that need to be obtained in order for
            the Objective to complete.
            """, tunable_type=int, default=1, minimum=1), 'id_to_check': sims4.tuning.tunable.TunableEnumEntry(description="""
            Uniqueness can be by either instance id or definition id. For
            example, crafting 2 plates of mac and cheese will have the same
            definition id but different instance id's.
            """, tunable_type=TargetIdTypes, default=TargetIdTypes.DEFAULT)}

    def get_number_required(self, test):
        return self.unique_targets_required_to_pass

    @property
    def data_type(self):
        return ObjectiveDataStorageType.IdData

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result and additional_result:
            target_id = resolver.get_target_id(objective.objective_test, self.id_to_check)
            if target_id is not None:
                data_object.add_objective_value(objective, target_id)
                self.on_increment_objective_data(event_data_tracker)
        count = data_object.get_objective_count(objective)
        if count < self.unique_targets_required_to_pass:
            return results.TestResultNumeric(False, 'Objective: not enough iterations.', current_value=count, goal_value=self.unique_targets_required_to_pass, is_money=False)
        return results.TestResult.TRUE

    def check_objective_validity(self, objective):
        if not objective.objective_test.UNIQUE_TARGET_TRACKING_AVAILABLE:
            logger.error('Objective {} tuned with test {} that has no unique target tracking available.', objective, objective.objective_test)

class _TagChecklistObjectiveTrack(_ObjectiveCompletionType):
    FACTORY_TUNABLES = {'unique_tags_required_to_pass': sims4.tuning.tunable.TunableRange(description="""
            The number of unique tags that must be taken into account before
            the Objective is considered complete.
            """, tunable_type=int, default=1, minimum=1), 'tag_checklist': sims4.tuning.tunable.TunableList(description="""
            A list of tags that we care about for the purposes of completing
            this objective.
            """, tunable=sims4.tuning.tunable.TunableEnumEntry(description="""
                A tag that will be checked against for the purposes of
                completing this Objective.
                """, tunable_type=tag.Tag, default=tag.Tag.INVALID))}

    def get_number_required(self, test):
        return self.unique_tags_required_to_pass

    @property
    def data_type(self):
        return ObjectiveDataStorageType.IdData

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result and additional_result:
            tags_to_test = resolver.get_tags(objective.objective_test)
            for tag_from_test in tags_to_test:
                for tag_from_objective in self.tag_checklist:
                    if tag_from_test is tag_from_objective:
                        data_object.add_objective_value(objective, tag_from_objective)
                        self.on_increment_objective_data(event_data_tracker)
                        break
        count = data_object.get_objective_count(objective)
        if count < self.unique_tags_required_to_pass:
            return results.TestResultNumeric(False, 'Objective: not enough iterations.', current_value=count, goal_value=self.unique_tags_required_to_pass, is_money=False)
        return results.TestResult.TRUE

    def check_objective_validity(self, objective):
        if not objective.objective_test.TAG_CHECKLIST_TRACKING_AVAILABLE:
            logger.error('Objective {} tuned with test {} that has no tag checklist tracking avilable', objective, objective.objective_test)

class _UniqueLocationsObjectiveTrack(_ObjectiveCompletionType):
    FACTORY_TUNABLES = {'unique_locations_required_to_pass': sims4.tuning.tunable.TunableRange(description="""
            The number of unique locations that the tests need to complete at
            in order for the Objective to complete.
            """, tunable_type=int, default=1, minimum=1)}

    def get_number_required(self, test):
        return self.unique_locations_required_to_pass

    @property
    def data_type(self):
        return ObjectiveDataStorageType.IdData

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result and additional_result:
            data_object.add_objective_value(objective, resolver.sim_info.zone_id)
            self.on_increment_objective_data(event_data_tracker)
        count = data_object.get_objective_count(objective)
        if count < self.unique_locations_required_to_pass:
            return results.TestResultNumeric(False, 'Objective: not enough matching location iterations.', current_value=count, goal_value=self.unique_locations_required_to_pass, is_money=False)
        return results.TestResult.TRUE

class _UniqueWorldsObjectiveTrack(_ObjectiveCompletionType):
    FACTORY_TUNABLES = {'unique_worlds_required_to_pass': sims4.tuning.tunable.TunableRange(description="""
            The number of Unique Streets the Objective tests must pass on for
            this Objective to be considered complete.
            """, tunable_type=int, default=1, minimum=1)}

    def get_number_required(self, test):
        return self.unique_worlds_required_to_pass

    @property
    def data_type(self):
        return ObjectiveDataStorageType.IdData

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result and additional_result:
            zone_id = resolver.sim_info.zone_id
            world_id = services.get_persistence_service().get_world_id_from_zone(zone_id)
            world_desc_id = services.get_world_description_id(world_id)
            if world_desc_id == 0:
                return results.TestResult(False, 'Unable to determine world for Zone {}', zone_id)
            if world_desc_id is not None:
                data_object.add_objective_value(objective, world_id)
                self.on_increment_objective_data(event_data_tracker)
        count = data_object.get_objective_count(objective)
        if count < self.unique_worlds_required_to_pass:
            return results.TestResultNumeric(False, 'Objective: not enough matching world iterations.', current_value=count, goal_value=self.unique_worlds_required_to_pass, is_money=False)
        return results.TestResult.TRUE

class _IterationsSingleSituation(_ObjectiveCompletionType):
    FACTORY_TUNABLES = {'iterations_required_to_pass': sims4.tuning.tunable.TunableRange(description="""
            The number of times that the objective test must pass in a
            single situation for the objective to be considered complete.
            """, tunable_type=int, default=1)}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_situation_id = 0

    def get_number_required(self, test):
        return self.iterations_required_to_pass

    @property
    def data_type(self):
        return ObjectiveDataStorageType.CountData

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result and additional_result:
            sim = resolver.sim_info.get_sim_instance()
            if sim is None:
                return results.TestResultNumeric(False, "Objective: Couldn't find sim instance.", current_value=data_object.get_objective_count(objective), goal_value=self.iterations_required_to_pass, is_money=False)
            user_facing_situation_id = 0
            for situation in services.get_zone_situation_manager().get_situations_sim_is_in(sim):
                if situation.is_user_facing:
                    user_facing_situation_id = situation.id
                    break
            if user_facing_situation_id == 0:
                return results.TestResultNumeric(False, 'Objective: Sim is not currently in a situation.', current_value=data_object.get_objective_count(objective), goal_value=self.iterations_required_to_pass, is_money=False)
            if user_facing_situation_id != self.current_situation_id:
                self.current_situation_id = user_facing_situation_id
                data_object.reset_objective_count(objective)
            data_object.add_objective_value(objective, 1)
            self.on_increment_objective_data(event_data_tracker)
        count = data_object.get_objective_count(objective)
        if count < self.iterations_required_to_pass:
            return results.TestResultNumeric(False, 'Objective: not enough iterations.', current_value=count, goal_value=self.iterations_required_to_pass, is_money=False)
        return results.TestResult.TRUE

class _UseTestResult(_ObjectiveCompletionType):
    FACTORY_TUNABLES = {'only_use_result_on_home_zone': sims4.tuning.tunable.Tunable(description="""
            If checked then no results will be calculated or replaced if
            the test event is triggered on a lot other than the sim's home
            zone.
            
            This is useful for tests such as \"Having a lot value worth X\" where
            we would like to retain the value of the Sim's home within the UI
            no matter which lot they are traveling to.
            """, tunable_type=bool, default=False)}

    def get_number_required(self, test):
        return test.goal_value()

    @property
    def data_type(self):
        return ObjectiveDataStorageType.CountData

    def get_if_money(self, test):
        return test.is_goal_value_money

    def check_if_should_test(self, resolver):
        if not self.only_use_result_on_home_zone:
            return True
        active_household = services.active_household()
        if active_household is None:
            return False
        return active_household.home_zone_id == services.current_zone_id()

    def increment_data(self, objective, resolver, event_data_tracker, result, additional_result):
        data_object = event_data_tracker.data_object
        if result:
            data_object.set_objective_value(objective, self.get_number_required(objective.objective_test))
            self.on_increment_objective_data(event_data_tracker)
            return results.TestResult.TRUE
        if not isinstance(result, TestResultNumeric):
            return result
        else:
            data_object.set_objective_value(objective, result.current_value)
            self.on_increment_objective_data(event_data_tracker)
            return result

    def check_objective_validity(self, objective):
        if objective.additional_tests:
            logger.error('Additional tests tuned on objective {}.  These tests will not be run with the Use Test Result Completion type.', objective)

    @constproperty
    def should_test_on_zone_load():
        return True

class BaseObjective(TuningClassMixin):
    INSTANCE_TUNABLES = {'display_text': TunableLocalizedStringFactory(description="""
            The single line description of the objective as it appears in
            various panels.
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'display_age_list': OptionalTunable(description="""
            If enabled, the Sim must be one of the specified ages for the
            Objective to be displayed in the UI.  This does not create any
            Gameplay side checks to prevent this Objective from being completed
            anyways.
            """, tunable=TunableEnumSet(enum_type=Age, enum_default=Age.ADULT, default_enum_list=[Age.TODDLER, Age.CHILD, Age.TEEN, Age.YOUNGADULT, Age.ADULT, Age.ELDER]), enabled_by_default=False, export_class_name='DisplayAgeListOptionalTunable', export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'satisfaction_points': sims4.tuning.tunable.Tunable(description="""
            The number of satisfaction points received upon the completion of
            this Objective.
            """, tunable_type=int, default=0, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.REWARDS), 'resettable': sims4.tuning.tunable.Tunable(description="""
            Setting this allows for this objective to reset back to zero for
            certain uses, such as for Whim Set activation.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'tooltip': TunableLocalizedStringFactory(description="""
            The tooltip of the Objective.
            """, allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'relative_to_unlock_moment': sims4.tuning.tunable.Tunable(description="""
            If true this objective will start counting from the moment of
            assignment or reset instead of over the total lifetime of a Sim,
            most useful for Careers and Whimsets.
            
            Note: this effect is only for 'Total' data tests (tests that used
            persisted save data)
             """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'show_progress': Tunable(description="""
            If True, incremental progress is shown in UI. If False,
            progress display is disabled.
            """, tunable_type=bool, export_modes=sims4.tuning.tunable_base.ExportModes.All, default=True), 'picker_icon': OptionalTunable(description="""
            When this objective is shown in the picker, this is the icon that will be displayed beside it.
            If this objective will never appear in a picker, this can be left blank.
            """, tunable=TunableIcon(description="""
                The icon used to represent this objective in the picker.
                """), tuning_group=GroupNames.UI), 'category_type': sims4.tuning.tunable.TunableEnumEntry(description="""
            What type of objective is this. Used for tests against types.
            
            If this objective doesn't need to be tested against, leave as NO_CATEGORY_TYPE.
            """, tunable_type=ObjectiveCategoryType, default=ObjectiveCategoryType.NO_CATEGORY_TYPE), 'show_tooltip_update_in_special_cases': Tunable(description="""
            If False the tooltip objective will not be displayed when updates and if the special cases are met (if there 
            is a Small Business open) 
            This has been implemented to avoid spamming the player with the aspiration tooltip update, for example the
            Fabulously Wealthy aspiration goals when earning money. 
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SPECIAL_CASES)}

    def __init__(self, init_blueprint_func=None):
        if init_blueprint_func is not None:
            init_blueprint_func(self)

    @blueprintmethod
    def setup_objective(self, event_data_tracker, milestone):
        raise NotImplementedError

    def cleanup_objective(self, event_data_tracker, milestone):
        raise NotImplementedError

    @blueprintmethod
    def goal_value(self):
        raise NotImplementedError

    @blueprintproperty
    def is_goal_value_money(self):
        return False

    @blueprintmethod
    def run_test(self, event, resolver, event_data_tracker):
        return results.TestResult(False, "Objective doesn't complete utilizing tests.")

    @blueprintmethod
    def increment_data(self, resolver):
        return results.TestResultNumeric(False, "Objective doesn't have a tuned completion type.", current_value=0, goal_value=self.goal_value(), is_money=self.is_goal_value_money)

    @blueprintmethod
    def reset_objective(self, objective_data):
        pass

    @blueprintmethod
    def should_test_on_zone_load(self):
        return True

    @blueprintmethod
    def apply_completion_loot(self, sim_info):
        pass

    @blueprintmethod
    def apply_loot_on_completion_ui_update(self, sim_info):
        pass

class Objective(BaseObjective, SuperAffordanceProviderMixin, TargetSuperAffordanceProviderMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.OBJECTIVE)):
    INSTANCE_TUNABLES = {'objective_test': TunableObjectiveTestVariant(description="""
            The test to run in order to mark this Objective as complete.
            """, tuning_group=GroupNames.CORE), 'additional_tests': event_testing.tests.TunableTestSet(description="""
            Additional tests that must be true when the Objective Test passes
            in order for the Objective consider having passed.
            
            Note: This does not run if you are using Use Test Result as the
            Objective Completion Type.
            """, tuning_group=GroupNames.CORE), 'objective_completion_type': TunableVariant(iterations=_IterationsObjectiveTrack.TunableFactory(), sim_info_statistic=SimInfoStatisticObjectiveTrack.TunableFactory(), unique_targets=_UniqueTargetsObjectiveTrack.TunableFactory(), unique_locations=_UniqueLocationsObjectiveTrack.TunableFactory(), unique_worlds=_UniqueWorldsObjectiveTrack.TunableFactory(), tag_checklist=_TagChecklistObjectiveTrack.TunableFactory(), iterations_single_situation=_IterationsSingleSituation.TunableFactory(), use_test_result=_UseTestResult.TunableFactory(), default='iterations', description="""
           The type of check that will be used to determine the counting method
           of when this Objective will be considered complete.  See the comment
           on each choice for more information.
           -------------------------------------------------------------------
           Primary Cases
           - Iterations: Each time the tests pass we will add 1 to the
               iterations counter.  When the test passes a certain number of
               iterations.
               
           - Use Test Result: The Objective's completion and display within the
               UI is entirely dependent on the result from the test rather than
               counting the number of times that the tests passed.  Additional
               tests cannot be used in conjunction with this.
           -------------------------------------------------------------------
           Special Cases:
           - Unique Targets: Works similar to the 'Iterations' completion type
               except that instead of just doing a singular count a 'target' id
               extracted from the test will be stored off instead.  When enough
               unique ids have been stored off then the objective will
               complete.  Not all tests support this completion type.  See the
               comment on the type itself for a list.  If you would like to
               have a new test supported, talk to your GPE partner.
           
           - Unique Locations: Works similar to the 'Iterations' completion
               type except that instead of just doing a singular count the
               zone id will be store off instead.  When the tests have been
               completed in enough zones then the Objective will complete.
            
            - Unique Worlds: Works just like 'Unique Locations' except that it
                tracks Streets rather than specific zones.
           
           - Tag Checklist: Track an iteration count of one completion per tag 
               tuned on the list. Ex. Paint 4 paintings of different genres,
               in this case you would tune a count of \"4\" and add all genre
               tags to the tag list. Each painting created would only count if
               it was not from a genre tag previously entered. In order to
               support this functionality, each painting object created would
               need to be tagged with it's genre upon creation, which can be
               tuned in Recipe.
           
           - Iterations Single Situation: This tests the total number of times
               that the tests have passed during a single situation.  If the
               situation ends, the count will reset when the tests pass the
               for first time during a new situation.  The objective is
               considered complete when the the number of times it has passed
               is equal to the tuned number of times it should pass.
           
           - Sim Info Statistic: Works like the 'Iterations' completion type
               except that it never actually completes.  Primarily used for
               the Sim Info Statistics panel which uses Aspirations that don't
               actually complete.
           """, tuning_group=GroupNames.CORE), 'completion_loot': TunableList(description="""
            A list of loot operations to apply when the objective is complete,
            but before ui update of objective completion is shown.
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_completion_ui_update': TunableList(description="""
            A list of loot operations to apply when the objective is complete, 
            and after ui update for objective completion is shown.
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), tuning_group=GroupNames.UI), 'tests_for_picker_availability': TunableTestSet(description="""
            A set of tests that must be passed if this objective should be available in an objective picker.
            """, tuning_group=GroupNames.UI)}

    def __init__(self, **kwargs):
        super().__init__(self, **kwargs)

    @blueprintmethod
    def setup_objective(self, event_data_tracker, milestone):
        services.get_event_manager().register_tests(milestone, (self.objective_test,))

    @blueprintmethod
    def cleanup_objective(self, event_data_tracker, milestone):
        pass

    @blueprintmethod
    def goal_value(self):
        return self.objective_completion_type.get_number_required(self.objective_test)

    @blueprintproperty
    def is_goal_value_money(self):
        return self.objective_completion_type.get_if_money(self.objective_test)

    @blueprintproperty
    def data_type(self):
        return self.objective_completion_type.data_type

    @blueprintmethod
    def _verify_tuning_callback(self):
        self.objective_test.validate_tuning_for_objective(self)
        self.objective_completion_type.check_objective_validity(self)
        if self.objective_test.USES_DATA_OBJECT:
            pass

    @blueprintmethod
    def _get_current_iterations_test_result(self, objective_data):
        return results.TestResultNumeric(False, 'Objective: not enough iterations.', current_value=objective_data.get_objective_count(self.guid64), goal_value=self.objective_completion_type.get_number_required(), is_money=False)

    @blueprintmethod
    def increment_data(self, resolver, event_data_tracker):
        return self.objective_completion_type.increment_data(self, resolver, event_data_tracker, results.TestResult.TRUE, results.TestResult.TRUE)

    @blueprintmethod
    def run_test(self, event, resolver, event_data_tracker):
        if event not in self.objective_test.test_events and event != TestEvent.UpdateObjectiveData:
            return results.TestResult(False, 'Objective test not present in event set.')
        if not self.objective_completion_type.check_if_should_test(resolver):
            return results.TestResult(False, 'Objective completion type prevents testing this objective.')
        test_result = resolver(self.objective_test, data_object=event_data_tracker.data_object, objective_guid64=self.guid64)
        if test_result:
            additional_test_results = self.additional_tests.run_tests(resolver)
        else:
            additional_test_results = results.TestResult.NONE
        return self.objective_completion_type.increment_data(self, resolver, event_data_tracker, test_result, additional_test_results)

    @blueprintmethod
    def reset_objective(self, objective_data):
        objective_data.reset_objective_count(self)
        self.set_starting_point(objective_data)

    @blueprintmethod
    def set_starting_point(self, objective_data):
        if self.relative_to_unlock_moment:
            self.objective_test.save_relative_start_values(self.guid64, objective_data)
            return True
        return False

    @blueprintmethod
    def should_test_on_zone_load(self):
        return self.objective_completion_type.should_test_on_zone_load

    @blueprintmethod
    def apply_completion_loot(self, sim_info):
        resolver = SingleSimResolver(sim_info)
        for loot_action in self.completion_loot:
            loot_action.apply_to_resolver(resolver)

    @blueprintmethod
    def apply_loot_on_completion_ui_update(self, sim_info):
        resolver = SingleSimResolver(sim_info)
        for loot_action in self.loot_on_completion_ui_update:
            loot_action.apply_to_resolver(resolver)

