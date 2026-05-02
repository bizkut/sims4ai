# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
from world import get_lot_id_from_instance_id
if TYPE_CHECKING:
    from situations.situation_goal_set import SituationGoalSet
    from sims.sim_info import SimInfo
    from situations.situation_job import SituationJob
    from typing import List, Optional
import alarms
import build_buy
import carry
import distributor
import event_testing.resolver
import event_testing.test_variants
import random
import services
import sims.sim_info_tests
import sims4.log
import sims4.resources
import situations.bouncer.bouncer_types
import statistics.skill_tests
import travel_group.travel_group_tests
import ui.screen_slam
from buffs.tunable import TunableBuffReference
from clock import ClockSpeedMode
from collections import namedtuple
from date_and_time import create_time_span, TimeSpan
from distributor.ops import BuildBuyLockUnlock
from event_testing.results import TestResult
from event_testing.tests import TunableTestSetWithTooltip
from interactions import ParticipantTypeActorTargetSim
from interactions.utils.tunable_icon import TunableIconAllPacks, TunableIcon
from relationships.relationship_tests import TunableRelationshipTest
from sims.sim_info_types import Age, SpeciesExtended
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableList, TunableReference, TunableTuple, Tunable, TunableResourceKey, TunableSimMinute, TunableEnumEntry, OptionalTunable, TunableVariant, TunableEntitlement, HasTunableSingletonFactory, AutoFactoryInit, TunableSet, TunableEnumWithFilter, TunableRange, TunableMapping, TunablePackSafeReference, TunableEnumSet, TunableLotDescription
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import classproperty
from situations.situation_goal_tracker_tuning import TunableSituationGoalTrackerVariant, FORCE_USER_FACING_GOAL_TRACKERS
from situations.base_situation import BaseSituation, EnsembleOption
from situations.situation_goal_tuning_mixin import SituationGoalTuningMixin
from situations.situation_guest_list import SituationGuestInfo, SituationInvitationPurpose
from situations.situation_level_data_tuning_mixin import SituationLevelDataTuningMixin
from situations.situation_serialization import GoalTrackerType
from situations.situation_time_jump import TunableSituationTimeJumpVariant
from situations.situation_travel_behavior import TunableSituationTravelRequestBehaviorVariant
from situations.situation_tuning import SituationStyleData
from situations.situation_types import SituationCategoryUid, SituationCreationUIOption, SituationDisplayStyle, SituationDisplayType
from tag import Tag
from tunable_multiplier import TunableMultiplier
from ui.ui_dialog import UiDialogOkCancel, UiEndSituationDialogOkCancel
from ui.ui_dialog_notification import UiDialogNotification
logger = sims4.log.Logger('Situations')

class TunableSituationInitiationTestVariant(TunableVariant):

    def __init__(self, description='A single tunable test.', **kwargs):
        super().__init__(test_initiating_sim_against_filter=sims.sim_info_tests.FilterTest.TunableFactory(description="""
            Test the sim attempting to initiate a situation against a specific
            filter.  Passes as long as that sim matches the filter.
            """, locked_args={'filter_target': None, 'relative_sim': ParticipantTypeActorTargetSim.Actor}), test_all_sims_against_filter=sims.sim_info_tests.FilterTest.TunableFactory(description="""
            Test all sims to see if there are any sims that match the filter.
            Passes if any sims match the filter.
            """, locked_args={'filter_target': None, 'relative_sim': ParticipantTypeActorTargetSim.Actor}), statistic=event_testing.statistic_tests.StatThresholdTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor)), skill_tag=statistics.skill_tests.SkillTagThresholdTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor)), sim_info=sims.sim_info_tests.SimInfoTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor), locked_args={'can_age_up': None}), trait=sims.sim_info_tests.TraitTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor)), unlock=event_testing.test_variants.TunableUnlockedTest(unlock_type_override={'allow_achievment': False}), travel_group=travel_group.travel_group_tests.TravelGroupTest.TunableFactory(locked_args={'participant': ParticipantTypeActorTargetSim.Actor}), region=event_testing.test_variants.RegionTest.TunableFactory(), relationship=TunableRelationshipTest(description="""
            Relationship test where the Actor will be the initiating Sim and when targeted, the TargetSim
            will be the target. If the test is tuned when not targeted, TargetSim should not be tuned here.
            """), description=description, **kwargs)

class TunableSituationInitiationSet(event_testing.tests.TestListLoadingMixin):
    DEFAULT_LIST = event_testing.tests.TestList()

    def __init__(self, description=None):
        if description is None:
            description = 'A list of tests.  All tests must succeed to pass the TestSet.'
        super().__init__(description=description, tunable=TunableSituationInitiationTestVariant())

class TunableNPCHostedPlayerTestVariant(TunableVariant):

    def __init__(self, description='A single tunable test.', **kwargs):
        super().__init__(statistic=event_testing.statistic_tests.StatThresholdTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor), locked_args={'tooltip': None}), skill_tag=statistics.skill_tests.SkillTagThresholdTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor), locked_args={'tooltip': None}), sim_info=sims.sim_info_tests.SimInfoTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor), locked_args={'tooltip': None, 'can_age_up': None}), trait=sims.sim_info_tests.TraitTest.TunableFactory(participant_type_override=(ParticipantTypeActorTargetSim, ParticipantTypeActorTargetSim.Actor), locked_args={'tooltip': None}), unlock=event_testing.test_variants.TunableUnlockedTest(unlock_type_override={'allow_achievment': False}, locked_args={'tooltip': None}), user_facing_situation_running_test=event_testing.test_variants.TunableUserFacingSituationRunningTest(), region_test=event_testing.test_variants.RegionTest.TunableFactory(), description=description, **kwargs)

class TunableNPCHostedPlayerTestSet(event_testing.tests.TestListLoadingMixin):
    DEFAULT_LIST = event_testing.tests.TestList()

    def __init__(self, description=None, **kwargs):
        if description is None:
            description = 'A list of tests.  All tests must succeed to pass the TestSet.'
        super().__init__(description=description, tunable=TunableNPCHostedPlayerTestVariant(), **kwargs)

class TunableMainGoalVisibilityTestVariant(TunableVariant):

    def __init__(self, description='A single tunable test.', **kwargs):
        super().__init__(situation_running_test=event_testing.test_variants.TunableSituationRunningTest(locked_args={'participant': None, 'check_for_initiating_sim': False}), description=description, default='situation_running_test', **kwargs)

class TargetedSituationSpecific(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'target_job': TunableReference(description="""
            This is the job for the target sim, usually the one being asked.
            After a player selects a target sim they will
            be given a list of situations to choose from. Only situations
            in which their selected sim matches the filter on this job will
            be included.
    
            This field is required for targeted situations.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), 'actor_job': TunableReference(description="""
            This is the job for the actor sim, usually the one doing the asking.
            A sim will only be able to initiate this situation
            if they match the filter in this job and pass the 
            initiating_sim_tests (another tuning field on situations).
            It will be common for the filter in this job to be None.
            
            This field is required for targeted situations.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), 'override_targeted_situation': Tunable(description="""
            If checked, a situation with Targeted Situation tuning enabled will be 
            considered not targeted when checking availability and no target Sim is
            found. This is useful in cases where we want this situation in Situation
            Creation UI from both an interaction on a Sim where we want it targeted
            and also from the phone/calendar where we do not want it targeted
            (no pre-selected Sims and no locking in roles).
            """, tunable_type=bool, default=False), 'tests': TunableTestSetWithTooltip(description="""
            Tests that will only run when the situation is targeted. If these tests do not pass
            then this situation will not be able to be chosen from the UI. If the tooltip is enabled,
            the next button will be greyed out with it in the Situation Creation UI along with the situation
            cell and checkbox in the list, otherwise it will not show on failure. Actor will be the initiating
            Sim and the TargetSim will be the target. Initiating Sim Tests will be run first.
            """)}

