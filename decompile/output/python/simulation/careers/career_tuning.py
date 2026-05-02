# Decompiled with unpyc3
from protocolbuffers.DistributorOps_pb2 import Operation
import protocolbuffers
import enum
from audio.primitive import TunablePlayAudio
from buffs.tunable import TunableBuffReference
from caches import cached
from careers import career_ops
from careers.career_enums import CareerCategory, CareerOutfitGenerationType, CareerPanelType, CareerShiftType, get_selector_type_from_career_category, CareerSelectorTypes, CareerEventDeclineOptions, TestEventCareersOrigin
from careers.career_location import TunableCareerLocationVariant
from careers.career_scheduler import TunableCareerScheduleVariant, get_career_schedule_for_level
from careers.career_story_progression import CareerStoryProgressionParameters
from distributor.ops import GenericProtocolBufferOp
from distributor.system import Distributor
from event_testing.resolver import SingleSimResolver
from event_testing.test_events import TestEvent
from event_testing.tests import TunableTestSet
from interactions import ParticipantType
from interactions.utils.adventure import Adventure
from interactions.utils.success_chance import SuccessChance
from interactions.utils.tested_variant import TunableTestedVariant
from objects.mixins import SuperAffordanceProviderMixin, TargetSuperAffordanceProviderMixin, MixerProviderMixin, MixerActorMixin
from objects.object_creation import ObjectCreation
from sims.outfits.outfit_generator import TunableOutfitGeneratorReference
from sims.sim_info_types import Age
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.math import MAX_UINT64
from sims4.tuning.geometric import TunableCurve
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableTuple, TunableEnumFlags, TunableEnumEntry, OptionalTunable, Tunable, TunableMapping, TunableThreshold, TunableList, TunableReference, TunableRange, TunableSimMinute, TunableSet, TunablePercent, HasTunableSingletonFactory, AutoFactoryInit, TunableVariant, TunableRegionDescription, TunablePackSafeReference
from sims4.tuning.tunable_base import GroupNames, ExportModes
from sims4.utils import classproperty
from singletons import DEFAULT
from statistics.base_statistic import StatisticChangeDirection
from statistics.commodity import RuntimeCommodity, CommodityTimePassageFixupType
from statistics.runtime_statistic import RuntimeStatistic
from traits.trait_type import TraitType
from tunable_multiplier import TunableMultiplier, TestedSum
from ui.ui_dialog import UiDialogResponse, UiDialogOkCancel, UiDialogOk, UiDialog, PhoneRingType
from ui.ui_dialog_generic import UiDialogTextInputOk, UiDialogTextInputOkCancel
from ui.ui_dialog_notification import UiDialogNotification, TunableUiDialogNotificationSnippet
from ui.ui_dialog_picker import TunablePickerDialogVariant, ObjectPickerTuningFlags
from ui.ui_dialog_reveal_sequence import UiDialogRevealSequence
from venues.venue_constants import NPCSummoningPurpose
import careers.career_base
import event_testing.tests
import interactions.utils.interaction_elements
import scheduler
import services
import sims4.localization
import sims4.resources
import sims4.tuning.tunable
import tunable_time
import ui.screen_slam
logger = sims4.log.Logger('CareerTuning', default_owner='tingyul')

class ActiveCareerType(enum.Int):
    NON_ACTIVE = 0
    ACTIVE = 1
    MULTI_SIM_ACTIVE = 2
    DYNAMIC_EVENTS = 3

def _get_career_notification_tunable_factory(**kwargs):
    return UiDialogNotification.TunableFactory(locked_args={'text_tokens': DEFAULT, 'icon': None, 'primary_icon_response': UiDialogResponse(text=None, ui_request=UiDialogResponse.UiDialogUiRequest.SHOW_CAREER_PANEL), 'secondary_icon': None}, **kwargs)

