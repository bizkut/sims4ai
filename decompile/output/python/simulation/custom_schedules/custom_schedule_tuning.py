# Decompiled with unpyc3
import services
from event_testing.tests import TunableTestSet
from sims4.tuning.tunable import TunablePackSafeReference, TunableRange, Tunable, TunableReference, TunableMapping, TunablePackSafeLotDescription, OptionalTunable, TunableList, TunableTuple, TunablePackSafeResourceKey
from sims4.resources import Types
from sims4.tuning.tunable_base import GroupNames
from tunable_time import TunableTimeSpan
import sims4.log
from ui.ui_dialog_labeled_icons import TunableUiDialogVariant
from ui.ui_dialog_notification import UiDialogNotification
logger = sims4.log.Logger('CustomSchedules', default_owner='cparrish')

class CustomScheduleTuning:
    SCHEDULE_DEFAULT_BEHAVIOR_ENCOURAGEMENT_AD_DATA = Tunable(description="""
        The default value that a TimeSlot's Default Behavior Rule encouragement static commodity
        will advertise at.
        """, tunable_type=int, default=32)
    SCHEDULE_ENCOURAGEMENT_AD_DATA = Tunable(description="""
        The default value that CustomScheduleAssignment rule encouragement static commodities
        will advertise at.""", tunable_type=int, default=64)
    SCHEDULE_ENCOURAGEMENT_MULTIPLIER = TunableRange(description="""
        The multiplier to apply to an interaction's final autonomy score in the case that a CustomSchedule rule
        encourages that action. This tunable has the responsibility of making sure Sims will not run
        encouraged interactions 100% of the time with no chance of normal things like solving motives, even if those
        actions are not encouraged.
        """, tunable_type=float, default=1.25, minimum=0)
    SCHEDULE_ENCOURAGEMENT_SUBACTION_MULTIPLIER = TunableRange(description="""
        The multiplier  to apply to a mixer interaction's final subaction autonomy score in the case that it is
        encouraged by a CustomSchedule rule.
        """, tunable_type=float, default=100)
    SCHEDULE_ENCOURAGEMENT_FALLBACK_ACTION_MULTIPLIER = TunableRange(description="""
        The multiplier to apply to an interaction's final autonomy score in the case that a CustomSchedule Time Slot's
        fallback behavior encourages that action. This tunable has the responsibility of making sure Sims will not
        run 100% of the time with no chance of normal things like solving motives, even if those actions are not
        encouraged.
        """, tunable_type=float, default=1.25, minimum=0)
    SCHEDULE_RANDOM_ATTENDEE_FILTER = TunablePackSafeReference(description="""
        The SimFilter to use to find a valid 'random' Sim.
        """, manager=services.get_instance_manager(Types.SIM_FILTER), class_restrictions=('DynamicSimFilter',), allow_none=True)
    SCHEDULE_SIMULATION_SITUATION = TunableReference(description="""
        The reference to a situation that is used to handle underlying simulation in CustomSchedules.
        """, manager=services.get_instance_manager(Types.SITUATION), class_restrictions=('CustomScheduleBackgroundSituation',), allow_none=True, pack_safe=True)
    SCHEDULE_PLAYER_FACING_SITUATION = TunableReference(description="""
        The reference to a situation that is used to handle player-facing information for the player
        through the duration of a Getaway.
        """, manager=services.get_instance_manager(Types.SITUATION), class_restrictions=('SituationComplexCommon',), allow_none=True, pack_safe=True)
    MINIMUM_CRITERIA_SKILL_LEVEL = TunableRange(description="""
        The minimum passing skill level for sim criteria.
        """, tunable_type=int, default=3, minimum=0, maximum=10)
    MINIMUM_CRITERIA_CAREER_LEVEL = TunableRange(description="""
        The user level the career should be conformed to. If this level corresponds
        to an advanced branch and we conform or generate a sim with this filter
        and the career has branches, a branch will be chosen at random.
        """, tunable_type=int, default=1, minimum=1)
    GETAWAY_SIMS_OF_INTEREST_BUFF = TunablePackSafeReference(description="""
        The buff to denote a group of Sims in a getaway challenge as Sims of Interest.
        """, manager=services.get_instance_manager(Types.BUFF), allow_none=True)
    GETAWAY_ELIMINATION_CANDIDATE_BUFF = TunablePackSafeReference(description="""
        The buff to denote a group of Sims in a getaway challenge as elimination candidates.
        """, manager=services.get_instance_manager(Types.BUFF), allow_none=True)
    GETAWAY_TRACK_CHALLENGE_STAT = TunablePackSafeReference(description="""
        Statistic tracking daily gain/loss in a getaway elimination challenge.
        """, manager=services.get_instance_manager(Types.STATISTIC), allow_none=True)
    GETAWAY_ELIMINATION_MINIMUM_START = OptionalTunable(description="""
        If the first elimination is scheduled to happen within this amount of time from when the getaway starts,
        delay the first round of elimination by a day.
        """, tunable=TunableTimeSpan(default_hours=6))
    PREMADE_CUSTOM_SCHEDULES = TunableList(description="""
        A list of all tuning references for CustomSchedulePresets (Premade Getaways).
        """, tunable=TunableReference(description="""
            A reference to a CustomSchedulePreset (Premade Getaway).
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('CustomSchedulePreset',), pack_safe=True))
    PREMADE_CUSTOM_ASSIGNMENTS = TunableList(description="""
        A list of all tuning references for CustomScheduleAssignments.
        """, tunable=TunableReference(description="""
            A reference to a CustomScheduleAssignment.
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('CustomScheduleAssignment',), pack_safe=True))
    PREMADE_SCHEDULE_MAP = TunableMapping(description="""
        A mapping between Lot description and CustomSchedule. This is for telemetry to determine
        if a premade getaway is happening at it's intended lot.
        """, key_type=TunablePackSafeLotDescription(description="""
            A reference to the lot description file for a premade lot.
            """), value_type=TunableReference(description="""
            A reference to a CustomSchedulePreset (Premade Getaway).
            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('CustomSchedulePreset',), pack_safe=True))
    DEFAULT_MANNEQUIN_DATA = TunableTuple(description="""
        References to each of the default mannequin sim infos to use for
        CAS.
        """, male_adult=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for male adult CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)), female_adult=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for female adult CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)), male_child=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for male child CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)), female_child=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for female child CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)))
    RETURN_TO_LOT_AFFORDANCE = TunableReference(description="""
        The interaction to push a sim to return to the lot if they were off-lot.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    SIM_PICKER = TunableTuple(description="""
        Tuning that specifies filter and other criteria used to select sims to populate the sims in the 
        Schedule Editors sim picker.
        """, target_count=Tunable(description="""
            The minimum number of sims that should be available in the sim picker.  First pulls all sims that pass the 
            known filter in regards to the active household members, and then if that isn't sufficient, pulls additional 
            sims using the unknown filter until have reached the target count.
            """, tunable_type=int, default=20), known_filter=TunablePackSafeReference(description="""
            Run against each member of the active household, this filter is used to find an initial list of sims that
            the active household knows to populate the picker.  As such, should likely include some sort of 
            relationship term.
            """, manager=services.get_instance_manager(Types.SIM_FILTER), class_restrictions=('DynamicSimFilter',), allow_none=True), unknown_filter=TunablePackSafeReference(description="""
            Run if the number of known sims returned by the previous filter fails to meet the tuned target count.
            """, manager=services.get_instance_manager(Types.SIM_FILTER), class_restrictions=('DynamicSimFilter',), allow_none=True))
    CAN_CHANGE_OUTFIT_TESTS = TunableTestSet(description="""
        A set of tests that are run when determining if a sim can change clothes.
        """)
    MAX_ROLE_COUNT_TO_PRE_FILL = OptionalTunable(description="""
        If enabled, we will only pre-fill roles up to this number of sims to leave room for household sims.
        """, tunable=Tunable(tunable_type=int, default=4))
    INCOMPATIBLE_VENUE_DIALOG = TunableUiDialogVariant(description="""
        This dialog will appear if you exit buildbuy and change the venue to one incompatible with Getaways.
        After the dialog is closed, the Getaway will be cancelled.
        """, tuning_group=GroupNames.VENUES)
    NO_COMPATIBLE_SIMS_WITH_CRITERIA_TNS = UiDialogNotification.TunableFactory(description="""
        This TNS will appear when systems are unable to find or conform sims to match the criteria specified
        in a CustomScheduleAssignment's criteria.
        """)
    BLACKLIST_INTERACTIONS_FROM_GETAWAY_CANCEL = TunableList(description="""
        Prevent these interactions from being cancelled when we switch timeslots in a getaway.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True))