NPCHostedSituationResult = namedtuple('NPCHostedSituationResult', ('player_sim_info', 'host_sim_info', 'failure_reason'))

class Situation(SituationGoalTuningMixin, SituationLevelDataTuningMixin, BaseSituation, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SITUATION)):
    SITUATION_CREATION_ROLE_PANEL_WIDTH = 809
    SITUATION_CREATION_ROLESLOTCELLVIEW_WIDTH = 146
    INSTANCE_SUBCLASSES_ONLY = True
    NPC_HOSTED_SITUATION_AGE_WEIGHTING = TunableMapping(description="""
        A map of ages to weights when determining which sim in the household
        will be selected to receive an invitation.
        """, key_name='age', key_type=TunableEnumEntry(description="""
            The age of a possible invitee that will be mapped to a weight.
            """, tunable_type=Age, default=Age.ADULT), value_name='weight', value_type=TunableRange(description="""
            The weight a sim of this age will be chosen to have an event run
            on them.
            """, tunable_type=int, default=1, minimum=1))
    INSTANCE_TUNABLES = {'category': TunableEnumEntry(description="""
            The Category that the Situation belongs to.
            """, tunable_type=SituationCategoryUid, default=SituationCategoryUid.DEFAULT, tuning_group=GroupNames.UI), 'load_open_street_situation_with_selectable_sim': Tunable(description="""
            If the situation has selectable sims, set to True to ensure the
            situation can load from the open street, False otherwise.
            
            Note: The Serialization Option also determines save/load strategy.
            Check with GPE to verify the situation save/load behavior.
            """, tunable_type=bool, default=False), '_display_name': TunableLocalizedString(description="""
            Display name for situation
            """, allow_none=True, tuning_group=GroupNames.UI), 'situation_description': TunableLocalizedString(description="""
            Situation Description
            """, allow_none=True, tuning_group=GroupNames.UI), 'situation_display_description': OptionalTunable(description="""
            Description displayed on the situation display component in the top left of screen.
            """, tunable=TunableLocalizedString(), tuning_group=GroupNames.UI), 'tutorial': OptionalTunable(description="""
            The reference to the tutorial used to open the lessons tab with a tutorial for this situation.
            """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL)), tuning_group=GroupNames.UI), 'situation_location_description': TunableLocalizedString(description="""
            A description of the venue locations the situation is allowed to be held on.
            """, allow_none=True, tuning_group=GroupNames.UI), 'situation_main_objective': TunableLocalizedString(description="""
            A description of the situation's main objective to show when the situation's scoring checkbox ('Goaled/
            Activity Event') is checked in the Situation Creation UI.
            """, allow_none=True, tuning_group=GroupNames.UI), 'entitlement': OptionalTunable(description="""
            If enabled, this situation is locked by an entitlement. Otherwise,
            this situation is available to all players.
            """, tunable=TunableEntitlement(description="""
                Entitlement required to plan this event.
                """, tuning_group=GroupNames.UI)), '_default_job': TunableReference(description="""
            The default job for Sims in this situation
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), allow_none=True), '_resident_job': TunableReference(description="""
            The job to assign to members of the host sims household.
            Make sure to use the in_family filter term in the filter
            of the job you reference here.
            It is okay if this tunable is None.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',), allow_none=True), '_jobs_with_additional_pets': TunableMapping(description="""
            A mapping from situation jobs to pet info, you can 
            specify what situation jobs can bring additional pets
            and what pets they can bring.
            """, key_type=TunableReference(description="""
                Situation jobs.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), value_type=TunableTuple(description="""
                Pet information.
                """, species=TunableEnumSet(description="""
                    Only species specified in this list will be considered.
                    """, enum_type=SpeciesExtended, enum_default=SpeciesExtended.DOG, invalid_enums=(SpeciesExtended.INVALID, SpeciesExtended.HUMAN), allow_empty_set=False), pet_job_and_role=TunableTuple(description="""
                    The Situation Job and Role State for the pets.
                    """, situtation_job=TunableReference(description="""
                        Pets' situation jobs.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB)), role_state=TunableReference(description="""
                        Pets' role states.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE))))), '_icon': TunableResourceKey(description="""
            Icon to be displayed in the situation UI.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, tuning_group=GroupNames.UI), 'calendar_icon': TunableIconAllPacks(description="""
            Icon to be displayed in the calendar UI.
            """, allow_none=True, tuning_group=GroupNames.UI), 'calendar_alert_description': OptionalTunable(description="""
            If tuned, there will be a calendar alert description.
            """, tunable=TunableLocalizedString(description="""
                Description that shows up in the calendar alert.
                """)), 'job_display_ordering': OptionalTunable(description="""
            An optional list of the jobs in the order you want them displayed
            in the Plan an Event UI.
            """, tunable=TunableList(tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB))), tuning_group=GroupNames.UI), 'end_situation_dialog': OptionalTunable(description="""
            An optional UI Dialog to use when ending a user facing situation
            """, tunable=UiEndSituationDialogOkCancel.TunableFactory(description="""
                The message that will be displayed when this situation is
                requested to end by the player

                Title and Text for end situation dialog can be set
                as well as Text Cancel and Text Ok for tooltips of
                OK/Cancel buttons or as the button text when not set
                as Special Dialog
                
                Special Situations such as Career events also require 
                tokens for displaying the time for the situation job.
                Additionally an alternate option is available to 
                \"Stay late\" which extends the job sim hours duration tuned
                in text_alt_action of UiEndSituationDialogOkCancel
                """), tuning_group=GroupNames.UI), 'medal_icon_override': OptionalTunable(description="""
            If enabled, when the situation is shown in social event UI, the icon 
            will be the tuned icon instead of showing the highest medal icon for 
            the situation.
            """, tunable=TunableIcon(), tuning_group=GroupNames.UI), 'scoring_lock_reason': OptionalTunable(description="""
            If enabled, when the situation is shown in social event UI, the 
            'Goaled Event' checkbox will be greyed out and can't be changed.
            This reason text will be shown as a tooltip.
            """, tunable=TunableLocalizedString(), tuning_group=GroupNames.UI), 'recommended_job_object_notification': UiDialogNotification.TunableFactory(description="""
            The notification that is displayed when one or more recommended objects
            for a job are missing.
            """, locked_args={'text': None}), 'recommended_job_object_text': TunableLocalizedStringFactory(description="""
            The text of the notification that is displayed when one or more recommended
            objects for a job are missing.
            
            The localization tokens for the Text field are:
            {0.String} = bulleted list of strings for the missing objects
            """, allow_none=True), '_buff': TunableBuffReference(description="""
            Buff that will get added to sim when commodity is at this
            current state.
            """, allow_none=True), '_cost': Tunable(description="""
            The cost of this situation
            """, tunable_type=int, default=0), 'exclusivity': TunableEnumEntry(description="""
            Defines the exclusivity category for the situation which is used to prevent sims assigned
            to this situation from being assigned to situations from categories excluded by this
            category and vice versa.
            """, tunable_type=situations.bouncer.bouncer_types.BouncerExclusivityCategory, default=situations.bouncer.bouncer_types.BouncerExclusivityCategory.NORMAL), '_main_goal_visibility_test': OptionalTunable(description="""
            If enabled then the main goal of the situation will not be
            visible until this test passes.  If the state of this test no
            longer becomes true then the main gaol will not become
            invisible again.
            
            Ex. A hospital emergency starting triggers the visiblity of the
            main goal within the active career event situation.
            
            IMPORTANT: The nature of this test can cause performance
            problems.
            """, tunable=TunableMainGoalVisibilityTestVariant(), tuning_group=GroupNames.GOALS), 'force_invite_only': Tunable(description="""
            If True, the situation is invite only. Otherwise, it is not.
            For a date situation, this would be set to True.
            """, tunable_type=bool, default=False), 'creation_ui_option': TunableEnumEntry(description="""
            Determines if the situation can be created from the Plan Event
            UI triggered from the phone.
            
            NOT_AVAILABLE - situation is not available in the creation UI.
            
            AVAILABLE - situation is available in the creation UI.
            
            DEBUG_AVAILABLE - situation is only available in the UI if
            you have used the |situations.allow_debug_situations command
            
            SPECIFIED_ONLY - situation is available in the creation UI if
            that UI is tuned to only look at a subset of situations.
            """, tunable_type=SituationCreationUIOption, default=SituationCreationUIOption.AVAILABLE, tuning_group=GroupNames.UI), 'activity_selection': OptionalTunable(description="""
            If enabled, allows tuning activities that can be selected in the Situation Creation UI. Those activities
            will be displayed during the Situation Creation.
            """, tunable=TunableTuple(description="""
                Activities that can be chosen for this Situation.
                """, available_activities=TunableList(description="""
                    A set of available activities from which the player can choose.
                    """, tunable=TunableReference(description="""
                        An available activity for this Situation.
                        """, manager=services.get_instance_manager(sims4.resources.Types.HOLIDAY_TRADITION), class_restrictions=('SituationActivity',), pack_safe=True)), required_activities=OptionalTunable(description="""
                    If enabled, allows tuning a set of Situation Activities that are required for this Situation.
                    """, tunable=TunableSet(description="""
                        A set of activities that will be required for this Situation.
                        """, tunable=TunableReference(description="""
                            An activity required for this Situation.
                            """, manager=services.get_instance_manager(sims4.resources.Types.HOLIDAY_TRADITION), class_restrictions=('SituationActivity',), pack_safe=True))), randomize_activities=OptionalTunable(description="""
                    If enabled, allows tuning a set of Situation Activities that can be randomized from selecting the
                    dice button in Situation Creation UI for this Situation. Randomization clears player activity 
                    selections but not Required Activities.
                    """, tunable=TunableTuple(num_randomized=TunableRange(description="""
                            The number of activities to be randomized out of the randomizable activities when the dice
                            button is selected. This number must not be greater than the number of randomizable
                            activities.
                            """, tunable_type=int, minimum=1, default=5), randomizable_activities=TunableSet(description="""
                            A set of activities that can be randomized for this Situation. An activity tuned here must
                            also be tuned in Available Activities.
                            """, tunable=TunableReference(description="""
                                An activity that can be randomized for this Situation.
                                """, manager=services.get_instance_manager(sims4.resources.Types.HOLIDAY_TRADITION), class_restrictions=('SituationActivity',), pack_safe=True)))), role_updates_activity_preferences=OptionalTunable(description="""
                    If enabled, the assignment of this role will trigger updating the Activities Panel.
                    """, tunable=TunableReference(description="""
                        The job that triggers an Activities Panel update.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB))), preferred_activity_icon=TunableResourceKey(description="""
                    The sub-icon that will be shown on the Available Activity cell if the Situation
                    considers it 'preferred'.
                    """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, tuning_group=GroupNames.UI), preferred_activity_footer=TunableLocalizedStringFactory(description="""
                    The footer used to indicate the reason the activity is preferred. This string should
                    include a Sim name token that will be populated by the sim with a preference.
                    """, allow_none=True))), 'minimum_activities_required': OptionalTunable(description="""
            If enabled, there will be a minimum number of activities required to be selected when the situation is
            scored ('Activity Event' checkbox checked). 
            The green check mark by the activities button will not be checked and the done button will be greyed out 
            with a tuned tooltip when the requirement is not met.
            """, tunable=TunableTuple(minimum_activities=TunableRange(description="""
                    The minimum number of activities that must be selected. If the minimum number is greater than the
                    length of Available Activities or Required Activities, there will be an error.
                    """, tunable_type=int, minimum=1, default=1), activities_disabled_tooltip=TunableLocalizedString(description="""
                    The tooltip text to show over the disabled done button when minimum activities selected is not met.
                    This string should have a space for a number to go as that will be passed in via code.
                    """))), 'customizable_style': OptionalTunable(description="""
            If enabled, allows the player to customize the guest attire and outfits of certain roles.
            """, tunable=TunablePackSafeReference(description="""
                A references to SituationStyleData that defines the style options for this Situation.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=(SituationStyleData,))), 'display_special_object': OptionalTunable(description="""
            If enabled, this will show a special object in the Style portion of the situation creation UI.
            """, tunable=TunableTuple(description="""
                Information about displaying the special object.
                """, help_tooltip=TunableLocalizedString(description="""
                   The tooltip on the help icon for the Speical Object Display.
                   """), no_object_icon=TunableIcon(description="""
                    The icon to show if no Special Object has been selected yet.
                    """), no_object_label=TunableLocalizedString(description="""
                    The label to show if no Special Object has been selected. This will show where the object name would
                    otherwise be.
                    """))), 'audio_sting_on_start': TunableResourceKey(description="""
            The sound to play when the Situation starts.
            """, default=None, resource_types=(sims4.resources.Types.PROPX,), tuning_group=GroupNames.AUDIO), 'background_audio': OptionalTunable(description="""
            If enabled then we will play audio in the background while this
            user facing situation is running.
            """, tunable=TunableResourceKey(description="""
                Audio that will play throughout the situation in the background
                and will end at the end of the situation.
                """, default=None, resource_types=(sims4.resources.Types.PROPX,)), tuning_group=GroupNames.AUDIO), 'duration': TunableSimMinute(description="""
            How long the situation will last in sim minutes. 0 means forever.
            """, default=60), 'duration_randomizer': TunableSimMinute(description="""
            A random time between 0 and this tuned time will be added to the
            situation's duration.
            """, default=0, minimum=0), 'max_participants': Tunable(description="""
            Maximum number of Sims the player is allowed to invite to this Situation.
            """, tunable_type=int, default=16, tuning_group=GroupNames.UI), '_initiating_sim_tests': TunableSituationInitiationSet("""
            A set of tests that will be run on a sim attempting to initiate a
            situation.  If these tests do not pass then this situation will not
            be able to be chosen from the UI. If the tooltip is enabled, the next
            button will be greyed out with it in the Situation Creation UI along 
            with the situation cell and checkbox in the list, otherwise it will
            not show on failure. Actor will be the initiating Sim and when targeted,
            the TargetSim will be the target. If you'd like to tune a test with a
            target only when the situation is targeted, please see Tests tunable in
            Targeted Situation tuning.
            """), 'targeted_situation': OptionalTunable(description="""
            If enabled, the situation can be used as a targeted situation,
            such as a Date. When Targeted Situation is enabled, the Actor
            and Target will be pre-populated and locked into the jobs tuned.
            """, tunable=TargetedSituationSpecific.TunableFactory()), 'compatible_venues': TunableList(description="""
            In the Plan an Event UI, lots that are these venues will be
            added to the list of lots on which the player can throw the
            event. The player can always choose their own lot and lots of
            their guests.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.VENUE), pack_safe=True, tuning_group=GroupNames.VENUES)), 'venue_region_must_be_compatible': Tunable(description="""
            If enabled, venues will only be considered if they are in a
            region that is compatible with the current region (regions with
            at least one shared tag).
            """, tunable_type=bool, default=False), 'venue_invitation_message': OptionalTunable(description="""
            If enabled, show a dialog when the situation tries to start on a
            venue.
            """, tunable=UiDialogOkCancel.TunableFactory(description="""
                The message that will be displayed when this situation tries to
                start for the venue.
                
                Two additional tokens are passed in: the situation's name and
                the job's name.
                """), tuning_group=GroupNames.VENUES), 'venue_situation_player_job': TunableReference(description="""
            The job that the player will be put into when they join in a
            user_facing special situation at a venue.
            
            Note: This must be tuned to allow this situation to be in a
            venue's special event schedule. The job also must be a part of
            the Situation.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), allow_none=True, tuning_group=GroupNames.VENUES), 'tags': TunableSet(description="""
            Tags for arbitrary groupings of situation types.
            """, tunable=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=['situation'], default=Tag.INVALID, pack_safe=True)), '_relationship_between_job_members': TunableList(description="""
            Whenever a sim joins either job_x or job_y, the sim is granted
            the tuned relationship bit with every sim in the other job. The
            relationship bits are added and remain as long as the sims are
            assigned to the tuned pair of jobs.
            
            This creates a relationship between the two sims if one does not exist.
            
            E.g. Date situation uses this feature to add bits to the sims'
            relationship in order to drive autonomous behavior during the
            lifetime of the date.
            """, tunable=TunableTuple(job_x=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), job_y=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), relationship_bits_to_add=TunableSet(description="""
                    A set of RelationshipBits to add to relationship between the sims.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',)))), tuning_group=GroupNames.TRIGGERS), '_implies_greeted_status': Tunable(description="""
            If checked then a sim, in this situation, on a residential lot
            they do not own, is consider greeted on that lot.
            
            Greeted status related design documents:
            //depot/Sims4Projects/docs/Design/Gameplay/HouseholdState/Ungreeted_Lot_Behavior_DD.docx
            //depot/Sims4Projects/docs/Design/Gameplay/Simulation/Active Lot Changing Edge Cases.docx
            """, tunable_type=bool, default=False), 'screen_slam_no_medal': OptionalTunable(description="""
            Screen slam to show when this situation is completed and no
            medal is earned.
            Localization Tokens: Event Name - {0.String}, Medal Awarded - 
            {1.String}
            """, tunable=ui.screen_slam.TunableScreenSlamSnippet()), 'screen_slam_bronze': OptionalTunable(description="""
            Screen slam to show when this situation is completed and a
            bronze medal is earned.
            Localization Tokens: Event Name - {0.String}, Medal Awarded - 
            {1.String}
            """, tunable=ui.screen_slam.TunableScreenSlamSnippet()), 'screen_slam_silver': OptionalTunable(description="""
            Screen slam to show when this situation is completed and a
            silver medal is earned.
            Localization Tokens: Event Name - {0.String}, Medal Awarded - 
            {1.String}
            """, tunable=ui.screen_slam.TunableScreenSlamSnippet()), 'screen_slam_gold': OptionalTunable(description="""
            Screen slam to show when this situation is completed and a
            bronze medal is earned.
            Localization Tokens: Event Name - {0.String}, Medal Awarded - 
            {1.String}
            """, tunable=ui.screen_slam.TunableScreenSlamSnippet()), 'time_jump': TunableSituationTimeJumpVariant(description="""
            Determine how the situation handles the zone time being different on
            load than what it was on save. This is primarily useful for
            commercial venue background situations and career event situations.
            """, tuning_group=GroupNames.SPECIAL_CASES), 'can_remove_sims_from_work': Tunable(description="""
            If checked then this situation will cause sims to end work early
            when they are on the guest list. If unchecked, it will not. This
            option will not affect active career situations or NPC career
            situations like tending the bar.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SPECIAL_CASES), '_survives_active_household_change': Tunable(description="""
            If checked then this situation will load even if the active
            household has changed since it was saved. It will attempt to
            restore Sims to their saved jobs. This is primarily useful for
            commercial venue background situations.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), '_maintain_sims_consistency': Tunable(description="""
            If checked, Sims in the saved situation that were pushed home 
            because they had been saved in the zone for many Sim hours will 
            be back. Otherwise, we will find replacement.
            
            Ex. We don't want to replace Butler with new Sim if previous
            Butler is no longer in the lot.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), '_hidden_scoring_override': Tunable(description="""
            If checked then even if this situation has its scoring disabled it
            still will count score and provide rewards to the player.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), '_is_unique': Tunable(description="""
            If set, only a single instance of this situation can exist at once
            in a given zone.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), '_ensemble': OptionalTunable(description="""
            If enabled then we will keep Sims in a specific ensemble for the
            duration of the situation.
            """, tunable=TunableTuple(description="""
                Tunables for putting Sims into ensembles.
                """, ensemble_type=TunablePackSafeReference(description="""
                    The type of Ensemble to put the sims into.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ENSEMBLE)), remove_before_add=Tunable(description="""
                    If checked then before we add the Sim to the ensemble we
                    will remove them from from ensembles of the specified type.
                    This can be used to force Sims into only an ensemble of
                    Sims in this situation.
                    """, tunable_type=bool, default=False), ignore_situation_removal=Tunable(description="""
                    If checked then we will not remove the Sim from the
                    ensemble of this type when the Sim is removed from the
                    situation.
                    """, tunable_type=bool, default=True), ensemble_option=TunableEnumEntry(description="""
                    How we want to add Sims to an ensemble:
                    ONLY_WITHIN_SITUATION: Put the Sims in this situation into
                    an ensemble of this type.  Every time a sim is added we
                    try and do this so if the user destroys the ensemble and
                    then another Sim is spawned for it the ensemble will be
                    recreated.
                    
                    ADD_TO_ACTIVE_HOUSEHOLD: Every time a Sim is spawned for
                    this situation they are put into an ensemble with the
                    instanced active household.  This is useful if you want to
                    put the Sims in a situation with someone who is not in it. 
                    
                    ADD_TO_HOST: Every time a Sim is spawned for this situation
                    they are put into an ensemble with the host of the
                    situation.  This is useful if you want to put the Sims in
                    a situation with someone who is not in it.
                    """, tunable_type=EnsembleOption, default=EnsembleOption.ONLY_WITHIN_SITUATION)), tuning_group=GroupNames.SPECIAL_CASES), 'blocks_super_speed_three': Tunable(description="""
            If enabled, this situation will block any requests to go into super
            speed 3.
            """, tunable_type=bool, default=False), 'travel_request_behavior': TunableSituationTravelRequestBehaviorVariant(description="""
            Define how this situation handles incoming travel requests from
            other situations when running as user-facing.
            """), 'allowed_in_super_speed_3': Tunable(description="""
            If enabled, this situation will skip the super speed 3 rules and
            be allowed to trigger at that speed.
            This will only affect walkby's as they are the only restricted
            by speed 3.
            """, tunable_type=bool, default=False), 'should_send_on_lot_home_in_super_speed_3': Tunable(description="""
            If enabled, on_lot sims in this situation will not prevent SS3.  If
            SS3 is triggered they will be sent home.
            """, tunable_type=bool, default=False), 'can_be_sent_home_in_super_speed_3': Tunable(description="""
            If disabled, this sim will never be sent home by a transition into SS3, despite being on the lot or not.
            """, tunable_type=bool, default=True), 'super_speed3_replacement_speed': OptionalTunable(description="""
            If enabled and this situation blocks super speed 3, the situation will attempt to request
            this speed if it is running when super speed 3 tries to kick in.
            """, tunable=TunableEnumEntry(tunable_type=ClockSpeedMode, invalid_enums=(ClockSpeedMode.PAUSED, ClockSpeedMode.INTERACTION_STARTUP_SPEED, ClockSpeedMode.SUPER_SPEED3), default=ClockSpeedMode.SPEED3)), 'weight_multipliers': TunableMultiplier.TunableFactory(description="""
            Tunable tested multiplier to apply to any weight this situation
            might have as part of a Situation Curve. These multipliers will be
            applied globally anywhere this situation is tuned as part of a
            situation curve (i.e. Walkby Tuning) so it should only be used in
            cases where you ALWAYS want this multiplier applied.
            
            NOTE: You can still tune more multipliers on the individual walk by
            instances. The multipliers will all stack together.
            
            *IMPORTANT* The only participants that work are ones
            available globally, such as Lot and ActiveHousehold. Only
            use these participant types or use tests that don't rely
            on any, such as testing all objects via Object Criteria
            test or testing active zone with the Zone test.
            """, locked_args={'base_value': 1}), 'disallows_curfew_violation': Tunable(description="""
            If this is checked then the Sim is unable to violate curfew while
            in the situation. If this is not checked then the Sim can vioalte
            curfew as normal.
            """, tunable_type=bool, default=False), 'suppress_scoring_progress_bar': Tunable(description="""
            If this is checked, UI will no longer show the scoring progress bar
            and instead show the situation name in its stead.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'situation_end_time_string': OptionalTunable(description="""
            When disabled the situation end time will not be shown. When enabled the situation end
            time will be displayed above the score bar. The string displayed will be the tuned
            string.
            """, tunable=TunableLocalizedStringFactory(description="""
                The string to display as the situation end time string.
                """), enabled_by_default=True, enabled_name='show_end_time', disabled_name='suppress_end_time', tuning_group=GroupNames.UI), 'cancel_tooltip_override': OptionalTunable(description="""
            When enabled will override the default tooltip text for the cancel button which is based on the
            situation display type.
            """, tunable=TunableLocalizedStringFactory(description="""
                The string to display as the tooltip.
                """), tuning_group=GroupNames.UI), 'situation_cancelable': Tunable(description="""
            Defaults to True. When True, the player may cancel the situation via the situation UI.
            When False, the UI will display the timer if set, but will not allow the player to
            cancel the situation.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.UI), 'show_timer_in_scored_situation': Tunable(description="""
            If this is checked, then the situation timer will display in scored
            situations.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'highlight_first_incomplete_minor_goal': Tunable(description="""
            If this is checked, we will tell user-facing Situation UI 
            to highlight the first uncompleted minor goal set.
            
            Note that gameplay currently does not guard against being able 
            to complete the other goal sets in the situation currently, 
            so the goalsets should be tuned in such a manner 
            that they do not overlap.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'situation_display_type_override': OptionalTunable(description="""
            Tune to override the value of the situation display type. By default,
            this is set to be NORMAL on base situations. If this is enabled and
            the display type is tuned in Multi Instance Situation Display Types
            in situation_manager, multiple instances will be allowed (Allow 
            Multiple Instances tuning on this situation will also effect this).
            """, tunable=TunableEnumEntry(description="""
                The display type used by UI to determine the Situation Display format.
                """, tunable_type=SituationDisplayType, default=SituationDisplayType.NORMAL, tuning_group=GroupNames.UI)), 'allow_multiple_instances': Tunable(description="""
            If checked, multiple instances of the situation are allowed. For example, if two Sims are allowed to travel
            and go to high school together and both run the situation, this should be checked. The check will test if
            this has been checked or if Situation Display Type Override is in the tuned list of Multi Instance
            Situation Display Types from situation_manager.
            """, tunable_type=bool, default=False), 'can_be_replaced': Tunable(description="""
            If checked, the situation can be replaced by a situation with the same
            situation display type when 1 is currently running and multiple instances
            are not allowed, for example if a date situation is running which has
            display type overridden to be ROMANCE and then the player clicks OK from
            player planned drama node to start a previously planned date, the current
            situation will cancel and the planned one will begin.
            """, tunable_type=bool, default=False), '_use_spawner_tags_on_travel': Tunable(description="""
            If checked the situation will spawn sims according to its job 
            spawner tags instead of always defaulting to the player Arrival
            spawner.
            """, tunable_type=bool, default=False), 'disabled_interaction_tooltip': OptionalTunable(description="""
            If enabled, this is the text that will appear as a flyaway when the
            player attempts to start an interaction while this situation is in
            active.
            """, tunable=TunableLocalizedStringFactory(description="""
                The flyaway text for the disabled interaction.
                """)), 'park_interactions_on_SS3': TunableList(description="""
            If any interaction tuned on this list, we will push a random interaction from 
            this list to all NPC sims in this situation so they are allowed to be on lot
            running these interactions during SS3.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True)), 'display_style': TunableEnumEntry(description="""
            The style overlay to apply to this situation.
            """, tunable_type=SituationDisplayStyle, default=SituationDisplayStyle.DEFAULT, tuning_group=GroupNames.UI), 'build_buy_lock_reason': OptionalTunable(description="""
            If enabled then build buy will be disabled during this situation.
            """, tunable=TunableLocalizedString(description="""
                The reason build buy is locked. For this case, it is because
                build buy is not allowed during active career. Used on the disabled
                buildbuy button in the HUD.
                """)), 'goal_tracker_type': TunableSituationGoalTrackerVariant(description="""
            Set the goal tracker type used on this situation.
            """, tuning_group=GroupNames.GOALS), 'run_carry_fixup_on_destroy': Tunable(description="""
            If True, we will run carry fixup commands on all situation sims
            when the situation is being destroyed.
            
            For example, we set this to True on situation_Career_InteriorDecorator_HideClients,
            so interior decorator clients will come back with their infants being held. 
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), '_allow_external_autonomy': Tunable(description="""
            If True, this situation will allow Sims external to the situation
            to autonomously run interactions on Sims in the situation.
            If False, Sims external to the situation will be discouraged from
            autonomously running interactions on Sims in the situation.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.AUTONOMY), '_supports_automatic_bronze': Tunable(description="""
            If True, the situation will allow automatic bronze traits on the host Sim to
            promote the score to bronze at the start. Primarily for event-hosted situations.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SPECIAL_CASES), '_always_run_situation_ended_events': Tunable(description="""
            If True, this situation should always run situation ended events.
            These normally only run for goaled situations, but will
            also run for non-goaled situations if this is checked.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'jobs_per_row': TunableRange(description="""
            The number of columns per row of jobs in the SituationCreation panel.
            """, tunable_type=int, default=3, minimum=1, maximum=5, tuning_group=GroupNames.UI), 'job_cell_padding': TunableTuple(description="""
            The padding surrounding job cells in the SituationCreation panel.
            """, top=Tunable(tunable_type=int, default=5), right=Tunable(tunable_type=int, default=20), bottom=Tunable(tunable_type=int, default=3), left=Tunable(tunable_type=int, default=0), tuning_group=GroupNames.UI), 'sim_filter_requesting_sim_override': OptionalTunable(description="""
            If enabled, the sim chosen for this job in the Situation Creation
            panel will be used as the \"Requesting Sim\" for Sim Filters.
            """, tunable=TunablePackSafeReference(description="""
                The job of the sim who should be considered the \"Requesting Sim\".
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB)), tuning_group=GroupNames.SPECIAL_CASES), 'lot_priority_and_sorting': TunableTuple(description="""
            Parameters to set the priority for lots for this situation.
            """, object_tags_string=Tunable(description="""
                This string needs to match one from Client_ObjectTags tuning.
                We will use the tags associated to that string to prioritize lots that have objects with those tags.
                """, tunable_type=str, default='', allow_empty=True), requires_objects_text=TunableLocalizedString(description="""
                If Object Tags String is set, this text will be shown on lots that don't have objects with the tags.
                """, allow_none=True), world_with_top_priority=TunableReference(description="""
                The lots in this world will be prioritized above others.
                """, manager=services.get_instance_manager(sims4.resources.Types.REGION), class_restrictions=('Region',), allow_none=True, pack_safe=True), additional_lots=TunableList(description="""
                A list of additional lots that will be shown in the lot selector,
                even though none of the guests or host live there.
                """, tunable=TunableLotDescription(pack_safe=True)), tuning_group=GroupNames.UI)}
    SITUATION_SCORING_REMOVE_INSTANCE_TUNABLES = ('main_goal', '_main_goal_visibility_test', 'minor_goal_chains', 'main_goal_audio_sting', 'goal_sub_text', 'goal_button_text', 'highlight_first_incomplete_minor_goal', 'suppress_scoring_progress_bar', '_level_data', 'screen_slam_gold', 'screen_slam_silver', 'screen_slam_bronze', 'screen_slam_no_medal', '_supports_automatic_bronze')
    SITUATION_START_FROM_UI_REMOVE_INSTANCE_TUNABLES = ('_cost', 'compatible_venues', 'venue_invitation_message', 'venue_situation_player_job', 'category', 'max_participants', '_initiating_sim_tests', '_icon', 'entitlement', 'job_display_ordering')
    SITUATION_USER_FACING_REMOVE_INSTANCE_TUNABLES = ('_display_name', 'end_situation_dialog', 'travel_request_behavior', 'recommended_job_object_notification', 'recommended_job_object_text', 'situation_description', 'situation_location_description', 'situation_main_objective', 'situation_display_description', 'tutorial')
    NON_USER_FACING_REMOVE_INSTANCE_TUNABLES = ('_buff', 'targeted_situation', '_resident_job', '_relationship_between_job_members', 'audio_sting_on_start', 'background_audio', 'force_invite_only') + SITUATION_SCORING_REMOVE_INSTANCE_TUNABLES + SITUATION_START_FROM_UI_REMOVE_INSTANCE_TUNABLES + SITUATION_USER_FACING_REMOVE_INSTANCE_TUNABLES
    SITUATION_EVENT_REMOVE_INSTANCE_TUNABLES = ('_buff', '_cost', 'venue_invitation_message', 'venue_situation_player_job', 'category', 'main_goal', '_main_goal_visibility_test', 'minor_goal_chains', 'goal_sub_text', 'goal_button_text', 'highlight_first_incomplete_minor_goal', 'suppress_scoring_progress_bar', 'max_participants', '_initiating_sim_tests', '_icon', 'targeted_situation', '_resident_job', 'situation_description', 'situation_location_description', 'situation_main_objective', 'situation_display_description', 'tutorial', 'job_display_ordering', 'entitlement', '_relationship_between_job_members', 'main_goal_audio_sting', 'audio_sting_on_start', 'background_audio', '_level_data', '_display_name', 'end_situation_dialog', 'screen_slam_gold', 'screen_slam_silver', 'screen_slam_bronze', 'screen_slam_no_medal', 'force_invite_only', 'recommended_job_object_notification', 'recommended_job_object_text', 'travel_request_behavior', '_supports_automatic_bronze')

    @classmethod
    def _tuning_loaded_callback(cls):
        cls.situation_level_data = SituationLevelDataTuningMixin.get_aggregated_situation_level_data(cls._level_data)

    @classmethod
    def _verify_tuning_callback(cls):
        if cls._resident_job is not None and cls._resident_job.filter is None:
            logger.error('Resident Job: {} has no filter,', cls._resident_job, owner='manus')
        if cls.targeted_situation is not None and (cls.targeted_situation.target_job is None or cls.targeted_situation.actor_job is None):
            logger.error('target_job and actor_job are required if targeted_situation is enabled.', owner='manus')
        activity_selection = cls.activity_selection
        if activity_selection is not None:
            randomize_activities = activity_selection.randomize_activities
            if randomize_activities is not None:
                available_activities = activity_selection.available_activities
                randomizable_activities = randomize_activities.randomizable_activities
                for activity in randomizable_activities:
                    if activity not in available_activities:
                        logger.error('Activity {} tuned in Randomizable Activities in situation {} was not also found in Available Activities.', activity, cls)
                if randomize_activities.num_randomized > len(randomizable_activities):
                    logger.error('Num Randomized is greater than the number of Randomizable Activities in situation {}.', cls)
        tuned_jobs = frozenset(cls.get_tuned_jobs())
        for job_relationships in cls.relationship_between_job_members:
            if job_relationships.job_x not in tuned_jobs:
                logger.error('job_x: {} has relationship tuning but is not functionally used in situation {}.', job_relationships.job_x, cls, owner='manus')
            if job_relationships.job_y not in tuned_jobs:
                logger.error('job_y: {} has relationship tuning but is not functionally used in situation {}.', job_relationships.job_y, cls, owner='manus')
            if len(job_relationships.relationship_bits_to_add) == 0:
                logger.error("relationship_bits_to_add cannot be empty for situation {}'s job pairs {} and {}.", cls, job_relationships.job_x, job_relationships.job_y, owner='manus')
            else:
                for bit in job_relationships.relationship_bits_to_add:
                    if bit is None:
                        logger.error("relationship_bits_to_add cannot contain empty bit for situation {}'s job pairs {} and {}.", cls, job_relationships.job_x, job_relationships.job_y, owner='manus')
        calculated_width = (cls.SITUATION_CREATION_ROLESLOTCELLVIEW_WIDTH + cls.job_cell_padding.left + cls.job_cell_padding.right)*cls.jobs_per_row
        if calculated_width > cls.SITUATION_CREATION_ROLE_PANEL_WIDTH:
            logger.error("Tuned 'Job Role Padding' and 'Jobs Per Row' will be too large for the panel.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._duration_alarm_handle = None
        self._goal_tracker = None
        self._dynamic_goals = self._seed.extra_kwargs.get('dynamic_goals', None)

    @classproperty
    def allow_user_facing_goals(cls):
        (goal_tracker_type, _) = cls.goal_tracker_type()
        force_user_facing_goals_from_tuned_tracker = goal_tracker_type in FORCE_USER_FACING_GOAL_TRACKERS
        return cls.main_goal is not None or (len(cls.minor_goal_chains) > 0 or force_user_facing_goals_from_tuned_tracker)

    def get_main_goal(self, **kwargs):
        if self.main_goal is not None:
            return self.main_goal(**kwargs)
        else:
            return

    def get_main_goal_audio_sting(self):
        return self.main_goal_audio_sting

    def get_minor_goal_chains(self):
        return self.minor_goal_chains

    def get_goal_sub_text(self):
        return self.goal_sub_text

    def get_goal_button_text(self):
        return self.goal_button_text

    def get_goal_button_required_packs(self) -> 'frozenset':
        pass

    @property
    def is_goal_button_enabled(self):
        return True

    @property
    def cancelable(self) -> 'bool':
        return self.situation_cancelable

    @property
    def situation_display_type(self):
        if self.situation_display_type_override:
            return self.situation_display_type_override
        return super().situation_display_type

    @classmethod
    def fake_perform_job(cls):
        pass

    @classmethod
    def get_possible_zone_ids_for_situation(cls, host_sim_info:'Optional[SimInfo]'=None, guest_ids:'Optional[List[int]]'=None) -> 'List[int]':
        possible_zones = []
        venue_manager = services.get_instance_manager(sims4.resources.Types.VENUE)
        has_residential_or_rental = any(venue_tuning.is_residential or venue_tuning.is_rental for venue_tuning in cls.compatible_venues)
        if has_residential_or_rental:
            if host_sim_info is not None:
                home_zone_id = host_sim_info.household.home_zone_id
                home_venue_tuning = venue_manager.get(build_buy.get_current_venue(home_zone_id))
                if home_venue_tuning.is_residential:
                    possible_zones.append(home_zone_id)
            if guest_ids is not None:
                for guest_id in guest_ids:
                    guest_id = int(guest_id)
                    guest_info = services.sim_info_manager().get(guest_id)
                    if guest_info is not None:
                        guest_zone_id = guest_info.household.home_zone_id
                        if guest_zone_id and guest_zone_id not in possible_zones:
                            guest_venue_tuning = venue_manager.get(build_buy.get_current_venue(guest_zone_id))
                            if guest_venue_tuning.is_residential and guest_venue_tuning in cls.compatible_venues:
                                possible_zones.append(guest_zone_id)
                        travel_group = guest_info.travel_group
                        if travel_group is not None:
                            travel_group_zone_id = travel_group.zone_id
                            if travel_group_zone_id and travel_group_zone_id not in possible_zones:
                                travel_group_venue_tuning = venue_manager.get(build_buy.get_current_venue(travel_group_zone_id))
                                if travel_group_venue_tuning.is_rental and travel_group_venue_tuning in cls.compatible_venues:
                                    possible_zones.append(travel_group_zone_id)
        venue_service = services.current_zone().venue_service
        for venue_tuning in cls.compatible_venues:
            if not venue_tuning.is_residential and not venue_tuning.is_rental:
                possible_zones.extend(venue_service.get_zones_for_venue_type_gen(venue_tuning))
        if cls.lot_priority_and_sorting.additional_lots is not None:
            for lot_description in cls.lot_priority_and_sorting.additional_lots:
                lot_id = get_lot_id_from_instance_id(lot_description)
                zone_id = services.get_persistence_service().resolve_lot_id_into_zone_id(lot_id, ignore_neighborhood_id=True)
                if zone_id not in possible_zones:
                    possible_zones.append(zone_id)
        return possible_zones

    @classmethod
    def default_job(cls):
        return cls._default_job

    @classmethod
    def resident_job(cls):
        return cls._resident_job

    def _expand_guest_list_based_on_tuning(self):
        super()._expand_guest_list_based_on_tuning()
        if self._jobs_with_additional_pets:
            sim_info_manager = services.sim_info_manager()
            unique_pets = set()
            processed_households = set()
            for job in self._jobs_with_additional_pets:
                job_allowed_species = self._jobs_with_additional_pets[job].species
                for guest in self._guest_list.get_guest_infos_for_job(job):
                    sim_info = sim_info_manager.get(guest.sim_id)
                    guest_household = sim_info.household
                    if guest_household in processed_households:
                        continue
                    processed_households.add(guest_household)
                    for pet in guest_household.get_pets_gen():
                        if pet in unique_pets:
                            continue
                        if pet.species not in job_allowed_species:
                            continue
                        unique_pets.add(pet)
                        guest_info = SituationGuestInfo.construct_from_purpose(pet.sim_id, self._jobs_with_additional_pets[job].pet_job_and_role.situtation_job, SituationInvitationPurpose.AUTO_FILL)
                        self._guest_list.add_guest_info(guest_info)

    @classmethod
    def get_prepopulated_job_for_sims(cls, sim, target_sim_id=None):
        if target_sim_id and cls.targeted_situation is not None:
            sim_info = services.sim_info_manager().get(target_sim_id)
            if sim_info is None:
                return
            else:
                prepopulated = [(sim.id, cls.targeted_situation.actor_job.guid64), (target_sim_id, cls.targeted_situation.target_job.guid64)]
                return prepopulated

    def _display_role_objects_notification(self, sim, bullets):
        text = self.recommended_job_object_text(bullets)
        notification = self.recommended_job_object_notification(sim, text=lambda *_, **__: text)
        notification.show_dialog()

    @property
    def pie_menu_icon(self):
        return self._pie_menu_icon

    @classproperty
    def display_name(self):
        return self._display_name

    @property
    def description(self):
        return self.situation_description

    @property
    def location_description(self):
        return self.situation_location_description

    @property
    def main_objective(self):
        return self.situation_main_objective

    @classproperty
    def icon(self):
        return self._icon

    @property
    def start_audio_sting(self):
        return self.audio_sting_on_start

    @property
    def audio_background(self):
        return self.background_audio

    def get_target_object(self):
        pass

    def get_created_object(self):
        pass

    def get_situation_items(self):
        pass

    @property
    def situation_goal_type_ids(self):
        return self._seed.situation_goal_type_ids

    @property
    def situation_activity_ids(self):
        return self._seed.situation_activity_ids

    @classmethod
    def get_preferred_activities(cls, sim_ids:'List[int]', job:'SituationJob') -> 'List[int]':
        return []

    @property
    def end_audio_sting(self):
        current_level = self.get_level()
        level_data = self.get_level_data(current_level)
        if level_data is not None and level_data.audio_sting_on_end is not None:
            return level_data.audio_sting_on_end
        else:
            return

    @classproperty
    def relationship_between_job_members(cls):
        return cls._relationship_between_job_members

    @classproperty
    def implies_greeted_status(cls):
        return cls._implies_greeted_status

    @classmethod
    def cost(cls):
        return cls._cost

    @classproperty
    def survives_active_household_change(cls):
        return cls._survives_active_household_change

    @classproperty
    def maintain_sims_consistency(cls):
        return cls._maintain_sims_consistency

    @classproperty
    def is_unique_situation(cls):
        return cls._is_unique

    def _get_duration(self) -> 'TimeSpan':
        if self._seed.duration_override is not None:
            return self._seed.duration_override
        tuning_duration_in_minutes = self.duration + random.randint(0, self.duration_randomizer)
        return create_time_span(minutes=tuning_duration_in_minutes)

    def get_remaining_time(self):
        if self._duration_alarm_handle is None:
            return
        return self._duration_alarm_handle.get_remaining_time()

    def _get_remaining_time_for_gsi(self):
        return self.get_remaining_time()

    def _get_remaining_time_in_minutes(self):
        time_span = self.get_remaining_time()
        if time_span is None:
            return 0
        return time_span.in_minutes()

    def _get_goal_tracker(self):
        return self._goal_tracker

    def offer_minor_goal(self, minor_goal_chain:'SituationGoalSet', target_sim_info:'SimInfo'):
        return self._goal_tracker.offer_additional_minor_goals(minor_goal_chain, target_sim_info)

    def remove_minor_goals(self, goal_chains_to_remove:'SituationGoalSet'):
        self._goal_tracker.remove_minor_goals(goal_chains_to_remove)

    def get_situation_display_description(self) -> 'Optional[LocalizedString]':
        return self.situation_display_description

    def get_tutorial_id(self) -> 'int':
        if self.tutorial is None:
            return
        return self.tutorial.guid64

    def _send_build_buy_lock(self):
        if self.build_buy_lock_reason is not None:
            op = BuildBuyLockUnlock(True, self.build_buy_lock_reason)
            distributor.system.Distributor.instance().add_op_with_no_owner(op)

    def _save_custom(self, seed):
        super()._save_custom(seed)
        if self._goal_tracker is not None:
            self._goal_tracker.save_to_seed(seed)

    def _initialize_situation_jobs(self):
        super()._initialize_situation_jobs()
        for job_tuning in self._jobs_with_additional_pets.values():
            self._add_job_type(job_tuning.pet_job_and_role.situtation_job, job_tuning.pet_job_and_role.role_state)

    def start_situation(self):
        super().start_situation()
        self._set_duration_alarm()
        self._send_build_buy_lock()
        if self.should_track_score and self._goal_tracker is None:
            if self._dynamic_goals is None:
                (_, self._goal_tracker) = self.goal_tracker_type(self)
            else:
                self._goal_tracker = situations.dynamic_situation_goal_tracker.DynamicSituationGoalTracker(self)

    def load_situation(self):
        result = super().load_situation()
        if result:
            self._send_build_buy_lock()
        return result

    def _load_situation_states_and_phases(self):
        super()._load_situation_states_and_phases()
        self._set_duration_alarm()
        if not self._seed.goal_tracker_seedling:
            return
        if self._seed.goal_tracker_seedling.goal_tracker_type == GoalTrackerType.STANDARD_GOAL_TRACKER:
            self._goal_tracker = situations.situation_goal_tracker.SituationGoalTracker(self)
        elif self._seed.goal_tracker_seedling.goal_tracker_type == GoalTrackerType.DYNAMIC_GOAL_TRACKER:
            self._goal_tracker = situations.dynamic_situation_goal_tracker.DynamicSituationGoalTracker(self)
        elif self._seed.goal_tracker_seedling.goal_tracker_type == GoalTrackerType.ACTIVITY_GOAL_TRACKER:
            self._goal_tracker = situations.dynamic_situation_goal_tracker.ActivitySituationGoalTracker(self)
        elif self._seed.goal_tracker_seedling.goal_tracker_type == GoalTrackerType.STANDARD_GRAPHED_GOAL_TRACKER:
            self._goal_tracker = situations.situation_graphed_goal_tracker.SituationGraphedGoalTracker(self)

    def change_duration_by_timespan(self, duration:'TimeSpan') -> 'None':
        if not self.is_running:
            logger.error("Trying to change the duration of a situation {} that's not running.", self)
        self._set_duration_alarm(duration_override=duration)
        if self.is_user_facing:
            self.add_situation_duration_change_op()

    def change_duration_by_minutes(self, duration:'int') -> 'None':
        new_duration = create_time_span(minutes=duration)
        self.change_duration_by_timespan(new_duration)

    def _set_duration_alarm(self, duration_override:'TimeSpan'=None) -> 'None':
        if duration_override is not None:
            duration = duration_override
        else:
            duration = self._get_duration()
        self.set_end_time(duration)
        if duration > TimeSpan.ZERO:
            if self._duration_alarm_handle is not None:
                alarms.cancel_alarm(self._duration_alarm_handle)
            self._duration_alarm_handle = alarms.add_alarm(self, duration, self._situation_timed_out)

    def _cancel_duration_alarm(self):
        if self.is_user_facing:
            logger.error('Canceling duration alarm for a User-Facing Situation {}', self, owner='rmccord')
        if self._duration_alarm_handle is not None:
            alarms.cancel_alarm(self._duration_alarm_handle)

    def on_situation_goal_button_clicked(self):
        pass

    def pre_destroy(self):
        pass

    def _destroy(self):
        if self._duration_alarm_handle is not None:
            alarms.cancel_alarm(self._duration_alarm_handle)
        if self._goal_tracker is not None:
            self._goal_tracker.destroy()
            self._goal_tracker = None
        if self.run_carry_fixup_on_destroy:
            sims_to_run_carry = {sim.sim_info for sim in self.sims_in_situation()}
            carry.carry_elements.run_fixup_carryable_sims(sims_to_run_carry=sims_to_run_carry)
        super()._destroy()

    def on_remove(self):
        if self.build_buy_lock_reason is not None:
            op = BuildBuyLockUnlock(False)
            distributor.system.Distributor.instance().add_op_with_no_owner(op)
        super().on_remove()

    def _situation_timed_out(self, _):
        logger.debug('Situation time expired: {}', self)
        self._self_destruct()

    @classmethod
    def is_situation_available(cls, initiating_sim, target_sim_id=0):
        targeted_situation = cls.targeted_situation
        if target_sim_id == 0 and targeted_situation is not None and targeted_situation.override_targeted_situation:
            is_targeted = False
        else:
            is_targeted = targeted_situation is not None and targeted_situation.target_job is not None
        if is_targeted and target_sim_id:
            if not targeted_situation.target_job.can_sim_be_given_job(target_sim_id, initiating_sim.sim_info):
                return TestResult(False)
        elif (target_sim_id == 0) != (is_targeted == False):
            return TestResult(False)
        if is_targeted:
            resolver = event_testing.resolver.DoubleSimResolver(initiating_sim.sim_info, services.sim_info_manager().get(target_sim_id))
        else:
            resolver = event_testing.resolver.SingleSimResolver(initiating_sim.sim_info)
        result = cls._initiating_sim_tests.run_tests(resolver)
        targeted_tests = targeted_situation.tests if is_targeted and targeted_situation else None
        if not result or targeted_tests is None:
            return result
        else:
            return targeted_tests.run_tests(resolver)

    @classmethod
    def get_predefined_guest_list(cls):
        pass

    @classmethod
    def is_venue_location_valid(cls, zone_id):
        compatible_region = services.current_region() if cls.venue_region_must_be_compatible else None
        return services.current_zone().venue_service.get_zone_venue_type_valid_for_venue_types(zone_id, cls.compatible_venues, compatible_region=compatible_region) is not None

    @classmethod
    def get_venue_location(cls):
        compatible_region = services.current_region() if cls.venue_region_must_be_compatible else None
        (zone_id, _) = services.current_zone().venue_service.get_zone_and_venue_type_for_venue_types(cls.compatible_venues, compatible_region=compatible_region)
        return zone_id

    @classmethod
    def has_venue_location(cls):
        compatible_region = services.current_region() if cls.venue_region_must_be_compatible else None
        return services.current_zone().venue_service.has_zone_for_venue_type(cls.compatible_venues, compatible_region=compatible_region)

    @classproperty
    def main_goal_visibility_test(cls):
        return cls._main_goal_visibility_test

    @classproperty
    def _ensemble_data(cls):
        return cls._ensemble

    @classmethod
    def has_minor_or_active_goals(cls):
        return True

    @property
    def should_track_score(self):
        return self.scoring_enabled or self._hidden_scoring_override

    @property
    def should_give_rewards(self):
        return self.scoring_enabled or self._hidden_scoring_override

    @property
    def always_run_situation_ended_events(self):
        return self._always_run_situation_ended_events

    def is_in_joinable_state(self):
        return True

    @property
    def custom_event_keys(self):
        return [type(self)] + list(self.tags)

    @classproperty
    def use_spawner_tags_on_travel(cls):
        return cls._use_spawner_tags_on_travel

    @classproperty
    def allow_external_autonomy(cls):
        return cls._allow_external_autonomy

    @classproperty
    def supports_automatic_bronze(cls):
        return cls._supports_automatic_bronze