class CareerToneTuning(AutoFactoryInit, HasTunableSingletonFactory):
    FACTORY_TUNABLES = {'default_action_list': TunableList(description="""
            List of test to default action. Should any test pass, that will
            be set as the default action.
            """, tunable=TunableTuple(default_action_test=OptionalTunable(description="""
                    If enabled, test will be run on the sim. 
                    Otherwise, no test will be run and default_action tuned will
                    automatically be chosen. There should only be one item, 
                    which is also the default item in the list which has this 
                    disabled.
                    """, tunable=TunableTestSet(description="""
                        Test to run to figure out what the default away action 
                        should be.
                        """)), default_action=TunableReference(description="""
                    Default away action tone.
                    """, manager=services.get_instance_manager(sims4.resources.Types.AWAY_ACTION), class_restrictions=('AwayAction',)))), 'optional_actions': TunableSet(description="""
            Additional selectable away action tones.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.AWAY_ACTION), class_restrictions=('AwayAction',), pack_safe=True)), 'leave_work_early': TunableReference(description="""
            Sim Info interaction to end work early.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions='CareerLeaveWorkEarlyInteraction'), 'stay_late': OptionalTunable(description="""
            If enabled, a Sim Info interaction to extend the work session.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions='CareerStayLateInteraction'))}

    def get_default_action(self, sim_info):
        resolver = SingleSimResolver(sim_info)
        for default_action_info in self.default_action_list:
            default_test = default_action_info.default_action_test
            if default_test is None or default_test.run_tests(resolver):
                return default_action_info.default_action
        logger.error('Failed to find default action for career tone tuning.                       Did you forget to add a default action with no test at                       the end of the list?')

class Career(careers.career_base.CareerBase, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CAREER)):
    HOMEWORK_HELP_MAPPING = TunableMapping(description="""
        Determine how often and how much help a sim receives on their homework.
        """, key_type=TunableEnumEntry(description="""
            The age at which the homework help data applies.
            """, tunable_type=Age, default=Age.CHILD), value_type=TunableTuple(description="""
            The homework help data the defines the eligibility, chance
            and percent of homework completeness to apply when giving
            homework help.
            """, eligible_regions=TunableList(description="""
                Regions in which sims who attend school are
                eligible to get homework help. If none are tuned,
                all regions are valid.
                """, tunable=TunableRegionDescription(description="""
                    Regions in which children who attend school are
                    eligible to get homework help. If none are tuned,
                    all regions are valid.
                    """, pack_safe=True)), progress_percentage=TunablePercent(description="""
                The progress percentage that the homework is complete
                after the student has been given homework help.
                """, default=50), base_chance=TunablePercent(description="""
                The tunable chance that the sim receives homework help.
                """, default=50), homework_help_notification=TunableUiDialogNotificationSnippet(description="""
                The notification that will show at the end of the day if a sim
                receives homework help.
                """)))
    NUM_CAREERS_PER_DAY = sims4.tuning.tunable.Tunable(int, 2, description="""
                                 The number of careers that are randomly selected
                                 each day to populate career selection for the
                                 computer and phone.
                                 """)
    CAREER_TONE_INTERACTION = TunableReference(description="""
        The interaction that applies the tone away action.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    FIND_JOB_PHONE_INTERACTION = sims4.tuning.tunable.TunableReference(description="""
        Find job phone interaction. This will be pushed on a Sim when player
        presses the Look For Job button on the Sim's career panel.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    REVEAL_SEQUENCE_DIALOG = UiDialogRevealSequence.TunableFactory(description="""
        Display the before and after photos from gig history.
        """)
    INTERIOR_DECORATOR_CAREER = TunablePackSafeReference(description="""                
        A reference to the gig-career that provides the reveal moment photos.
        """, manager=services.get_instance_manager(sims4.resources.Types.CAREER))
    SWITCH_JOBS_DIALOG = UiDialogOkCancel.TunableFactory(description="""
         If a Sim already has a career and is joining a new one, this dialog
         asks the player to confirm that they want to quit the existing career.
         
         Params passed to Text:
         {0.SimFirstName} and the like - Sim switching jobs
         {1.String} - Job title of existing career
         {2.String} - Career name of existing career
         {3.String} - Company name of existing career
         {4.String} - Career name of new career
         """)
    SWITCH_MANY_JOBS_DIALOG = UiDialogOkCancel.TunableFactory(description="""
         If a Sim already has more than one career and is joining a new one, 
         this dialog asks the player to confirm that they want to quit the existing careers.
         
         Params passed to Text:
         {0.SimFirstName} and the like - Sim switching jobs
         {1.String} - Job title of existing career
         {2.String} - Career name of existing career
         {3.String} - Company name of existing career
         {4.String} - Career name of new career
         """)
    UNRETIRE_DIALOG = UiDialogOkCancel.TunableFactory(description="""
         If a Sim is retired and is joining a career, this dialog asks the
         player to confirm that they want to unretire and lose any retirement
         benefits.
         
         Params passed to Text:
         {0.SimFirstName} and the like - Sim switching jobs
         {1.String} - Job title of retired career
         {2.String} - Career name of retired career
         {3.String} - Career name of new career
         """)
    FIRST_TIME_ASSIGNMENT_DIALOG = UiDialogOkCancel.TunableFactory(description="""
         Dialog to offer an immediate assignment to a Sim on accepting a
         new job. 
         
         Params passed to Text:
         {0.SimFirstName} and the like - Sim switching jobs
         {1.String} - Line separated list of assignment names.
         """)
    FIRST_TIME_ASSIGNMENT_DIALOG_DELAY = sims4.tuning.tunable.TunableSimMinute(description="""
        The time in Sim Minutes between a Sim accepting
        a job and getting the first assignment pop-up
        """, default=3.0, minimum=0.0)
    FIRST_TIME_DEFERRED_ASSIGNMENT_ADDITIONAL_DELAY = sims4.tuning.tunable.TunableInterval(description="""
        A minimum and maximum time between which an additional delay will be
        randomly chosen. This delay will be added to the normal first time
        assignment delay. A different value will be chosen for each occurrence.
        """, tunable_type=sims4.tuning.tunable.TunableSimMinute, default_lower=120, default_upper=720, minimum=0)
    CAREER_PERFORMANCE_UPDATE_INTERVAL = sims4.tuning.tunable.TunableSimMinute(description="""
        In Sim minutes, how often during a work session the Sim's work
        performance is updated.
        """, default=30.0, minimum=0.0)
    SCHOLARSHIP_INFO_EVENT = TunableEnumEntry(description="""
        The event to register for when waiting for a Scholarship Info Sign to be shown.
        """, tunable_type=TestEvent, default=TestEvent.Invalid)
    WORK_SESSION_PERFORMANCE_CHANGE = TunableReference(description="""
        Used to track a sim's work performance change over a work session.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC))
    BUFFS_LEAVE_WORK = TunableSet(description="""
        The buffs that are applied when sim left work.
        """, tunable=TunableBuffReference(pack_safe=True))
    PART_TIME_CAREER_SHIFT_ICONS = TunableMapping(description="""
        Used to populate icons on the shifts dropdown on Career Selector
        """, key_name='shift_type', key_type=TunableEnumEntry(description='Shift Type.', tunable_type=CareerShiftType, default=CareerShiftType.ALL_DAY), value_name='icon', value_type=sims4.tuning.tunable.TunableResourceKey(None, resource_types=sims4.resources.CompoundTypes.IMAGE, description='The icon to be displayed.'), tuple_name='PartTimeShiftTuningTuple', export_modes=ExportModes.All)
    TEXT_INPUT_NEW_NAME = 'new_name'
    TEXT_INPUT_NEW_DESCRIPTION = 'new_description'
    REGISTER_CAREER_DIALOG_DATA = TunableTuple(register_career_dialog=TunableVariant(description="""
            The rename dialog to show when running this interaction.
            """, ok_dialog=UiDialogTextInputOk.TunableFactory(text_inputs=(TEXT_INPUT_NEW_NAME, TEXT_INPUT_NEW_DESCRIPTION)), ok_cancel_dialog=UiDialogTextInputOkCancel.TunableFactory(text_inputs=(TEXT_INPUT_NEW_NAME, TEXT_INPUT_NEW_DESCRIPTION))), register_career_rename_title=OptionalTunable(TunableLocalizedStringFactory(description="""
            If set, this localized string will be used as the interaction's 
            display name if the object has been previously renamed.
            """)))
    CUSTOM_CAREER_KNOWLEDGE_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        The notification to use when one Sim learns about another Sim's
        career. This is only used when the sim has a custom career. 
        Regular career's notification is found in the career track.
        """)
    CUSTOM_CAREER_REGISTER_LOOT = TunableReference(description="""
        Loot to give when sim registers for custom career. This is not tuned
        directly on interaction because the sim can leave custom career through
        code for various reasons. The join loot is applied through code to 
        standardize the flow.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))
    CUSTOM_CAREER_UNREGISTER_LOOT = TunableReference(description="""
        Loot to give when sim unregisters custom career. This is not tuned
        directly on interaction because the sim can leave custom career through
        code for various reasons. 
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))
    GIG_PICKER_LOCALIZATION_FORMAT = TunableLocalizedStringFactory(description="""
        String used to format the description in the gig picker.
        Currently has tokens for name, payout range, audition time, gig time
        and audition prep recommendation.
        """)
    GIG_PICKER_SKIPPED_AUDITION_LOCALIZATION_FORMAT = TunableLocalizedStringFactory(description="""
        String used to format the description in the gig picker if audition is 
        skipped. Currently has tokens for name, payout range, gig time and 
        audition prep recommendation.
        """)
    TRAIT_BASED_CAREER_LEVEL_ENTITLEMENTS = TunableList(description="""
        A list of mappings of traits to CareerLevel references. If a sim has
        a given trait, the associated CareerLevels will become available
        in the career selector.
        """, tunable=sims4.tuning.tunable.TunableTuple(trait=sims4.tuning.tunable.TunableReference(description="""
                Trait to test for on the Sim that makes the associated
                career levels available in the career selector.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), career_entitlements=sims4.tuning.tunable.TunableList(description="""
                The list of CareerLevels.
                """, tunable=sims4.tuning.tunable.TunableReference(description="""
                    A CareerLevel.
                    """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_LEVEL), pack_safe=True)), benefits_description=TunableLocalizedString(description="""
                A description of the benefits granted by the trait to be 
                displayed in the career selector.
                """)))
    INSTANCE_TUNABLES = {'career_category': TunableEnumEntry(description="""
            Category for career, this will be used for aspirations and other
            systems which should trigger for careers categories but not for
            others.
            """, tunable_type=CareerCategory, default=CareerCategory.Invalid, export_modes=ExportModes.All), 'career_panel_type': TunableEnumEntry(description="""
            Type of panel that UI should use for this career.
            """, tunable_type=CareerPanelType, default=CareerPanelType.NORMAL_CAREER, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'career_story_progression': CareerStoryProgressionParameters.TunableFactory(description="""
            Define how Story Progression handles this specific career.
            """), 'career_location': TunableCareerLocationVariant(description="""
            Define where Sims go to work.
            """, tuning_group=GroupNames.UI), 'start_track': sims4.tuning.tunable.TunableReference(description="""
            This is the career track that a Sim would start when joining
            this career for the first time. Career Tracks contain a series of
            levels you need to progress through to finish it. Career tracks can branch at the end
            of a track, to multiple different tracks which is tuned within
            the career track tuning.
            """, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK), export_modes=sims4.tuning.tunable_base.ExportModes.All), 'career_affordance': sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), description='SI to push to go to work.'), 'go_home_to_work_affordance': TunableReference(description="""
            Interaction pushed onto a Sim to go home and start work from there
            if they are not on their home lot.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), 'career_rabbit_hole': TunablePackSafeReference(description="""
            Rabbit hole to put sim in when they are at work.
            """, manager=services.get_instance_manager(sims4.resources.Types.RABBIT_HOLE), class_restrictions=('CareerRabbitHole',)), 'tested_affordances': TunableList(description="""
            A list of test sets to run to choose the affordance to go work. If 
            an affordance is found from this list, it will be pushed onto the 
            Sim.
            
            If no affordance is found from this list that pass the tests, 
            normal work affordance behavior will take over, running 
            'career_affordance' if at home or 'go_home_to_work_affordance' if 
            not at home.
            """, tunable=TunableTuple(tests=TunableTestSet(description="""
                    A set of tests that if passed will make this the affordance
                    that is run to send the Sim to work.
                    """), affordance=TunableReference(description="""
                    The career affordance for this test set. 
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)))), 'levels_lost_on_leave': sims4.tuning.tunable.Tunable(description="""
            When you leave this career for any reason you will immediately lose
            this many levels, for rejoining the career. i.e. if you quit your
            job at level 8, and then rejoined with this value set to 1, you
            would rejoin the career at level 7.
            """, tunable_type=int, default=1), 'days_to_level_loss': sims4.tuning.tunable.Tunable(description="""
            When you leave a career, we store off the level you would rejoin the
            career at. Every days_to_level_loss days you will lose another level.
            i.e. I quit my job at level 8. I get reduced \"level 7 right away
            because of levels_lost_on_leave. Then with days_to_level_loss set to
            3, in 3 days I would goto level 6, in 6 days level 5, etc...
            """, tunable_type=int, default=1), 'start_level_modifiers': TestedSum.TunableFactory(description="""
            A tunable list of test sets and associated values to apply to the
            starting level of this Sim.
            """), 'promotion_buff': OptionalTunable(description="""
            The buff to trigger when this Sim is promoted in this career.""", tunable=TunableBuffReference()), 'demotion_buff': OptionalTunable(description="""
            The buff to trigger when this Sim is demoted in this career.""", tunable=TunableBuffReference()), 'fired_buff': OptionalTunable(description="""
            The buff to trigger when this Sim is fired from this career.""", tunable=TunableBuffReference()), 'early_promotion_modifiers': TunableMultiplier.TunableFactory(description="""
            A tunable list of test sets and associated multipliers to apply to 
            the moment of promotion. A resulting modifier multiplier of 0.10 means that promotion 
            could happen up to 10% earlier. A value less than 0 has no effect.
            """), 'early_promotion_chance': TunableMultiplier.TunableFactory(description="""
            A tunable list of test sets and associated multipliers to apply to the percentage chance, 
            should the early promotion modifier deem that early promotion is possible,
            that a Sim is in fact given a promotion. A resolved value of 0.10 will result in a 10%
            chance.
            """), 'demotion_chance_modifiers': TunableMultiplier.TunableFactory(description="""
            A tunable list of test sets and associated multipliers to apply to 
            the moment of a Sim's demotion, to provide the chance that Sim will get demoted. A resultant
            modifier value of 0.50 means at the point of work end where performance would require demotion,
            the Sim would have a 50% chance of being demoted. Any resultant value over 1 will result in demotion.
            """), 'block_promotion_tests': TunableTestSet(description="""
            A set of tests that if passed will block career promotions. Resolver is a SingleSimResolver 
            specific to the sim in the career. Promotions are evaluated EOD, if a sim should be promoted 
            but is blocked, then they will be promoted on next EOD after they are no longer blocked.
            """), 'scholarship_info_loot': OptionalTunable(description="""
            If enabled, this loot will run at the beginning of the career si.
            """, tunable=TunablePackSafeReference(description="""
                Loot to trigger at the beginning of the career
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True)), 'career_messages': TunableTuple(join_career_notification=OptionalTunable(description="""
                If tuned, we will show a message when a sim joins this career.
                If not tuned, no message will be shown.
                """, tunable=_get_career_notification_tunable_factory(description="""
                    Message when a Sim joins a new career.
                    """), enabled_by_default=True), quit_career_notification=_get_career_notification_tunable_factory(description="""
                Message when a Sim quits a career.
                """), lay_off_career_notification=_get_career_notification_tunable_factory(description="""
                Message when a Sim is laid off from a career.
                """), fire_career_notification=_get_career_notification_tunable_factory(description="""
                Message when a Sim is fired from a career.
                """), promote_career_notification=_get_career_notification_tunable_factory(description="""
                Message when a Sim is promoted in their career.
                """), promote_career_rewardless_notification=_get_career_notification_tunable_factory(description="""
                Message when a Sim is promoted in their career and there are no
                promotion rewards, either because there are none tuned or Sim
                was demoted from this level in the past and so shouldn't get
                rewards again.
                """), demote_career_notification=_get_career_notification_tunable_factory(description="""
                Message when a Sim is demoted in their career.
                """), career_daily_start_notification=_get_career_notification_tunable_factory(description="""
                Message on notification when sim starts his work day
                """), career_daily_end_notification=TunableTestedVariant(description="""
                Message on notification when sim ends his work day
                """, tunable_type=_get_career_notification_tunable_factory(), locked_args={'no_notification': None}), career_event_confirmation_dialog=UiDialogOkCancel.TunableFactory(description="""
                 At the beginning of a work day, if the career has available events and
                 a single Sim is eligible to do an event (or the career only supports single sim events),
                 this dialog is shown. If player accepts, the Sim is sent to the career
                 event (e.g. hospital, police station, etc.). If player declines, the Sim 
                 goes to rabbit hole to work.
                 
                 Params passed to Text:
                 {0.SimFirstName} and the like - Sim in career
                 {1.String} - Job title
                 {2.String} - Career name
                 {3.String} - Company name
                 """), career_event_multi_sim_confirmation_dialog=OptionalTunable(description="""
                Sim picker dialog for multi sim active careers
                Multi sim active careers should have this enabled.
                """, tunable=UiDialogOkCancel.TunableFactory(description="""
                     At the beginning of a work day, if the career has available events and
                     multiple Sims are eligible to do an event, (in a career that supports multi
                     sim events), this dialog is shown. If player accepts, a picker will allow
                     the player to choose which sims to follow to the career event (e.g. 
                     hospital, police station, etc.). Any sim not chosen goes rabbitholes
                     to work.
                     
                     Params passed to Text:
                     {0.SimFirstName} and the like - Sim in career
                     {1.String} - Job title
                     {2.String} - Career name
                     {3.String} - Company name
                     """)), career_event_multi_sim_picker_dialog=OptionalTunable(description="""
                Sim picker dialog for multi sim active careers
                Multi sim active careers should have this enabled.
                """, tunable=TunablePickerDialogVariant(description="""
                    sim picker dialog for multi sim career events.
                    """, available_picker_flags=ObjectPickerTuningFlags.SIM)), career_time_off_messages=TunableMapping(description="""
                Mapping of time off reason to the messages displayed for that reason
                """, key_type=TunableEnumEntry(career_ops.CareerTimeOffReason, career_ops.CareerTimeOffReason.NO_TIME_OFF), value_type=TunableTuple(text=TunableLocalizedStringFactory(description="""
                        Localization String for the text displayed on the panel when
                        taking time off for the specified reason.
                        
                        First token: sim info
                        Second token: PTO days remaining.
                        """, allow_none=True), tooltip=TunableLocalizedStringFactory(description="""
                        Localization String for the tooltip displayed when
                        taking time off for the specified reason
                        
                        First token: sim info
                        Second token: PTO days remaining.
                        """, allow_none=True), day_end_notification=OptionalTunable(description="""
                        If enabled, the notification that will be sent when the
                        Sim ends his day of PTO.
                        """, tunable=TunableTestedVariant(description="""
                            Message on notification when sim ends his day of PTO
                            """, tunable_type=_get_career_notification_tunable_factory())))), career_early_warning_notification=_get_career_notification_tunable_factory(description="""
                Message warning the Sim will need to leave for work soon.
                """), career_early_warning_time=Tunable(description="""
                How many hours before a the Sim needs to go to work to show
                the Career Early Warning Notification. If this is <= 0, the
                notification will not be shown.
                """, tunable_type=float, default=1), career_early_warning_alarm=OptionalTunable(description="""
                If enabled, provides options to the player to go to work,
                work from home, or take pto. 
                
                {0.SimFirstName} Sim in career
                {1.String} - Career level title
                {2.String} - Career name
                {3.String} - Company name
                """, tunable=TunableTuple(dialog=UiDialog.TunableFactory(description="""
                        Dialog that's shown. Okay is confirming leaving the
                        situation, cancel is to miss work and stay in the
                        situation.
                        """, locked_args={'phone_ring_type': PhoneRingType.ALARM}), go_to_work_text=sims4.localization.TunableLocalizedStringFactory(description="""
                        Button text for choosing to go to work.
                        """), work_from_home_text=sims4.localization.TunableLocalizedStringFactory(description="""
                        If the Sim has career assignments to offer, a button with
                        this text will show up.
                        """), take_pto_text=sims4.localization.TunableLocalizedStringFactory(description="""
                        If the Sim has enough PTO, a button with this text will
                        show up.
                        """), call_in_sick_text=sims4.localization.TunableLocalizedStringFactory(description="""
                        If the Sim does not have enough PTO, a button with this
                        text will show up.
                        """)), enabled_by_default=True), career_missing_work=OptionalTunable(description="""
                If enabled, being late for work will trigger the missing work flow
                """, tunable=TunableTuple(description="""
                    Tuning for triggering the missing work flow.
                    """, dialog=UiDialogOk.TunableFactory(description="""
                        The dialog that will be triggered when the sim misses work.
                        """), affordance=sims4.tuning.tunable.TunableReference(description="""
                        The affordance that is pushed onto the sim when the modal
                        dialog completes.
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), loot=sims4.tuning.tunable.TunableList(description="""
                        Loots that are applied when the modal dialog completes.
                        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))), enabled_by_default=True), career_performance_warning=TunableTuple(description="""
                Tuning for triggering the career performance warning flow.
                """, dialog=UiDialogOk.TunableFactory(description="""
                    The dialog that will be triggered when when the sim falls
                    below their performance threshold.
                    """), threshold=TunableThreshold(description="""
                    The threshold that the performance stat value will be
                    compared to.  If the threshold returns true then the
                    performance warning notification will be triggered.
                    
                    """), affordance=sims4.tuning.tunable.TunableReference(description="""
                    The affordance that is pushed onto the sim when the accepts
                    the modal dialog.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))), pto_gained_text=sims4.localization.TunableLocalizedStringFactory(description="""
                Text passed to daily end notifications when additional day of 
                PTO is earned.
                        
                First token: sim info
                """, allow_none=True), overmax_rewardless_notification=_get_career_notification_tunable_factory(description="""
                The notification to display when a Sim reaches an overmax level.
                The following tokens are provided:
                 * 0: The Sim owner of the career
                 * 1: The level name (e.g. Chef)
                 * 2: The career name (e.g. Culinary)
                 * 3: The company name (e.g. Maids United)
                 * 4: The overmax level
                 * 5: The new salary
                 * 6: The salary increase
                """), overmax_notification=_get_career_notification_tunable_factory(description="""
                The notification to display when a Sim reaches an overmax level.
                The following tokens are provided:
                 * 0: The Sim owner of the career
                 * 1: The level name (e.g. Chef)
                 * 2: The career name (e.g. Culinary)
                 * 3: The company name (e.g. Maids United)
                 * 4: The overmax level
                 * 5: The new salary
                 * 6: The salary increase
                 * 7: The rewards, in the form of a string
                """), situation_leave_confirmation=TunableTuple(description="""
                If a playable Sim is in a situation with a job with Confirm
                Leave Situation For Work set, this dialog will be shown to the
                player with the options of leaving the situation for work,
                staying in situation and let Sim miss work, or stay in
                situation and Sim take PTO.
                
                {0.SimFirstName} and the like - Sim in career
                {1.String} - Job title
                {2.String} - Career name
                {3.String} - Company name
                """, dialog=UiDialogOkCancel.TunableFactory(description="""
                    Dialog that's shown. Okay is confirming leaving the situation,
                    cancel is to miss work and stay in the situation.
                    """), take_pto_button_text=sims4.localization.TunableLocalizedStringFactory(description="""
                    If the Sim has enough PTO, a button with this text will show up.
                    """)), career_event_end_warning=OptionalTunable(description="""
                If enabled, a notification will be displayed if time left is 
                more than time tuned. 
                If disabled, no notification will be displayed.
                """, tunable=TunableTuple(description="""
                    Tuning for a notification warning the player that their Sim's
                    active career event is about to end.
                    """, notification=_get_career_notification_tunable_factory(description="""
                        Notification warning work day is going to end.
    
                         Params passed to Text:
                         {0.SimFirstName} and the like - Sim in career
                         {1.String} - Job title
                         {2.String} - Career name
                         {3.String} - Company name
                        """), time=TunableSimMinute(description="""
                        How many Sim minutes prior to the end to show notification.
                        """, default=60, minimum=0))), career_assignment_summary_notification=TunableTestedVariant(description="""
                Message on notification when day starts after having assignment(s).
                """, tunable_type=_get_career_notification_tunable_factory(), locked_args={'no_notification': None}), switch_jobs_dialog_override=OptionalTunable(description="""
                If enabled, this message will override the default message when changing careers
                """, tunable=UiDialogOkCancel.TunableFactory(description="""
                     If a Sim already has a career and is joining a new one, this dialog
                     asks the player to confirm that they want to quit the existing career.
                     
                     Params passed to Text:
                     {0.SimFirstName} and the like - Sim switching jobs
                     {1.String} - Job title of existing career
                     {2.String} - Career name of existing career
                     {3.String} - Company name of existing career
                     {4.String} - Career name of new career
                     """)), tuning_group=GroupNames.UI), 'can_be_fired': Tunable(description="""
            Whether or not the Sim can be fired from this career.  For example,
            children cannot be fired from school.
            """, tunable_type=bool, default=True), 'quittable_data': OptionalTunable(description="""
            Whether or not Sims can quit this career.
            e.g.: Children/Teens cannot quit School.
            
            If the career is quittable, specify tuning directly related to
            quitting, e.g. the confirmation dialog.
            """, tunable=TunableTuple(tested_quit_dialog=OptionalTunable(description="""
                    If enabled and the tuned tests pass, instead of showing the default
                    quit dialog the tested quit dialog will be displayed.
                    
                    Example: If a Sim has a scholarship (EP8) that depends on
                    staying in the career, a tested quit dialog can be tuned to
                    include a warning in its dialog text.
                    """, tunable=TunableList(description="""
                        A tunable list of dialog-test pairs. The first test-dependent-quit-dialog to pass will have its 
                        corresponding dialog used. If none pass, then the default quit-dialog will show.
                        """, tunable=TunableTuple(description="""
                            A tuple containing a quit dialog and the test set that must pass to use
                            specified dialog. 
                            """, quit_dialog=UiDialogOkCancel.TunableFactory(description="""
                                This dialog asks the player to confirm that they want to
                                quit.
                                """), test_set=event_testing.tests.TunableTestSet(description="""
                                If the tests pass, the test-dependent-quit-dialog will
                                show.
                                """)))), quit_dialog=UiDialogOkCancel.TunableFactory(description="""
                    This dialog asks the player to confirm that they want to
                    quit.
                    """)), enabled_by_default=True, enabled_name='Can_Quit', disabled_name='Cannot_Quit'), 'career_availablity_tests': event_testing.tests.TunableTestSet(description="""
            When a Sim calls to join a Career, this test set determines if a 
            particular career can be available to that Sim at all. This test
            set determines if a Career is visible in the Career Panel.
            """), 'career_selectable_tests': event_testing.tests.TunableTestSetWithTooltip(description="""
            Test set that determines if a career that is available to a Sim
            is valid or not. This test set determines if a Career is selectable
            in the Career Panel.
            """), 'show_career_in_join_career_picker': Tunable(description="""
            If checked, this career will be visible in the join career picker
            window. If not checked, it will not be.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.UI), 'initial_pto': sims4.tuning.tunable.Tunable(description="""
            Initial amount of PTO earned when joining the career
            """, tunable_type=float, default=0), 'disable_pto': Tunable(description="""
            If checked, will disable PTO references in the UI. This option is
            incompatible with setting any pto tuning in the carrer or career 
            levels to non-default values.
            """, default=False, tunable_type=bool, tuning_group=GroupNames.UI), 'initial_delay': TunableSimMinute(description="""
            The amount of time a Sim is exempt from going to work after being
            hired. Their first work day will be at least this much into the
            future.
            """, default=480.0, minimum=0.0), 'active_career_type': TunableEnumEntry(description="""
            Whether this career is an active career type. Active careers appear
            in a separate tab in the Join Career dialog, and multi-sim active 
            careers will have behavior that allows multiple sims to travel to 
            the same career.
            
            Active careers expect career_events to be non-empty at runtime. If
            all events are culled (e.g., all events come from an unavailable
            pack), then the career is considered non-active. If career events are
            started outside the career system leaving career_events empty, then
            the career type should indicate that via the DYNAMIC_EVENTS type.
            """, tunable_type=ActiveCareerType, default=ActiveCareerType.NON_ACTIVE), 'allow_active_offlot': Tunable(description="""
            If checked, will allow travelling to active career even if sim
            is off lot.
            """, default=False, tunable_type=bool), 'career_events': TunableList(description="""
             A list of available career events.
             """, tunable=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER_EVENT), pack_safe=True)), 'career_event_decline_option': TunableEnumEntry(description="""
             Select what will happen if the player chooses to decline the career event
             confirmation dialog.
             """, tunable_type=CareerEventDeclineOptions, default=CareerEventDeclineOptions.CAREER_RABBITHOLE), 'hire_agent_interaction': OptionalTunable(tunable=TunableReference(description="""
                The interaction to push a sim to hire an agent.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), tuning_group=GroupNames.GIG, export_modes=(ExportModes.ClientBinary,)), 'find_audition_interaction': OptionalTunable(tunable=TunableReference(description="""
                The interaction to push a sim to look for an audition.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), tuning_group=GroupNames.GIG, export_modes=(ExportModes.ClientBinary,)), 'cancel_audition_interaction': OptionalTunable(tunable=TunableReference(description="""
                The interaction to push on a sim who cancels an audition.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), tuning_group=GroupNames.GIG, export_modes=(ExportModes.ClientBinary,)), 'cancel_gig_interaction': OptionalTunable(tunable=TunableReference(description="""
                The interaction to push on a sim to cancel a gig.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), tuning_group=GroupNames.GIG, export_modes=(ExportModes.ClientBinary,)), 'call_costar_interaction': OptionalTunable(tunable=TunableReference(description="""
                The interaction to push a sim to call up their costars. This is added
                for gigs.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), tuning_group=GroupNames.GIG, export_modes=(ExportModes.ClientBinary,)), 'invite_over': OptionalTunable(description="""
            Tuning that provides a tunable chance for the Sim in this career
            inviting over someone at the end of the work/school day. For
            example, a child Sim can invite over a classmate after school,
            or an adult can invite over a co-worker after their shift ends.
            
            Invite overs will only occur if the player is on the home lot.
            """, tunable=TunableTuple(chance=SuccessChance.TunableFactory(description="""
                    Chance of inviting over a Sim after work/school.
                    """), confirmation_dialog=UiDialogOkCancel.TunableFactory(description="""
                    Dialog offered to player to confirm inviting over someone.
    
                    Localization Tokens:
                    0: Sim in career.
                    1: Sim being invited over.
                    """), sim_filter=TunableReference(description="""
                    Sim filter specifying who to invite over.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',)), purpose=TunableEnumEntry(description="""
                    The purpose for the invite over. This will determine the
                    behavior of the invited over Sim, as tuned in Venue -> Npc
                    Summoning Behavior.
                    """, tunable_type=NPCSummoningPurpose, default=NPCSummoningPurpose.DEFAULT))), 'available_for_club_criteria': Tunable(description="""
            If enabled, this career type will be available for selection when
            creating Club Criteria. If disabled, it will not be available.
            """, tunable_type=bool, default=False), 'has_coworkers': Tunable(description="""
            If checked, other Sims in this career are considered coworkers. If
            unchecked, they are not.
            
            e.g.
             * Sims in High School might should not be considered coworkers.
            """, tunable_type=bool, default=True), 'display_career_info': Tunable(description="""
            If checked, the full set of career messages are displayed for this
            career. This includes notifications when the career is joined as
            well as performance evaluation results.
            
            If unchecked, those two sets of data are not made visible to the
            player, e.g. for school career.
            """, tunable_type=bool, default=True), 'is_school_career': Tunable(description="""
            If checked, the career will test into special behavior and treated
            as school for children or teens.
            
            If unchecked, this is a professional career.
            
            Used to branch behavior at the end of the day for re-setting the career
            performance statistics for childreen/teens so they may receive
            homework help.
            """, tunable_type=bool, default=False), 'aspirations_to_activate': TunableList(description="""
            A list of aspirations we want to activate while the Sim is in this
            career. This saves from having to track them when the Sim is not in
            the career.
            
            Note: You don't need to tune Aspirations that the Career Level
            references directly. But if those aspirations rely on others, then
            they need to be tuned here.
            """, tunable=sims4.tuning.tunable.TunableReference(description="""
                A Career Aspiration that we want to activate when the Sim is in
                this career.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions='AspirationCareer'), unique_entries=True), 'show_ideal_mood': Tunable(description="""
            If checked, displays the current career track's ideal mood in the UI.
            Does not change whether the ideal mood affects the career performance.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'is_visible_career': Tunable(description="""
            If checked, this will be considered a professional career.  If 
            unchecked, any career tests that check for a visible, 
            professional career will not take this career into account.  In 
            addition, any unchecked career will not be affected by any Career 
            Loot Ops (because it is invisible).
            """, tunable_type=bool, default=True), 'early_work_loot': OptionalTunable(description="""
            If enabled, this loot will be applied to the Sim prior to going to
            work.
            """, tunable=TunablePackSafeReference(description="""
                Loot to apply to the Sim prior to going to work.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True)), 'preferred_region': OptionalTunable(description="""
            If enabled, allows tuning a Region that will prefer this Career. 
            Currently, that means the Career will be at the top of the Career 
            Panel while in this Region and at the bottom when not.
            """, tunable=TunableRegionDescription(description="""
                The Region that should prefer this Career.
                """), disabled_name='no_preferred_region', enabled_name='preferred_region', disabled_value=0, tuning_group=GroupNames.UI), 'reputation_stat': OptionalTunable(description="""
            If enabled, creates statistic used to track professional reputation for this career.
            """, tunable=sims4.tuning.tunable.TunableReference(description="""
                Statistic used to track professional reputation for this career.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), export_modes=sims4.tuning.tunable_base.ExportModes.All), 'build_buy_info': OptionalTunable(description="""
            If enabled, allows tuning data that will be used in the Gig Info panel
            in build buy. Currently, this is only used for the Decorator Gig when
            the player is on the client's lot.
            """, tunable=TunableTuple(description="""
                A collection of data used for the Gig Info panel in Build Buy.
                """, help_text=TunableLocalizedString(description="""
                   This is the text shown when the player hovers over the question
                   mark icon in the header.
                   """), payout_label=TunableLocalizedString(description="""
                    The payout label in the panel. Right now, this will always be
                    the label above the payout for the current Decorator Gig.
                    """), budget_label=TunableLocalizedString(description="""
                    The budget label in the panel. Right now, this will
                    always be the label above the client's budget.
                    """), over_budget_label=TunableLocalizedString(description="""
                    The budget label in the panel if the player goes over budget.
                    """), wallet_tooltip_budget_label=TunableLocalizedString(description="""
                    The budget label in the Simoleon Wallet tooltip.
                    """), wallet_tooltip_over_budget_label=TunableLocalizedString(description="""
                    The budget label in the Simoleon Wallet Tooltip if the player
                    goes over budget.
                    """), export_class_name='CareerBuildBuyInfo'), tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'current_gig_limit': TunableRange(description="""
            The maximum number of concurrent, active gigs that this career allows for
            each Sim.
            """, tunable_type=int, default=1, minimum=0), 'career_display_name_override': OptionalTunable(description="""
            If enabled, this will override the Career name in the Career Panel in the 
            UI.  This should be used for Careers that allow multiple active gigs, as 
            each gig will be appear as its own \"career\" in the Career Panel.  This will 
            use a number token.
            Ex: Quest #{0.Number}
            """, tunable=TunableLocalizedStringFactory(description="""
                The text we want to use to override the title bar in for this career
                in the Career Panel.
                """), tuning_group=GroupNames.UI), 'icon_override_picker_interaction': OptionalTunable(description="""
            Interaction that shows Career Icon override picker. 
            """, tunable=TunableReference(description="""
                Player can choose an icon override for this career.
                The chosen icon will show as a secondary icon in TNS
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), tuning_group=GroupNames.UI), 'whim_set': OptionalTunable(description="""
            If enabled, this career will offer a whim set to any sim
            that is in this career.
            """, tunable=TunableReference(description="""
                A whim set that is active when this career is active.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('ObjectivelessWhimSet',))), 'remove_on_death': Tunable(description="""
            If checked, sims will be automatically removed from this career when they die.
            """, tunable_type=bool, default=True), 'work_from_home_description': OptionalTunable(description="""
            If enabled, this will provide a description for the work from home
            """, tunable=TunableLocalizedString(description="""
                The description for the work from home.
                """), tuning_group=GroupNames.UI), 'enable_infants_tray_button': Tunable(description="""
            If checked, this career will be enabled in the infants tray button.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI)}
    _days_worked_statistic_type = None
    _active_days_worked_statistic_type = None

    @classmethod
    def _verify_tuning_callback(cls):
        if cls.disable_pto:
            if cls.initial_pto > 0:
                logger.error('Career: {} has disable PTO set but has initial PTO', cls)
            for career_level in cls.start_track.career_levels:
                if career_level.pto_per_day != 0:
                    logger.error('Career: {} has disable PTO set but has nonzero PTO gain in career level {} (zero indexed)', cls, career_level.level)
        if cls.available_for_club_criteria:
            start_track = cls.start_track
            if start_track.career_name._string_id == start_track.career_name_gender_neutral.hash:
                logger.error('Career {} has the same string tuned for its display name and its gender-neutral display name. These must be different strings for localization.', start_track, owner='BadTuning')
        for reason in career_ops.CareerTimeOffReason:
            if reason == career_ops.CareerTimeOffReason.NO_TIME_OFF:
                continue
            if reason not in cls.career_messages.career_time_off_messages:
                logger.error('Career: {} is missing career.career time off messages for reason: {}', cls, reason)
        if cls.is_multi_sim_active:
            if cls.career_messages.career_event_multi_sim_confirmation_dialog is None:
                logger.error('Multi sim active career {} has no career_messages.career_event_multi_sim_confirmation_dialog tuned', cls)
            if cls.career_messages.career_event_multi_sim_picker_dialog is None:
                logger.error('Multi sim active career {} has no career_messages.career_event_multi_sim_picker_dialog tuned', cls)

    @classmethod
    def _tuning_loaded_callback(cls):
        cls._create_runtime_commodities()
        cls._propagate_track_and_level_data()

    @classmethod
    def _create_runtime_commodities(cls):
        temp_commodity = RuntimeCommodity.generate(cls.__name__)
        temp_commodity.decay_rate = 0
        temp_commodity.convergence_value = 0
        temp_commodity.remove_on_convergence = False
        temp_commodity.visible = False
        temp_commodity.max_value_tuning = 99
        temp_commodity.min_value_tuning = 0
        temp_commodity.initial_value = cls.initial_pto
        temp_commodity.add_if_not_in_tracker = True
        temp_commodity._time_passage_fixup_type = CommodityTimePassageFixupType.FIXUP_USING_TIME_ELAPSED
        cls._pto_commodity = temp_commodity
        if cls._days_worked_statistic_type is None:
            cls._days_worked_statistic_type = RuntimeStatistic.generate(cls.__name__ + '_DaysWorked')
            cls._active_days_worked_statistic_type = RuntimeStatistic.generate(cls.__name__ + '_ActiveDaysWorked')
            cls.max_value_tuning = MAX_UINT64

    @classmethod
    def _propagate_track_and_level_data(cls):
        tracks = []
        tracks.append((cls.start_track, 1))
        while tracks:
            (track, starting_user_level) = tracks.pop()
            for (index, career_level) in enumerate(track.career_levels):
                if career_level.track is not None:
                    logger.assert_log('Invalid tuning. {} is in multiple career tracks: {}, {}', career_level.__name__, career_level.track.__name__, cls.__name__)
                career_level.career = cls
                career_level.track = track
                career_level.level = index
                career_level.user_level = index + starting_user_level
            branch_user_level = len(track.career_levels) + starting_user_level
            for branch in track.branches:
                if branch.parent_track is not None:
                    logger.error('Invalid tuning. {} has multiple parent tracks: {}, {}', branch.__name__, branch.parent_track.__name__, track.__name__)
                branch.parent_track = track
                tracks.append((branch, branch_user_level))

    @classmethod
    @cached
    def get_max_user_level(cls):
        max_user_level = 0
        stack = [(cls.start_track, 0)]
        while stack:
            (track, level) = stack.pop()
            level += len(track.career_levels)
            if track.branches:
                for branch in track.branches:
                    stack.append((branch, level))
            else:
                max_user_level = max(max_user_level, level)
        return max_user_level

    @classproperty
    def allow_multiple_careers(cls):
        return False

    @classproperty
    def pto_commodity(cls):
        return cls._pto_commodity

    @classproperty
    def can_quit(cls):
        return cls.quittable_data is not None

    @classproperty
    def is_active(cls):
        return cls.active_career_type != ActiveCareerType.NON_ACTIVE and (bool(cls.career_events) or cls.active_career_type == ActiveCareerType.DYNAMIC_EVENTS)

    @classproperty
    def is_multi_sim_active(cls):
        return cls.active_career_type == ActiveCareerType.MULTI_SIM_ACTIVE and bool(cls.career_events)

    @staticmethod
    def _append_career_info_pb(msg, sim_info, career, current_track, new_level, benefit_description=None, selectable=True, not_selectable_tooltip=None):
        if current_track is not None:
            career_track = current_track
        elif career.start_track is not None:
            career_track = career.start_track
        else:
            logger.error('Career {} is unjoinable because it is missing Start Track tuning.', career)
            return
        if new_level < 0 or new_level >= len(career_track.career_levels):
            logger.error('Career {} has an invalid index for career level: new_level={}.', career, new_level)
            return
        career_level = career_track.career_levels[new_level]
        career_info_msg = msg.career_choices.add()
        career_info_msg.uid = career.guid64
        career_info_msg.career_track = career_track.guid64
        career_info_msg.career_level = new_level
        career_info_msg.is_active = career.is_active
        if benefit_description is not None:
            career_info_msg.benefit_description = benefit_description
        if not selectable:
            if not_selectable_tooltip is not None:
                career_info_msg.not_selectable_tooltip = not_selectable_tooltip
        career_info_msg.is_selectable = selectable
        career_info_msg.hourly_pay = career.get_hourly_pay(sim_info=sim_info, career_track=career_track, career_level=career_level.level, overmax_level=0)
        work_schedule = get_career_schedule_for_level(career_level)
        if work_schedule is not None:
            work_schedule.populate_scheduler_msg(career_info_msg.work_schedule)
        if career.work_from_home_description is not None:
            career_info_msg.work_from_home_description = career.work_from_home_description

    @staticmethod
    def get_join_career_pb(sim_info, num_careers_to_show=0, default_career_selection_data=None):
        msg = protocolbuffers.Sims_pb2.CareerSelectionUI()
        msg.sim_id = sim_info.sim_id
        msg.is_branch_select = False
        msg.reason = career_ops.CareerOps.JOIN_CAREER
        current_shift = CareerShiftType.ALL_DAY
        for sim_career_id in sim_info.career_tracker.careers:
            sim_career = sim_info.career_tracker.get_career_by_uid(sim_career_id)
            if sim_career.schedule_shift_type != CareerShiftType.ALL_DAY:
                current_shift = sim_career.schedule_shift_type
                break
        msg.current_shift = current_shift
        if default_career_selection_data is not None:
            msg.default_career_select_uid = default_career_selection_data.default_career_select
            msg.career_selector_type = default_career_selection_data.career_selector_type
        all_possible_careers = services.get_career_service().get_shuffled_career_list()
        career_tracks_added = []
        career_tracks_to_skip = []
        for entitlement in Career.TRAIT_BASED_CAREER_LEVEL_ENTITLEMENTS:
            if sim_info.trait_tracker.has_trait(entitlement.trait):
                for career_level in entitlement.career_entitlements:
                    test_result = career_level.career.is_career_available(sim_info=sim_info, from_join=True)
                    if test_result and sim_info.career_tracker.get_career_by_uid(career_level.career.guid64) is None and career_level.track not in career_tracks_added:
                        selectable_test_result = career_level.career.is_career_selectable(sim_info=sim_info)
                        not_selectable_tooltip = None
                        if not selectable_test_result.result:
                            if selectable_test_result.tooltip is not None:
                                not_selectable_tooltip = selectable_test_result.tooltip()
                        Career._append_career_info_pb(msg, sim_info, career_level.career, career_level.track, career_level.level, benefit_description=entitlement.benefits_description, selectable=selectable_test_result.result, not_selectable_tooltip=not_selectable_tooltip)
                        career_tracks_added.append(career_level.track)
                    parent_track = career_level.track.parent_track
                    if parent_track is not None:
                        all_child_branches_available = True
                        for child in parent_track.branches:
                            if child not in career_tracks_added:
                                all_child_branches_available = False
                                break
                        if all_child_branches_available:
                            career_tracks_to_skip.append(parent_track)
        for career_tuning in all_possible_careers:
            if 0 < num_careers_to_show <= len(career_tracks_added):
                break
            if not career_tuning.show_career_in_join_career_picker:
                continue
            test_result = career_tuning.is_career_available(sim_info=sim_info, from_join=True)
            if test_result and sim_info.career_tracker.get_career_by_uid(career_tuning.guid64) is None:
                for (new_level, _, current_track) in career_tuning.get_career_entry_level(career_history=sim_info.career_tracker.career_history, resolver=SingleSimResolver(sim_info)):
                    if current_track in career_tracks_to_skip:
                        continue
                    selectable_test_result = career_tuning.is_career_selectable(sim_info=sim_info)
                    if current_track not in career_tracks_added:
                        not_selectable_tooltip = None
                        if not selectable_test_result.result:
                            if selectable_test_result.tooltip is not None:
                                not_selectable_tooltip = selectable_test_result.tooltip()
                        Career._append_career_info_pb(msg, sim_info, career_tuning, current_track, new_level, selectable=selectable_test_result.result, not_selectable_tooltip=not_selectable_tooltip)
        return msg

    @staticmethod
    def get_quit_career_pb(sim_info):
        msg = protocolbuffers.Sims_pb2.CareerSelectionUI()
        msg.sim_id = sim_info.sim_id
        msg.is_branch_select = False
        msg.reason = career_ops.CareerOps.QUIT_CAREER
        for career_instance in sim_info.careers.values():
            if not career_instance.show_career_in_join_career_picker:
                continue
            career_info_msg = msg.career_choices.add()
            career_info_msg.uid = career_instance.guid64
            career_info_msg.career_track = career_instance.current_track_tuning.guid64
            career_info_msg.career_level = career_instance.level
            career_info_msg.company = career_instance.get_company_name()
            career_info_msg.conflicted_schedule = False
            career_level = career_instance.current_track_tuning.career_levels[career_instance.level]
            work_schedule = get_career_schedule_for_level(career_level)
            if work_schedule is not None:
                work_schedule.populate_scheduler_msg(career_info_msg.work_schedule, career_instance.schedule_shift_type)
        return msg

    @staticmethod
    def get_select_career_track_pb(sim_info, career, career_branches):
        msg = protocolbuffers.Sims_pb2.CareerSelectionUI()
        msg.sim_id = sim_info.sim_id
        msg.is_branch_select = True
        for career_track in career_branches:
            career_info_msg = msg.career_choices.add()
            career_info_msg.uid = career.guid64
            career_info_msg.career_track = career_track.guid64
            career_info_msg.career_level = 0
            career_info_msg.company = career.get_company_name()
            work_schedule = get_career_schedule_for_level(career_track.career_levels[0])
            career_info_msg.hourly_pay = career.get_hourly_pay(sim_info=sim_info, career_track=career_track, career_level=0, overmax_level=0)
            career_level = career_track.career_levels[0]
            work_schedule = get_career_schedule_for_level(career_level)
            if work_schedule is not None:
                work_schedule.populate_scheduler_msg(career_info_msg.work_schedule)
        return msg

class TunableCareerTrack(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK)):
    INSTANCE_TUNABLES = {'career_name': sims4.localization.TunableLocalizedStringFactory(description="""
            The name of this Career Track
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'career_name_gender_neutral': sims4.localization.TunableLocalizedString(description="""
            The gender neutral name for this Career. This string is not provided
            any tokens, and thus can't rely on context to properly form
            masculine and feminine forms.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'career_description': sims4.localization.TunableLocalizedString(description='A description for this Career Track', allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'icon': sims4.tuning.tunable.TunableResourceKey(None, resource_types=sims4.resources.CompoundTypes.IMAGE, description='Icon to be displayed for this Career Track', export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'icon_high_res': sims4.tuning.tunable.TunableResourceKey(None, resource_types=sims4.resources.CompoundTypes.IMAGE, description='Icon to be displayed for screen slams from this career track', export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'image': sims4.tuning.tunable.TunableResourceKey(None, resource_types=sims4.resources.CompoundTypes.IMAGE, description='Pre-rendered image to show in the branching select UI.', export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'display_overmax_instead_of_career_levels': Tunable(description="""
            If checked, we will display overmax levels to the user instead of user career levels in the UI.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'career_levels': sims4.tuning.tunable.TunableList(description="""
                            All of the career levels you need to be promoted through to
                            get through this career track. When you get promoted past the
                            end of a career track, and branches is tuned, you will get a selection
                            UI where you get to pick the next part of your career.
                            """, tunable=sims4.tuning.tunable.TunableReference(description="""
                                A single career track""", manager=services.get_instance_manager(sims4.resources.Types.CAREER_LEVEL), reload_dependent=True), export_modes=sims4.tuning.tunable_base.ExportModes.All), 'branches': sims4.tuning.tunable.TunableList(sims4.tuning.tunable.TunableReference(description='A single career level', manager=services.get_instance_manager(sims4.resources.Types.CAREER_TRACK)), description="""
                              When you get promoted past the end of a career track, branches
                              determine which career tracks you can progress to next. i.e.
                              You're in the medical career and the starter track has 5 levels in
                              it. When you get promoted to level 6, you get to choose either the
                              surgeon track, or the organ seller track 
                            """, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'overmax': OptionalTunable(description="""
            If enabled, then this track is eligible for overmaxing, making Sims
            able to increase their level and salary despite reaching the top
            tier.
            """, tunable=TunableTuple(description="""
                Overmax data for this career.
                """, salary_increase=TunableRange(description="""
                    The pay raise awarded per overmax level.
                    """, tunable_type=int, default=1, minimum=1), reward=TunableReference(description="""
                    If specified, any rewards that may be awarded when
                    overmaxing.
                    """, manager=services.get_instance_manager(sims4.resources.Types.REWARD)), reward_by_level=OptionalTunable(description="""
                    If tuned, a special reward that will substituted for the
                    normal reward on certain overmax levels. The keys should be
                    tuned such that if we want a reward for the first overmax,
                    its key should be 1.
                    """, tunable=TunableMapping(key_type=TunableRange(tunable_type=int, default=0, minimum=0), value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.REWARD)))), performance_threshold_increase=TunableRange(description="""
                    The amount to increase the performance requirement per
                    overmax level. Eventually, this will be max performance.
                    """, tunable_type=float, default=0), suppress_overmax_notifications=Tunable(description="""
                    If True, triggering an overmax promotion will by default not display a dialog.
                    Individual gigs may still override this behavior by tuning gig overmax notifications in gig tuning.
                    This merely prevents the career's base overmax notifications from appearing.
                    """, tunable_type=bool, default=False))), 'knowledge_notification': OptionalTunable(description="""
            If enabled, this career track will provide a TNS when a Sim learns
            about another Sim's career.
            """, tunable=TunableUiDialogNotificationSnippet(description="""
                The notification to use when one Sim learns about another Sim's
                career. Three additional tokens are provided: the level name (e.g.
                Chef), the career name (e.g. Culinary), and the company name (e.g.
                The Solar Flare).
                """), enabled_by_default=True), 'goodbye_notification': TunableUiDialogNotificationSnippet(description="""
            The notification to use when the Sim is leaving a visit situation to
            go to work. Three additional tokens are provided: the level name
            (e.g. Chef), the career name (e.g. Culinary), and the company name
            (e.g. The Solar Flare).
            """), 'busy_time_situation_picker_tooltip': sims4.localization.TunableLocalizedString(description="""
            The tooltip that will display on the situation sim picker for
            user selectable sims that will be busy during the situation.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'assignments': TunableList(description="""
            List of possible tested assignemnts that can offered on a work 
            day inside this career track.
            """, tunable=TunableTuple(description="""
                Tuple of test and aspirations that will be run when selecting
                a daily assignment.
                """, tests=event_testing.tests.TunableTestSet(description="""
                   Tests to be run when daily tasks are being offered inside
                   a career track.
                   """), career_assignment=sims4.tuning.tunable.TunableReference(description="""
                    Aspiration that needs to be completed for satisfying the
                    daily assignment.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions='AspirationAssignment', pack_safe=True), weight=TunableRange(description="""
                    The weight of this assignment when the random roll chooses
                    the daily tasks.
                    """, tunable_type=float, default=1.0, minimum=0), is_first_assignment=sims4.tuning.tunable.Tunable(description="""
                    Setting this to true will trigger this assignment when a sim
                    first joins a career.
                    
                    If all assignments are unchecked, the first assignment
                    will be selected randomly.
                    """, tunable_type=bool, default=False))), 'assignment_chance': TunablePercent(description="""
            Chance of an assignment being offered during a regular work day.
            """, default=50), 'active_assignment_amount': sims4.tuning.tunable.Tunable(description="""
            Amount of active assignments to offer each time a Sim goes to work
            
            WARNING: Always make this less than the number of possible weighted
            assignments.
            """, tunable_type=float, default=2), 'outfit_generation_type': TunableEnumEntry(description="""
            Possible ways the career will generate the outfits for its sims.
            By default CAREER tuning will use the level tuning to generate 
            the ouftit.
            Zone director will use the restaurant zone director tuning to  
            validate and generate the outfits for each level.
            """, tunable_type=CareerOutfitGenerationType, default=CareerOutfitGenerationType.CAREER_TUNING), 'show_now_hiring_string': Tunable(description="""
            If true, the \"Now Hiring\" string will show in the \"select a career\"
            panel.
            Eg: disable for simsfluencers and video game streamers since they are 
            self-employed, only the job name will be displayed.
            """, tunable_type=bool, default=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI)}
    parent_track = None

    @classmethod
    def _verify_tuning_callback(cls):
        if cls.active_assignment_amount > len(cls.assignments) and len(cls.assignments) > 0:
            logger.error('Warning - the Active Assignment Amount is greater than the number of possible assignments {}', cls, owner='Shirley')

    @classmethod
    def get_career_description(cls, sim):
        return cls.career_description

    @classmethod
    def get_career_name(cls, sim):
        return cls.career_name(sim)

class TunableTimePeriod(sims4.tuning.tunable.TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(start_time=tunable_time.TunableTimeOfWeek(description='Time when the period starts.'), period_duration=sims4.tuning.tunable.Tunable(float, 1.0, description='Duration of this time period in hours.'), **kwargs)

class TunableOutfit(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(outfit_generator=OptionalTunable(TunableOutfitGeneratorReference(pack_safe=True)), generate_on_level_change=Tunable(description="""
                If checked, then an outfit is regenerated for this Sim on
                promotion/demotion. If unchecked, the existing outfit is
                maintained.
                """, tunable_type=bool, default=True), **kwargs)

class StatisticPerformanceModifier(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(statistic=TunableReference(description="""
                Statistic that contributes to this performance modifier.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), performance_curve=TunableCurve(description="""
                Curve that maps the commodity to performance change. X is the
                commodity value, Y is the bonus performance.
                """), reset_at_end_of_work=Tunable(description="""
                If set, the statistic will be reset back to its default value
                when a Sim leaves work.
                """, tunable_type=bool, default=True), tooltip_text=OptionalTunable(description="""
                If enabled, this performance modifier's description will appear
                in its tooltip.
                """, tunable=TunableTuple(general_description=TunableLocalizedStringFactory(description="""
                        A description of the performance modifier. {0.String}
                        is the thresholded description.
                        """), thresholded_descriptions=TunableList(description="""
                        A list of thresholds and the text describing it. The
                        thresholded description will be largest threshold
                        value in this list that the commodity is >= to.
                        """, tunable=TunableTuple(threshold=Tunable(description="""
                                Threshold that the commodity must >= to.
                                """, tunable_type=float, default=0.0), text=TunableLocalizedString(description="""
                                Description for meeting this threshold.
                                """))))), **kwargs)

class TunableWorkPerformanceMetrics(sims4.tuning.tunable.TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(base_performance=sims4.tuning.tunable.Tunable(float, 1.0, description='Base work performance before any modifications are applied for going to a full day of work.'), missed_work_penalty=sims4.tuning.tunable.Tunable(float, 1.0, description="Penalty that is applied to your work day performance if you don't attend a full day of work."), full_work_day_percent=sims4.tuning.tunable.TunableRange(float, 80, 1, 100, description='This is the percent of the work day you must have been running the work interaction, to get full credit for your performance on that day. Ex: If this is tuned to 80, and you have a 5 hour work day, You must be inside the work interaction for at least 4 hours to get 100% of your performance. If you only went to work for 2 hours, you would get: (base_performance + positive performance mods * 0.5) + negative performance mods'), commodity_metrics=sims4.tuning.tunable.TunableList(sims4.tuning.tunable.TunableTuple(commodity=sims4.tuning.tunable.TunableReference(description='Commodity this test should apply to on the sim.', manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), threshold=sims4.tuning.tunable.TunableThreshold(description='The amount of commodity needed to get this performance mod.'), performance_mod=sims4.tuning.tunable.Tunable(float, 1.0, description='Work Performance you get for passing the commodity threshold.'), description='DEPRECATED. USE STATISTIC METRICS INSTEAD. If the tunable commodity is within the tuned threshold, this performance mod will be applied to an individual day of work.')), mood_metrics=sims4.tuning.tunable.TunableList(sims4.tuning.tunable.TunableTuple(mood=sims4.tuning.tunable.TunableReference(description='Mood the Sim needs to get this performance change.', manager=services.get_instance_manager(sims4.resources.Types.MOOD)), performance_mod=sims4.tuning.tunable.Tunable(float, 1.0, description='Work Performance you get for having this mood.'), description='If the Sim is in this mood state, they will get this performance mod applied for a day of work')), statistic_metrics=TunableList(description="""
                             Performance modifiers based on a statistic.
                             """, tunable=StatisticPerformanceModifier()), performance_tooltip=OptionalTunable(description="""
                             Text to show on the performance tooltip below the
                             ideal mood bar. Any Statistic Metric tooltip text
                             will appear below this text on a new line.
                             """, tunable=TunableLocalizedString()), performance_per_completed_goal=Tunable(description="""
                             The performance amount to give per completed
                             career goal each work period.
                             """, tunable_type=float, default=0.0), tested_metrics=TunableList(description="""
                             Performance modifiers that are applied based on
                             the test.
                             """, tunable=TunableTuple(tests=event_testing.tests.TunableTestSet(description="""
                                    Tests that must pass to get the performance modifier.
                                    """), performance_mod=sims4.tuning.tunable.Tunable(description="""
                                    Performance modifier (add/subtract) the Sim receives for passing the test. Can be negative.
                                    """, tunable_type=float, default=0.0), performance_stat_multiplier=TunableTuple(description="""
                                    Apply a multiplier to performance depending on what the end calculated 
                                    performance value is in relation to the tuned direction.
                                    
                                    Example: If a multiplier and apply_direction of INCREASE were tuned, then the
                                             multiplier would only be applied if the end calculated performance value
                                             was a performance gain (> 0).
                                    """, multiplier=sims4.tuning.tunable.Tunable(description="""
                                        Multiplier to the sim's performance for passing the tests. Can be negative. 
                                        """, tunable_type=float, default=1.0), apply_direction=TunableEnumEntry(description="""
                                        Direction for when the multiplier should be applied.
                                        """, tunable_type=StatisticChangeDirection, default=StatisticChangeDirection.BOTH)))), daily_assignment_performance=Tunable(description="""
                             The total performance amount to give for completing all
                             assignments.
                             """, tunable_type=float, default=1.0), **kwargs)

class CareerLevel(SuperAffordanceProviderMixin, TargetSuperAffordanceProviderMixin, MixerProviderMixin, MixerActorMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CAREER_LEVEL)):
    INSTANCE_TUNABLES = {'title': sims4.localization.TunableLocalizedStringFactory(description='Your career title for this career level', export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'title_description': sims4.localization.TunableLocalizedStringFactory(description='A description for this individual career level', allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.UI), 'promotion_audio_sting': OptionalTunable(description="""
            The audio sting to play when the Sim is promoted to this Career Level.
            """, tunable=TunablePlayAudio(), tuning_group=GroupNames.AUDIO), 'screen_slam': OptionalTunable(description="""
            Which screen slam to show when this career level is reached.
            Localization Tokens: Sim - {0.SimFirstName}, Level Name - 
            {1.String}, Level Number - {2.Number}, Track Name - {3.String}
            """, tunable=ui.screen_slam.TunableScreenSlamSnippet()), 'work_schedule': scheduler.WeeklySchedule.TunableFactory(description="""
            A tunable schedule that will determine when you have to be at work.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.DEPRECATED), 'schedule': TunableCareerScheduleVariant(description="""
            Define the work hours for this particular career level.
            """), 'additional_unavailable_times': sims4.tuning.tunable.TunableList(TunableTimePeriod(description='An individual period of time in which the sim is unavailible at this Career Level.'), description='A list time periods in which the Sim is considered busy for the sake of Sim Filters in addition to the normal working hours.'), 'wakeup_time': tunable_time.TunableTimeOfDay(description="""
            The time when the sim needs to wake up for work.  This is used by autonomy
            to determine when it's appropriate to nap vs sleep.  It also guides a series
            of buffs to make the sim more inclined to sleep as their bedtime approaches.""", default_hour=8, needs_tuning=True), 'work_outfit': TunableOutfit(description='Tuning for this career level outfit.'), 'work_outfit_overrides': sims4.tuning.tunable.TunableList(description="""
            A list of (test, outfit) pairs. If any test passes, the corresponding
            work outfit override will be chosen. When a work outfit override is
            chosen, no later tests will be evaluated, so higher priority tests
            should come first. 
            """, tunable=TunableTuple(test=TunableTestSet(description="""
                    The test.
                    """), work_outfit=TunableOutfit(description="""
                    The outfit to use to override work_outfit
                    """))), 'aspiration': sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), allow_none=True, description='The Aspiration you need to complete to be eligible for promotion.', export_modes=sims4.tuning.tunable_base.ExportModes.All), 'pay_type': TunableVariant(description="""
            The different way the sim can be paid. 
            If it is gig based then just a string is displayed. 
            """, simoleons_per_hour=Tunable(description="""
                number of simoleons you get per hour this level.
                """, tunable_type=int, default=10), potential_simoleons_weekly=TunableLocalizedStringFactory(description="""
                String to display if sim doesn't earn a set amount of simoleons
                per hour. 
                """), export_modes=ExportModes.All), 'simoleons_for_assignments_per_day': sims4.tuning.tunable.Tunable(description=""" 
            Number of simoleons acquired if completing all assignments in a day.
            (scaled and handled out per assignment.)
            """, tunable_type=int, default=10), 'pto_per_day': sims4.tuning.tunable.Tunable(description=""" 
            Number of days of PTO per full day worked.  Will be scaled according
            to how much time is actually worked.
            """, tunable_type=float, default=0.1, export_modes=sims4.tuning.tunable_base.ExportModes.All), 'pto_accrual_trait_multiplier': TunableList(description="""
            A multiplier on the rate of pto accrual
            """, tunable=sims4.tuning.tunable.TunableTuple(trait=sims4.tuning.tunable.TunableReference(description="""
                    Trait to test for on the Sim that applies the pto multiplier.
                    """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), multiplier=sims4.tuning.tunable.Tunable(description="""
                    The multiplier to apply to the rate of pto accrual
                    """, tunable_type=float, default=1))), 'simolean_trait_bonus': sims4.tuning.tunable.TunableList(description="""
            A bonus additional income amount applied at the end of the work day to total take home pay
            based on the presence of the tuned trait.""", tunable=sims4.tuning.tunable.TunableTuple(trait=sims4.tuning.tunable.TunableReference(description="""
                    Trait to test for on the Sim that allows the bonus to get added.""", manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), bonus=sims4.tuning.tunable.Tunable(description="""
                Percentage of daily take to add as bonus income.""", tunable_type=int, default=20, tuning_group=GroupNames.SCORING))), 'performance_stat': sims4.tuning.tunable.TunableReference(services.get_instance_manager(sims4.resources.Types.STATISTIC), description='Commodity used to track career performance for this level.', export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.SCORING), 'demotion_performance_level': sims4.tuning.tunable.Tunable(float, -80.0, description='Level of performance commodity to cause demotion.', tuning_group=GroupNames.SCORING), 'fired_performance_level': sims4.tuning.tunable.Tunable(float, -95.0, description='Level of performance commodity to cause being fired.', tuning_group=GroupNames.SCORING), 'promote_performance_level': sims4.tuning.tunable.Tunable(float, 100.0, description='Level of performance commodity to cause being promoted.', tuning_group=GroupNames.SCORING), 'performance_metrics': TunableWorkPerformanceMetrics(tuning_group=GroupNames.SCORING), 'promotion_reward': sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.REWARD), allow_none=True, description="""
            Which rewards are given when this career level
            is reached.
            """), 'tones': OptionalTunable(description="""
            If enabled, specify tones that the Sim can have in its skewer while
            at work.
            """, tunable=CareerToneTuning.TunableFactory(description="""
                Tuning for tones.
                """)), 'ideal_mood': sims4.tuning.tunable.TunableReference(description="""
            The ideal mood to display to the user to be in to gain performance at this career level
            """, manager=services.get_instance_manager(sims4.resources.Types.MOOD), allow_none=True, export_modes=sims4.tuning.tunable_base.ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'loot_on_join': TunableList(description="""
            A list of loot actions to give the sim when they join the career
            at this level.
            """, tunable=TunableReference(description="""
                Loot to give when Sim joins the career at this career level.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_quit': TunableList(description="""
            A list of loot to give when the Sim quits the career on this level.
            """, tunable=TunableReference(description="""
                Loot to give when Sim quits the career on this career level.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'loot_on_lay_off': TunableList(description="""
            A list of loots to give when the Sim is laid off from the career on this level.
            """, tunable=TunableReference(description="""
                Loot to give when Sim is laid off from the career on this career level.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'object_create_on_join': TunableList(description="""
            Objects to create on join.  If marked as require claim they will only exist
            for as long as the sim in in the career at this level.
            """, tunable=ObjectCreation.TunableFactory()), 'stay_late_extension': TunableSimMinute(description="""
            How long to extend the active work shift when the Sim stays late.
            """, default=120), 'end_of_day_loot': TunableSet(description="""
            List of loot applied to the sim at the end of the day.
            Currently used only to max out daily task at the end of the day
            if responsible trait is available but it can be extended to include
            more end of day loot in the future.
            """, tunable=TunableReference(description="""
                Loot to give at the end of the day. 
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'fame_moment': OptionalTunable(description="""
            When enabled allows a fame adventure moment to be displayed to the
            user, once per career track.
            """, tunable=TunableTuple(description="""
                The data associated with a fame moment.
                
                moment is the adventure moment that is displayed when the
                    moment occurs
                
                chance_to_occur is the liklihood that a moment happens during
                    a shift.
                """, moment=Adventure.TunableFactory(description="""
                    A reference to the adventure moment that can happen once and only
                    once while the Sim has this career track.
                    """), chance_to_occur=SuccessChance.TunableFactory(description="""
                    The chance the moment will happen during a given shift.
                    """))), 'agents_available': TunableList(description="""
            List of agents available for this career level. A higher level 
            should include more agents not fewer.
            """, tunable=TunableReference(description="""
                A reference to the agent available for this career level.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), export_modes=ExportModes.All), 'ageup_branch_career': OptionalTunable(description="""
            This adult career will be assigned to the teen that ages up while
            on the parent career.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER)))}
    career = None
    track = None
    level = None
    user_level = None

    @classmethod
    def _verify_tuning_callback(cls):
        for trait in cls.agents_available:
            if trait.trait_type != TraitType.AGENT:
                logger.error('Only trait type agent allowed in this list.')

    @classmethod
    def get_aspiration(cls):
        return cls.aspiration

    @classmethod
    def get_title(cls, sim):
        return cls.title(sim)

    @classproperty
    def simoleons_per_hour(cls):
        if isinstance(cls.pay_type, int):
            return cls.pay_type
        return 0

    @classmethod
    def get_work_outfit(cls, sim_info):
        if cls.work_outfit_overrides and sim_info is not None:
            resolver = SingleSimResolver(sim_info)
            for override in cls.work_outfit_overrides:
                if override.test.run_tests(resolver):
                    return override.work_outfit
        return cls.work_outfit

    @classmethod
    def get_adventures(cls):
        return_dict = {}
        if cls.fame_moment is not None:
            return_dict['fame moment'] = (cls.fame_moment.moment,)
        return return_dict

class DefaultCareerSelectionData:

    def __init__(self, default_career_select=0, career_selector_type=0):
        self.default_career_select = default_career_select
        self.career_selector_type = career_selector_type

class CareerSelectionDefault(HasTunableSingletonFactory, AutoFactoryInit):

    def get_default_career_information(self):
        raise NotImplementedError

class CareerReferenceSelectionDefault(CareerSelectionDefault):
    FACTORY_TUNABLES = {'toggle_career': TunableTuple(default_career=TunablePackSafeReference(description="""
                The default selected career.
                """, manager=services.get_instance_manager(sims4.resources.Types.CAREER)), toggle_to_career_selector_type=Tunable(description="""
                If set to True, the career panel will open to the career selector
                type panel of the tuned default career's selector type. If False,
                the career will be selected in the default All Careers panel.
                """, tunable_type=bool, default=False))}

    def get_default_career_information(self):
        default_career = self.toggle_career.default_career
        default_career_select_uid = self.toggle_career.default_career.guid64 if default_career is not None else 0
        career_selector_type = CareerSelectorTypes.ALL
        if default_career is not None and self.toggle_career.toggle_to_career_selector_type:
            career_selector_type = get_selector_type_from_career_category(default_career)
        return DefaultCareerSelectionData(default_career_select=default_career_select_uid, career_selector_type=career_selector_type)

class CareerSelectorCategoryDefault(CareerSelectionDefault):
    FACTORY_TUNABLES = {'default_selector_type': TunableEnumEntry(description="""
            The default panel at which to open the career selection
            window.
            """, tunable_type=CareerSelectorTypes, default=CareerSelectorTypes.ALL)}

    def get_default_career_information(self):
        return DefaultCareerSelectionData(career_selector_type=self.default_selector_type)

class CareerSelectElement(interactions.utils.interaction_elements.XevtTriggeredElement):
    FACTORY_TUNABLES = {'description': 'Perform an operation on a Sim Career', 'career_op': sims4.tuning.tunable.TunableEnumEntry(career_ops.CareerOps, career_ops.CareerOps.JOIN_CAREER, description="""
                                Operation this basic extra will perform on the
                                career.  Currently supports Joining, Quitting
                                and Playing Hooky/Calling In Sick.
                                """), 'subject': TunableEnumFlags(description="""
            The Sim to run this career op on.
            Currently, the only supported options are Actor and PickedSim
            """, enum_type=ParticipantType, default=ParticipantType.Actor), 'default_career_window_selection': OptionalTunable(description="""
            If enabled, then the default selection in the Career Selection Window
            will be set to the tuned value.
            """, tunable=TunableVariant(career_reference=CareerReferenceSelectionDefault.TunableFactory(description="""
                    Default selection and selector type is based on a single 
                    career reference.
                    """), career_selector_type=CareerSelectorCategoryDefault.TunableFactory(description="""
                    Default selector type panel is the tuned value.
                    """), default='career_reference'))}

    def _get_default_selection_data(self):
        if self.default_career_window_selection is not None:
            return self.default_career_window_selection.get_default_career_information()

    def _do_behavior(self):
        if services.current_zone().ui_dialog_service.auto_respond:
            return
        participants = self.interaction.get_participants(self.subject)
        if participants is None or len(participants) == 0:
            logger.error('Could not find participant type, {}, for the Career Select op on interaction, {}', self.subject, self.interaction, owner='Trevor')
            return
        if len(participants) > 1:
            logger.warn('More than one participant found of type, {}, for the Career Select op on interaction, {}', self.subject, self.interaction, owner='Dan P')
        sim_or_sim_info = next(iter(participants))
        sim_info = getattr(sim_or_sim_info, 'sim_info', sim_or_sim_info)
        if self.career_op == career_ops.CareerOps.JOIN_CAREER:
            num = Career.NUM_CAREERS_PER_DAY
            if self.interaction.debug or self.interaction.cheat:
                num = 0
            if sim_info.is_selectable and sim_info.valid_for_distribution:
                default_career_selection_data = self._get_default_selection_data()
                msg = Career.get_join_career_pb(sim_info, num_careers_to_show=num, default_career_selection_data=default_career_selection_data)
                Distributor.instance().add_op(sim_info, GenericProtocolBufferOp(Operation.SELECT_CAREER_UI, msg))
        elif self.career_op == career_ops.CareerOps.QUIT_CAREER:
            if len(sim_info.career_tracker.get_quittable_careers()) == 1:

                def on_quit_dialog_response(dialog):
                    if dialog.accepted:
                        sim_info.career_tracker.remove_career(career.guid64, test_event_origin=TestEventCareersOrigin.QUIT_CAREER)

                resolver = SingleSimResolver(sim_info)
                for career in sim_info.career_tracker.get_quittable_careers().values():
                    career_name = career._current_track.get_career_name(sim_info)
                    job_title = career.current_level_tuning.get_title(sim_info)
                    dialog = None
                    if career.quittable_data.tested_quit_dialog is not None:
                        for career_dialog_test in career.quittable_data.tested_quit_dialog:
                            if career_dialog_test.test_set.run_tests(resolver):
                                dialog = career_dialog_test.quit_dialog(sim_info, resolver)
                                break
                    if dialog is None:
                        dialog = career.quittable_data.quit_dialog(sim_info, resolver)
                    dialog.show_dialog(on_response=on_quit_dialog_response, additional_tokens=(career_name, job_title, career.get_company_name()))
            elif sim_info.is_selectable and sim_info.valid_for_distribution:
                msg = Career.get_quit_career_pb(sim_info)
                Distributor.instance().add_op(sim_info, GenericProtocolBufferOp(Operation.SELECT_CAREER_UI, msg))
        elif self.career_op == career_ops.CareerOps.CALLED_IN_SICK:
            for career in sim_info.careers.values():
                career.request_day_off(career_ops.CareerTimeOffReason.FAKE_SICK)

