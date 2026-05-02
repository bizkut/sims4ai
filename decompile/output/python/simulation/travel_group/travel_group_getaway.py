# Decompiled with unpyc3
from __future__ import annotations
import alarms
from custom_schedules.getaway_challenge_tuning import GetawayEliminationChallenge
from custom_schedules.recurring_getaway import RecurringGetawayMixin
from clock import ClockSpeedMode
from clubs.club_tuning import ClubInteractionGroupCategory
from distributor.shared_messages import build_icon_info_msg, IconInfoData
from event_testing.register_test_event_mixin import RegisterTestEventMixin
from event_testing.test_events import TestEvent
from event_testing.tests import TunableTestSet
from date_and_time import DateAndTime
from distributor.ops import GenericProtocolBufferOp
from distributor.rollback import ProtocolBufferRollback
from distributor.system import Distributor
import random
from sims4 import math
from sims4.localization import LocalizationHelperTuning, TunableLocalizedStringFactory
from sims4.math import MAX_UINT64
from situations.bouncer.bouncer_types import RequestSpawningOption, BouncerRequestPriority
from situations.situation_edit import SituationEditable
from situations.situation_guest_list import SituationGuestInfo, SituationGuestList
from tunable_time import TunableTimeOfDay
from date_and_time import create_time_span
from protocolbuffers import Consts_pb2, FileSerialization_pb2
from protocolbuffers.DistributorOps_pb2 import Operation
from typing import TYPE_CHECKING
from protocolbuffers.FileSerialization_pb2 import TravelGroupData
from ui.ui_dialog_labeled_icons import TunableUiDialogVariant
from world.rentable_lot_tuning import RentableZoneTuning
if TYPE_CHECKING:
    from custom_schedules.custom_schedule import CustomSchedule
    from default_property_stream_reader import DefaultPropertyStreamReader
    from interactions.base.interaction import Interaction
    from Localization_pb2 import LocalizedString
    from sims.household import Household
    from sims.sim_info import SimInfo
    from travel_group.travel_group import TravelGroupManager
    from typing import Iterator, List, Dict, Tuple, Optional, Set
    from situations.situation import Situation
    from situations.situation_job import SituationJob
from custom_schedules.custom_schedule_tuning import CustomScheduleTuning
from event_testing.resolver import SingleSimResolver, DataResolver
from protocolbuffers import UI_pb2
import services
import sims4.log
from clock import interval_in_real_seconds
from drama_scheduler.drama_enums import DramaNodeUiDisplayType
from sims4.tuning.tunable import TunableList, TunableReference, TunableRange, OptionalTunable, TunableTuple, Tunable, TunableMapping, TunableThreshold, TunableEnumEntry
from travel_group.travel_group import TravelGroup
from travel_group.travel_group_bed_preference_mixin import TravelGroupBedPreferenceMixin
from ui.ui_dialog_notification import UiDialogNotification
logger = sims4.log.Logger('TravelGroupGetaway', default_owner='cparrish')
BLOCKLISTED_SIM_IDS_TOKEN = 'blocklisted_sim_ids'
HOUSEHOLD_ID_TOKEN = 'household_id'
DURATION_TOKEN = 'duration'
START_TIME_TOKEN = 'start_time'
END_TIME_TOKEN = 'end_time'
RECURRING_DAYS_TOKEN = 'recurring_days'
REWARDS_PROGRESSION_TOKEN = 'sim_trait_progress'
ALL_HH_SIMS_LEAVE_REAL_WORLD_DELAY_SECONDS = 3.0

class TravelGroupGetaway(TravelGroupBedPreferenceMixin, RegisterTestEventMixin, RecurringGetawayMixin, SituationEditable, TravelGroup):
    SS3_PARK_INTERACTIONS = TunableList(description="""
        Interactions in which to park NPC travel mates during SS3.
        One of which will be randomly selected.
        """, tunable=TunableReference(description="""
            The affordance to push.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True))
    HOUSEHOLD_AND_GUEST_MAXIMUM = TunableRange(description="""
        Maximum number of household members (including roommates) and guests.
        """, tunable_type=int, default=9, minimum=9)
    END_STAY_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        Notification to show if a stay at active player's zone ends while that zone isn't the active one.
        """)
    GETAWAY_ENDING_DAYS_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        A TNS that is displayed when the Sim's getaway is about to end within 
        the number of days tuned for travel groups.
        """)
    GETAWAY_ENDING_HOURS_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        A TNS that is displayed when the Sim's getaway is about to end.
            Tokens: 0 - number of hours left before the getaway ends.
        """)
    GETAWAY_WELCOME_NOTIFICATION = OptionalTunable(description="""
        An optional TNS that will fire when a getaway for active sim starts in a residential region 
        """, tunable=UiDialogNotification.TunableFactory(description="""
            A TNS that will fire when a getaway for active sim starts in a residential region.
            """))
    GETAWAY_CONTINUE_NOTIFICATION = UiDialogNotification.TunableFactory(description="""
        A TNS that will fire on load when not simply travelling from one zone to another
        if active sim is in travel group. (e.g. loading the save)

        First additional token is household name, second is time remaining.
        """)
    GETAWAY_NO_SELECTABLE_SIM_NOTIFICATION = OptionalTunable(description="""
        An optional TNS that will fire When a getaway is cancelled because there is no longer an active HH sim in it
        during load into gameplay. 
        
        For example, moving a sim out of the HH in manage worlds, or (and I'm not sure why as per TS4-524732) 
        buying a venue. (Note: as per callstack in TS4-52473, I know the technical why as per the callstack in that bug.
        I'm just not sure why we are removing sims in the AH from all travel groups during the purchase lot flow.
        """, tunable=UiDialogNotification.TunableFactory(description="""
            A TNS that will fire when a When a getaway is cancelled because there is no longer an active HH sim in it
            during load.
            """))
    DAILY_COST_PROFIT_LOOP = OptionalTunable(description="""
        If enabled AND if the Getaway is hosted on the Active Household's lot, 
        a TNS will appear at the tuned Time Of Day providing a breakdown on
        how much money was earned.
        """, tunable=TunableTuple(no_penalty_tns=UiDialogNotification.TunableFactory(description="""
                This notification is shown when there are no penalties (no NPCs
                abandoned the Getaway. Code will not adhere to the string,
                so make sure that the string's formula matches design's intent.
                Tokens are applied in code.
                (Token 1: Profit! Token 2: lot value, Token 3: NPC count).
                """), penalty_included_tns=UiDialogNotification.TunableFactory(description="""
                This notification is shown when there ARE penalties (NPCs abandoned
                the Getaway). Code will not adhere to the string, so make sure that
                the string's formula matches design's intent. Tokens are applied in code.
                (Token 1: Profit! Token 2: lot value, Token 3: NPC count,
                Token 4: # of quit sims (optional).).
                """), costs_tns=UiDialogNotification.TunableFactory(description="""
                This notification is shown when the Getaway is hosted outside of
                the active household's residential lot. Tokens are applied in code.
                All tokens are optional.
                (Token 1: Cost$, Token 2: lot value, Token 3: total participating sim count).
                """), insufficient_funds_dialog=TunableUiDialogVariant(description="""
                This dialog is shown if the household doesn't have enough money
                for the Getaway to continue. After the dialog is accepted, the Getaway Reward
                dialog may show.
                """), time_of_day=TunableTimeOfDay(description="""
                The Time of Day the active household should be rewarded with profit.
                """, default_hour=23), sims_quit_multiplier=Tunable(description="""
                The multiplier we apply for however many sims have abandoned/quit 
                the Getaway on their own.""", tunable_type=float, default=0.333)))

    @staticmethod
    def _verify_and_create_category_map(*args, activity_rewards=None, **kwargs):
        TravelGroupGetaway.ACTIVITY_CATEGORY_MAP = dict()
        if activity_rewards is None:
            return
        for (category, map_value) in activity_rewards.activity_category_rewards.items():
            for shared_category in map_value.shared_progression_categories:
                if shared_category in activity_rewards.activity_category_rewards:
                    logger.error("Category {} cannot have it's own entry in Activity Category Rewards if it's progress is shared with another category {}", shared_category, category)
                elif shared_category in TravelGroupGetaway.ACTIVITY_CATEGORY_MAP:
                    logger.error("Category {} cannot be tuned as 'Shared' with multiple categories.", shared_category)
                TravelGroupGetaway.ACTIVITY_CATEGORY_MAP[shared_category] = category
            TravelGroupGetaway.ACTIVITY_CATEGORY_MAP[category] = category

    GETAWAY_REWARDS = OptionalTunable(description="""
        If enabled, Getaway Rewards can be given to the player based on their
        participation in a Getaway.
        """, tunable=TunableTuple(activity_rewards=OptionalTunable(tunable=TunableTuple(general_reward_string=TunableLocalizedStringFactory(description="""
                        Text used to preface Activity Rewards if at least one sim in the household
                        has participated in enough time slot activities. Visible LootActions
                        will appear as a bulleted list under this string without the need of an
                        extra token in this tunable.
                        
                        Loot Actions you want hidden from the player must have their Text setting
                        set to No Text.

                        Loot Actions you want listed in the dialog for the player must have their
                        Text setting set to Override and include {0.SimName} (or something SimInfo related)
                        and {1.String} for traits or {1.Number} for Satisfaction Points (Whim Bucks). Not all
                        LootActions will work, talk to your GPE partner if you're seeing issues, we might
                        need to update a LootAction.
                        """), activity_category_rewards=TunableMapping(description="""
                        The rewards based on ClubInteractionGroup Category a sim can acquire
                        based on their participation in a Getaway. If a category is shared
                        (i.e. Home Activities & Food and Drink) only make an entry for ONE of them,
                        and include the OTHER in \"Shared Progression Categories\".
                        """, key_type=ClubInteractionGroupCategory, value_type=TunableTuple(description="""
                            The rewards for the given category in addition to the minimum required
                            amount of participation. 
                            """, reward=TunableTuple(tests=TunableTestSet(description="""
                                    If the tests pass, the 'Success Loot' is awarded. Otherwise,
                                    the 'Failure Loot' is awarded.
                                    """), success_loot=TunableReference(description="""
                                    If we passed 'Tests', apply a loot action to sims who have
                                    participated enough.
                                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True, pack_safe=True), failure_loot=TunableReference(description="""
                                    If we failed any of the 'Tests', apply a loot action to sims who
                                    still participated enough for a reward.
                                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True, pack_safe=True)), threshold=TunableThreshold(description="""
                                Number of different hours where the sim participated in the 
                                behavior category. This must be reached before we attempt to run tests 
                                for specific loots."""), shared_progression_categories=TunableList(description="""
                                Categories in this list will have their progress shared with this category.
                                """, tunable=TunableEnumEntry(description="""
                                    The Category to share progress with.
                                    """, tunable_type=ClubInteractionGroupCategory, default=ClubInteractionGroupCategory.OTHER)))))), challenge_rewards=OptionalTunable(description="""
                If enabled, rule-specific rewards can be given to household sims
                who have been present at the getaway. For any given rule, if it
                has specific CustomScheduleAssignments in roles, only those roles
                will be rewarded.
                """, tunable=TunableTuple(reward_strings=TunableTuple(description="""
                        Strings used when at least one sim in the household has been actively 
                        assigned a role for a set amount of hours.
                        These strings will be displayed formatted as:
                        {General Rule Reward String}
                            - {Non Elimination Rules string}
                            - {Elimination Rule string}
                            
                        NOTE: Only Non Elimination Rule String supports a token {0.String}. This
                        token is automatically filled with the names of Non-Elimination Rules that
                        are active.
                        """, non_elimination_rule_string=TunableLocalizedStringFactory(description="""
                            The text to dictate sims participated long enough for a 
                            non-elimination style rule. Use a {0.String} token as
                            the list of active rules, the list will be provided through code.
                            """), elimination_rule_string=TunableLocalizedStringFactory(description="""
                            The text to dictate sims participated long enough for a
                            Elimination Rule.
                            """), general_reward_string=TunableLocalizedStringFactory(description="""
                            Text used to preface Getaway Rule rewards if sims participated
                            long enough to earn them.
                            """)), rule_reward_map=TunableMapping(description="""
                        A map for Getaway Challenge Tuning -> Reward.
                        """, key_type=TunableReference(description="""
                            The Getaway Challenge Tuning (Rule) instance.
                            """, manager=services.get_instance_manager(sims4.resources.Types.GETAWAY_CHALLENGE), pack_safe=True), value_type=TunableTuple(description="""
                            The rewards for the given Getaway Challenge in addition to 
                            the minimum required amount of participation.
                            """, reward=TunableReference(description="""
                                The loot to award qualifying participants.
                                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), threshold=TunableThreshold(description="""
                                Number of hours a sim must have been a part of the schedule
                                in order to qualify for challenge rewards.
                                """))))), reward_tns=UiDialogNotification.TunableFactory(description="""
                This is shown instead of the Reward Dialog if only Satisfaction Points are gained. Token 1
                lists the sims who earned satisfaction points & how many they earned.
                """), reward_dialog=OptionalTunable(description="""
                When the getaway ends, display a dialog with reward information if any
                sims qualify. The \"Text\" property prefaces other reward strings and the full Dialog text is
                set in code.
                (Token 0: Active Sim (optional), Token 1: Combined Activity & Challenge/Rule Rewards)
                """, tunable=TunableTuple(dialog=TunableUiDialogVariant(), normal_preface=TunableLocalizedStringFactory(description="""
                        The string that prefaces all rewards when a getaway ends normally.
                        """), insufficient_funds_preface=TunableLocalizedStringFactory(description="""
                        The string that prefaces all rewards when a getaway ends prematurely
                        because of insufficient funds.
                        """)))), callback=_verify_and_create_category_map)

    def __init__(self, household_id:'int'=0, getaway_initiator_id:'Optional[int]'=None, lot_value:'Optional[int]'=None, getaway_source_id:'Optional[int]'=None, recurring_days:'Tuple[int, ...]'=(), start_time:'int'=0, end_time:'int'=0, duration:'int'=0, **kwargs) -> 'None':
        super().__init__(**kwargs)
        self._cached_household = None
        self._household_id = household_id
        self._getaway_initiator_id = getaway_initiator_id
        self._lot_value = lot_value
        self._getaway_source_id = getaway_source_id
        self._recurring_days = recurring_days
        self._start_time = DateAndTime(start_time)
        self._end_time = DateAndTime(end_time)
        self._duration = duration
        self._sim_id_blocklist = set()
        self._sim_penalty = 0
        self._profit_loop_alarm_handle = None
        self._insufficient_funds = False
        self._end_vacation_dialog = None
        active_household_sim_ids = set(sim_info.sim_id for sim_info in services.active_household())
        if self.GETAWAY_REWARDS is None:
            return
        if self.GETAWAY_REWARDS.activity_rewards is not None:
            self._reward_trait_progress = {category: {sim_id: [False] for sim_id in active_household_sim_ids} for category in self.GETAWAY_REWARDS.activity_rewards.activity_category_rewards}
        if self.GETAWAY_REWARDS.challenge_rewards is not None:
            self._rule_hour_progression = {challenge.guid64: {sim_id: 0 for sim_id in active_household_sim_ids} for challenge in self.GETAWAY_REWARDS.challenge_rewards.rule_reward_map}
        self._shutting_down_from_alternate_household = False
        self._deferred_alarm_handle = None

    def on_household_member_added(self, sim_info:'SimInfo') -> 'None':
        pass

    def on_household_member_removed(self, sim_info:'SimInfo') -> 'None':
        pass

    @property
    def ui_display_type(self) -> 'DramaNodeUiDisplayType':
        return DramaNodeUiDisplayType.GETAWAY

    @property
    def group_type(self) -> 'int':
        return TravelGroupData.GROUPTYPE_GETAWAY

    @property
    def disable_non_travel_group_sims_in_skewer(self) -> 'bool':
        return False

    @property
    def free_slot_count(self) -> 'int':
        used_slot_count = len(self)
        roommate_service = services.get_roommate_service()
        if roommate_service is not None:
            used_slot_count += roommate_service.get_roommate_count(self._zone_id)
        lot_household_sim_count = len(self._household) if self._household else 0
        return min(services.sim_spawner_service().NPC_SOFT_CAP, services.sim_spawner_service().NPC_SOFT_CAP - used_slot_count - lot_household_sim_count)

    @property
    def supports_manually_inviting_sims(self) -> 'bool':
        return False

    @property
    def _household(self) -> 'Optional[Household]':
        if self._cached_household is None:
            zone_data = services.get_persistence_service().get_zone_proto_buff(self.zone_id)
            if zone_data is None:
                return
            self._cached_household = services.household_manager().get(zone_data.household_id)
        return self._cached_household

    @property
    def blocked_sims(self) -> 'Set[int]':
        return self._sim_id_blocklist

    @property
    def hour_offset_from_start(self) -> 'int':
        absolute_hour = services.time_service().sim_now.absolute_hours()
        return math.floor(absolute_hour - self.create_timestamp.absolute_hours())

    def get_ss3_affordance(self) -> 'Optional[Interaction]':
        return random.choice(self.SS3_PARK_INTERACTIONS)

    def get_getaway_household_id(self) -> 'int':
        return self._household_id

    def rent_zone(self, zone_id:'int') -> 'None':
        super().rent_zone(zone_id)
        if self._household:
            self._copy_household_object_preferences(self._household, self.zone_id)

    def remove_sim_info(self, sim_info:'SimInfo', destroy_on_empty:'bool'=True, decrement_sim_count:'bool'=False, blocklist_sim=True, skip_remove_from_schedule=False, from_shutdown=False, **kwargs) -> 'None':
        super().remove_sim_info(sim_info, destroy_on_empty=False, **kwargs)
        self.clear_object_preferences(sim_info, self._zone_id)
        if destroy_on_empty and not self._sim_infos:
            hh_sim_recently_removed = sim_info in services.active_household()
            self.end_vacation(hh_sim_recently_removed=hh_sim_recently_removed)
            return
        if skip_remove_from_schedule or self._shutting_down_from_alternate_household:
            return
        custom_schedule_service = services.custom_schedule_service()
        schedule = self.get_getaway_schedule()
        schedule.remove_sim_from_schedule(sim_info.sim_id, decrement_sim_count=decrement_sim_count, blocklist_sim=blocklist_sim, skip_outfit_spin=from_shutdown and custom_schedule_service.in_active_getaway_zone)
        custom_schedule_service.update_planned_schedule(schedule, self.id, is_active=True, restart_schedule=False)
        if destroy_on_empty:
            if not self.is_selectable_sim_in_travel_group:

                def _ensure_shutdown_travel_group_callback(*_) -> 'None':
                    self.end_vacation(hh_sim_recently_removed=True)
                    alarms.cancel_alarm(self._deferred_alarm_handle)
                    self._deferred_alarm_handle = None

                self._deferred_alarm_handle = alarms.add_alarm_real_time(self, interval_in_real_seconds(ALL_HH_SIMS_LEAVE_REAL_WORLD_DELAY_SECONDS), _ensure_shutdown_travel_group_callback)

    def _end_getaway(self, hh_sim_recently_removed:'bool') -> 'None':
        self._end_vacation_dialog = None
        super().end_vacation(hh_sim_recently_removed=hh_sim_recently_removed)

    def end_vacation(self, hh_sim_recently_removed:'bool'=False) -> 'None':
        if self._end_vacation_dialog is not None and services.ui_dialog_service().get_dialog(self._end_vacation_dialog.dialog_id):
            return
        if self._zone_id != services.current_zone_id():
            self.try_end_notification()
        self.unregister_test_events()
        sim_info = self._get_sim_for_dialog()
        resolver = SingleSimResolver(sim_info)
        (awards_string, output_to_tns) = self.award_household_sims()
        if awards_string is None or self.GETAWAY_REWARDS.reward_dialog is None:
            if self._insufficient_funds and self.DAILY_COST_PROFIT_LOOP is not None:
                self._end_vacation_dialog = self.DAILY_COST_PROFIT_LOOP.insufficient_funds_dialog(sim_info, resolver=resolver)
                self._end_vacation_dialog.show_dialog(on_response=lambda _: self._end_getaway(hh_sim_recently_removed))
            else:
                super().end_vacation(hh_sim_recently_removed=hh_sim_recently_removed)
            return
        services.game_clock_service().set_clock_speed(ClockSpeedMode.PAUSED)
        if output_to_tns:
            notification = self.GETAWAY_REWARDS.reward_tns(sim_info, resolver=resolver)
            notification.show_dialog(additional_tokens=(awards_string,))
            super().end_vacation(hh_sim_recently_removed=hh_sim_recently_removed)
            return
        self._end_vacation_dialog = self.GETAWAY_REWARDS.reward_dialog.dialog(sim_info, resolver=resolver)
        preface = self.GETAWAY_REWARDS.reward_dialog.normal_preface()
        if self._insufficient_funds:
            preface = self.GETAWAY_REWARDS.reward_dialog.insufficient_funds_preface()
        self._end_vacation_dialog.show_dialog(on_response=lambda _: self._end_getaway(hh_sim_recently_removed), additional_tokens=(preface, awards_string))

    def try_end_notification(self) -> 'None':
        active_household = services.active_household()
        if active_household and active_household.home_zone_id == self.zone_id:
            active_sim_info = services.active_sim_info()
            notification = self.END_STAY_NOTIFICATION(active_sim_info, resolver=SingleSimResolver(active_sim_info))
            notification.show_dialog()

    def _get_welcome_notification(self) -> 'Optional[UiDialogNotification]':
        return self.GETAWAY_WELCOME_NOTIFICATION

    def _get_continue_notification(self) -> 'UiDialogNotification':
        return self.GETAWAY_CONTINUE_NOTIFICATION

    def _get_days_left_notification(self) -> 'UiDialogNotification':
        return self.GETAWAY_ENDING_DAYS_NOTIFICATION

    def _get_hours_left_notification(self) -> 'UiDialogNotification':
        return self.GETAWAY_ENDING_HOURS_NOTIFICATION

    def on_remove(self) -> 'None':
        self._send_travel_group_list()
        if not services.travel_group_manager().is_zone_rented(self._zone_id):
            self.reset_object_preferences(self._zone_id, self._household)
            if self._profit_loop_alarm_handle:
                self._profit_loop_alarm_handle.cancel()
            self.unregister_test_events()
            self._schedule_next_occurrence(target_sim_id=self._getaway_initiator_id, household_id=self._household_id, after_timestamp=services.time_service().sim_now, lot_value=self._lot_value)
            self._cleanup_custom_schedule_service_entry(stop_schedule=not self._shutting_down_from_alternate_household)

    def _create_guest_list(self) -> 'SituationGuestList':
        guest_list = SituationGuestList(invite_only=True, host_sim_id=self._getaway_initiator_id)
        for sim_info in services.active_household().sim_info_gen():
            guest_info = SituationGuestInfo(sim_info.id, CustomScheduleTuning.SCHEDULE_PLAYER_FACING_SITUATION.default_job(), RequestSpawningOption.CANNOT_SPAWN, BouncerRequestPriority.EVENT_VIP)
            guest_list.add_guest_info(guest_info)
        return guest_list

    def pre_add(self, manager:'TravelGroupManager', obj_id:'int') -> 'None':
        if self._getaway_source_id:
            custom_schedule_service = services.custom_schedule_service()
            if custom_schedule_service:
                custom_schedule_service.migrate_scheduled_getaway(self._getaway_source_id, obj_id)

    def _send_travel_group_list(self) -> 'None':
        travel_group_list_msg = FileSerialization_pb2.TravelGroupList()
        with ProtocolBufferRollback(travel_group_list_msg.travel_groups) as travel_group_data:
            self.save_data(travel_group_data)
        Distributor.instance().add_op_with_no_owner(GenericProtocolBufferOp(Operation.TRAVEL_GROUP_LIST, travel_group_list_msg))

    def on_create(self) -> 'None':
        super().on_create()
        if self.visible_on_calendar:
            calendar_service = services.calendar_service()
            if calendar_service is not None:
                calendar_service.mark_on_calendar(self)
        self._send_travel_group_list()
        if self._zone_id == services.current_zone_id():
            custom_schedule_service = services.custom_schedule_service()
            if custom_schedule_service is not None:
                if custom_schedule_service.active_schedule:
                    custom_schedule_service.stop_active_schedule(startup_custom_venue_schedule=False)
                schedule = self.get_getaway_schedule()
                custom_schedule_service.set_active_schedule(schedule, travel_group=self)
        self.create_cost_profit_loop()

    @property
    def reward_trait_progress(self) -> 'Dict[int, Dict[int, List[bool]]]':
        return self._reward_trait_progress

    @property
    def rule_hour_progression(self) -> 'Dict[int, Dict[int, int]]':
        return self._rule_hour_progression

    def refresh_affordance_goals(self, schedule) -> 'None':
        if self.GETAWAY_REWARDS.activity_rewards is None:
            return
        fallback_affordance_group = schedule.get_fallback_behavior(schedule.active_time_slot)
        if fallback_affordance_group is None:
            return
        self._unregister_for_all_test_events()
        for affordance in fallback_affordance_group:
            self._register_test_event(TestEvent.InteractionComplete, affordance)

    def handle_event(self, sim_info:'SimInfo', event:'TestEvent', resolver:'DataResolver') -> 'bool':
        if event != TestEvent.InteractionComplete:
            return False
        if not sim_info.is_selectable:
            return False
        schedule = services.custom_schedule_service().active_getaway_schedule
        if schedule is None:
            logger.error("There is no active schedule, but we're still testing interactions.")
            return False
        active_participating_sims = schedule.get_siminfos_active_in_time_slot(active_household_only=True)
        if sim_info not in active_participating_sims:
            return False
        fallback_behaviors = schedule.get_fallback_behavior(schedule.active_time_slot)
        if not fallback_behaviors or resolver.interaction.affordance not in fallback_behaviors:
            return False
        self.mark_hour_completed(sim_info.sim_id, fallback_behaviors.category)
        return True

    def unregister_test_events(self) -> 'None':
        self._unregister_for_all_test_events()

    def mark_hour_completed(self, sim_id:'int', category:'ClubInteractionGroupCategory') -> 'None':
        final_category = self.ACTIVITY_CATEGORY_MAP[category]
        if sim_id not in self._reward_trait_progress[final_category]:
            self._reward_trait_progress[final_category][sim_id] = [False for _ in range(self.hour_offset_from_start + 1)]
        missing_hours = self.hour_offset_from_start + 1 - len(self._reward_trait_progress[final_category][sim_id])
        if missing_hours > 0:
            self._reward_trait_progress[final_category][sim_id].extend([False for _ in range(missing_hours)])
        self._reward_trait_progress[final_category][sim_id][self.hour_offset_from_start] = True

    def track_participating_sims(self) -> 'None':
        schedule = self.get_getaway_schedule()
        active_household_sim_ids = set(sim_info.sim_id for sim_info in services.active_household())
        if self.GETAWAY_REWARDS.activity_rewards is not None:
            for category in self.GETAWAY_REWARDS.activity_rewards.activity_category_rewards:
                for household_sim_id in active_household_sim_ids:
                    if household_sim_id not in self._reward_trait_progress[category]:
                        self._reward_trait_progress[category][household_sim_id] = [False for _ in range(self.hour_offset_from_start + 1)]
                    elif len(self._reward_trait_progress[category][household_sim_id]) != self.hour_offset_from_start + 1:
                        self._reward_trait_progress[category][household_sim_id].append(False)
        for getaway_challenge in schedule.getaway_challenges:
            if getaway_challenge.guid64 not in self._rule_hour_progression.keys():
                logger.warn('Missing reward data for {}', getaway_challenge)
            else:
                sims_ids_in_challenge = set(sim_info.sim_id for sim_info in getaway_challenge.get_sims_in_challenge())
                household_sims_in_challenge = active_household_sim_ids.intersection(sims_ids_in_challenge)
                for sim_id in household_sims_in_challenge:
                    if sim_id in self._rule_hour_progression[getaway_challenge.guid64]:
                        self._rule_hour_progression[getaway_challenge.guid64][sim_id] += 1
                    else:
                        self._rule_hour_progression[getaway_challenge.guid64][sim_id] = 1

    def award_activity_rewards(self) -> 'Tuple[Optional[LocalizedString], bool]':
        sim_info_manager = services.sim_info_manager()
        activity_reward_string = self.GETAWAY_REWARDS.activity_rewards.general_reward_string
        activity_rewards_list = []
        success_loot_gained = False
        category_completion_counts = {}
        for category in self._reward_trait_progress:
            if category not in self.GETAWAY_REWARDS.activity_rewards.activity_category_rewards:
                continue
            for sim_id in self._reward_trait_progress[category]:
                if sim_id not in category_completion_counts:
                    category_completion_counts[sim_id] = []
                completion_count = sum(self._reward_trait_progress[category][sim_id])
                category_completion_counts[sim_id].append((category, completion_count))
        for sim_id in category_completion_counts:
            category_completion_counts[sim_id].sort(key=lambda entry: entry[1], reverse=True)
            (top_category, top_score) = category_completion_counts[sim_id][0]
            category_reward_tuning = self.GETAWAY_REWARDS.activity_rewards.activity_category_rewards[top_category]
            if category_reward_tuning.threshold.compare(top_score):
                sim_info = sim_info_manager.get(sim_id)
                resolver = SingleSimResolver(sim_info)
                result = category_reward_tuning.reward.tests.run_tests(resolver=resolver)
                row_items = None
                if result and category_reward_tuning.reward.success_loot is not None:
                    row_items = category_reward_tuning.reward.success_loot.apply_to_resolver_and_get_display_texts(resolver)
                    success_loot_gained = True
                elif not result:
                    if category_reward_tuning.reward.failure_loot is not None:
                        row_items = category_reward_tuning.reward.failure_loot.apply_to_resolver_and_get_display_texts(resolver)
                if row_items is not None:
                    activity_rewards_list.extend(row_items)
        if activity_rewards_list:
            return (LocalizationHelperTuning.get_bulleted_list(activity_reward_string(), *activity_rewards_list), success_loot_gained)
        return (None, False)

    def award_getaway_challenge_rewards(self) -> 'Optional[LocalizedString]':
        sim_info_manager = services.sim_info_manager()
        elim_challenge_rewarded = False
        challenge_manager = services.get_instance_manager(sims4.resources.Types.GETAWAY_CHALLENGE)
        challenge_reward_string = self.GETAWAY_REWARDS.challenge_rewards.reward_strings.general_reward_string
        elim_challenge_string = self.GETAWAY_REWARDS.challenge_rewards.reward_strings.elimination_rule_string
        other_challenge_string = self.GETAWAY_REWARDS.challenge_rewards.reward_strings.non_elimination_rule_string
        challenge_strings_list = []
        other_challenges_awarded_list = []
        for challenge_guid64 in self._rule_hour_progression:
            challenge = challenge_manager.get(challenge_guid64)
            if challenge is None:
                logger.error('No challenge data available for GetawayChallenge with ID {}', challenge_guid64)
            else:
                rule_reward_tuning = self.GETAWAY_REWARDS.challenge_rewards.rule_reward_map[challenge]
                challenge_display_name = challenge.display_name()
                for sim_id in self._rule_hour_progression[challenge_guid64]:
                    sim_info = sim_info_manager.get(sim_id)
                    if sim_info is None:
                        logger.warn('No Sim Info found for {}.', sim_id)
                    else:
                        hours_participated = self._rule_hour_progression[challenge_guid64][sim_id]
                        if rule_reward_tuning.threshold.compare(hours_participated):
                            resolver = SingleSimResolver(sim_info)
                            rule_reward_tuning.reward.apply_to_resolver(resolver)
                            if issubclass(challenge, GetawayEliminationChallenge):
                                elim_challenge_rewarded = True
                            elif challenge_display_name not in other_challenges_awarded_list:
                                other_challenges_awarded_list.append(challenge_display_name)
        if other_challenges_awarded_list:
            challenge_list_string = LocalizationHelperTuning.get_comma_separated_list(*other_challenges_awarded_list)
            challenge_strings_list.append(other_challenge_string(challenge_list_string))
        if elim_challenge_rewarded:
            challenge_strings_list.append(elim_challenge_string())
        if challenge_strings_list:
            return LocalizationHelperTuning.get_bulleted_list(challenge_reward_string(), *challenge_strings_list)

    def award_household_sims(self) -> 'Tuple[Optional[LocalizedString], bool]':
        final_reward_string_list = []
        success_loot_gained = False
        activity_rewards_final_string = None
        if self.GETAWAY_REWARDS.activity_rewards is not None:
            (activity_rewards_final_string, success_loot_gained) = self.award_activity_rewards()
            if activity_rewards_final_string is not None:
                final_reward_string_list.append(activity_rewards_final_string)
        challenge_rewards_final_string = None
        if self.GETAWAY_REWARDS.challenge_rewards is not None:
            challenge_rewards_final_string = self.award_getaway_challenge_rewards()
            if challenge_rewards_final_string is not None:
                final_reward_string_list.append(challenge_rewards_final_string)
        if len(final_reward_string_list) == 1 and challenge_rewards_final_string is None and not success_loot_gained:
            return (LocalizationHelperTuning.get_new_line_separated_strings(*final_reward_string_list), True)
        elif len(final_reward_string_list) > 0:
            awards_string = LocalizationHelperTuning.get_new_line_separated_strings(*final_reward_string_list)
            return (awards_string, False)
        return (None, False)

    def create_cost_profit_loop(self) -> 'None':
        if self.DAILY_COST_PROFIT_LOOP and self._zone_id == services.active_household().home_zone_id:
            daily_callback = self.award_profits
        else:
            daily_callback = self.deduct_costs
        sim_now = services.time_service().sim_now
        time_until_first_alarm = sim_now.time_till_next_day_time(self.DAILY_COST_PROFIT_LOOP.time_of_day)
        self._profit_loop_alarm_handle = alarms.add_alarm(self, time_until_first_alarm, daily_callback, repeating=True, cross_zone=True, repeating_time_span=create_time_span(days=1))

    def _get_sim_for_dialog(self) -> 'SimInfo':
        sim_info_manager = services.sim_info_manager()
        initiator_sim_info = sim_info_manager.get(self._getaway_initiator_id)
        if initiator_sim_info is None:
            schedule = self.get_getaway_schedule()
            initiator_sim_info = random.choice(schedule.get_siminfos_active_in_time_slot(active_household_only=True))
        return initiator_sim_info

    def award_profits(self, _) -> 'None':
        schedule = self.get_getaway_schedule()
        all_sims_across_schedule = schedule.get_siminfos_in_all_time_slots()
        active_household_sims = set(services.active_household())
        participating_npcs = len(all_sims_across_schedule.difference(active_household_sims))
        penalty = max(1 + self.DAILY_COST_PROFIT_LOOP.sims_quit_multiplier*self._sim_penalty, 0)
        npc_modifier = 1 + RentableZoneTuning.GETAWAY_MODIFIERS.sim_count_multiplier*participating_npcs
        if participating_npcs == 0:
            reward = 0
        else:
            reward = self._lot_value*npc_modifier*penalty*RentableZoneTuning.GETAWAY_MODIFIERS.profit_multiply
        services.active_household().funds.add(reward, Consts_pb2.FUNDS_GETAWAY_PROFIT)
        additional_tokens = (reward, self._lot_value, participating_npcs)
        initiator_sim_info = self._get_sim_for_dialog()
        resolver = SingleSimResolver(initiator_sim_info)
        if self._sim_penalty:
            dialog = self.DAILY_COST_PROFIT_LOOP.penalty_included_tns(initiator_sim_info, resolver)
            additional_tokens = additional_tokens + (self._sim_penalty,)
        else:
            dialog = self.DAILY_COST_PROFIT_LOOP.no_penalty_tns(initiator_sim_info, resolver)
        dialog.show_dialog(additional_tokens=additional_tokens)
        self.reset_profit_loop_penalty()

    def deduct_costs(self, _) -> 'None':
        schedule = self.get_getaway_schedule()
        active_household = services.active_household()
        active_household_sims = set(active_household)
        all_sims_across_schedule = schedule.get_siminfos_in_all_time_slots()
        hh_members = all_sims_across_schedule.intersection(active_household_sims)
        npcs = all_sims_across_schedule.difference(active_household_sims)
        hh_sim_modifier = 1 + RentableZoneTuning.GETAWAY_MODIFIERS.household_sim_count_multiplier*len(hh_members)
        npc_sim_modifier = 1 - RentableZoneTuning.GETAWAY_MODIFIERS.npc_sim_count_multiplier*len(npcs)
        cost = self._lot_value*hh_sim_modifier*npc_sim_modifier*RentableZoneTuning.GETAWAY_MODIFIERS.rent_multiply
        additional_tokens = (cost, self._lot_value, len(all_sims_across_schedule))
        initiator_sim_info = self._get_sim_for_dialog()
        funds_removed = active_household.funds.try_remove(cost, reason=Consts_pb2.FUNDS_GETAWAY_COSTS, sim=initiator_sim_info.get_sim_instance())
        if funds_removed:
            resolver = SingleSimResolver(initiator_sim_info)
            dialog = self.DAILY_COST_PROFIT_LOOP.costs_tns(initiator_sim_info, resolver)
            dialog.show_dialog(additional_tokens=additional_tokens)
        else:
            self._insufficient_funds = True
            self.end_vacation()

    def penalize_profit_loop(self) -> 'None':
        self._sim_penalty += 1

    def reset_profit_loop_penalty(self) -> 'None':
        self._sim_penalty = 0

    def block_sim_from_rejoining(self, sim_id:'int') -> 'None':
        self._sim_id_blocklist.add(sim_id)

    def _ensure_full_tracking_data_is_available(self, sim_id:'int') -> 'None':
        for category in self._reward_trait_progress.keys():
            if sim_id not in self._reward_trait_progress[category].keys():
                self._reward_trait_progress[category][sim_id] = [False for _ in range(self.hour_offset_from_start + 1)]
            elif len(self._reward_trait_progress[category][sim_id]) != self.hour_offset_from_start + 1:
                missing_hours = self.hour_offset_from_start + 1 - len(self._reward_trait_progress[category][sim_id])
                self._reward_trait_progress[category][sim_id].extend([False for _ in range(missing_hours)])
        for challenge_guid in self._rule_hour_progression:
            if sim_id not in self._rule_hour_progression[challenge_guid].keys():
                self._rule_hour_progression[challenge_guid][sim_id] = 0

    def load_data(self, travel_group_proto:'TravelGroupData') -> 'None':
        super().load_data(travel_group_proto)
        if not self._sim_infos:
            return
        self._getaway_initiator_id = travel_group_proto.initiating_sim_id
        self._lot_value = travel_group_proto.lot_value
        if self.visible_on_calendar:
            calendar_service = services.calendar_service()
            if calendar_service is not None:
                calendar_service.mark_on_calendar(self)
        self.create_cost_profit_loop()
        self._send_travel_group_list()

    def _load_custom_travel_group(self, travel_group_proto:'TravelGroupData', reader:'Optional[DefaultPropertyStreamReader]') -> 'bool':
        super()._load_custom_travel_group(travel_group_proto, reader)
        if reader is None:
            return False
        self._household_id = reader.read_uint64(HOUSEHOLD_ID_TOKEN, 0)
        active_household_id = services.active_household_id()
        if self._household_id != active_household_id:
            self._shutting_down_from_alternate_household = True
            return False
        for sim_info in self._sim_infos:
            if sim_info.household_id == active_household_id:
                break
        else:
            self._shutting_down_from_alternate_household = True
            if self.GETAWAY_NO_SELECTABLE_SIM_NOTIFICATION:
                notification = self.GETAWAY_NO_SELECTABLE_SIM_NOTIFICATION(services.active_sim_info(), resolver=SingleSimResolver(services.active_sim_info()))
                notification.show_dialog()
            return False
        self._sim_id_blocklist = set(reader.read_uint64s(BLOCKLISTED_SIM_IDS_TOKEN, {}))
        self._duration = reader.read_uint32(DURATION_TOKEN, 0)
        self._start_time = DateAndTime(reader.read_uint64(START_TIME_TOKEN, 0))
        self._end_time = DateAndTime(reader.read_uint64(END_TIME_TOKEN, 0))
        self._recurring_days = reader.read_uint8s(RECURRING_DAYS_TOKEN, ())
        progression = reader.read_uint64s(REWARDS_PROGRESSION_TOKEN, [])
        if not progression:
            return False
        num_challenges = 0
        if self.GETAWAY_REWARDS is not None and self.GETAWAY_REWARDS.challenge_rewards is not None:
            num_challenges = len(self.GETAWAY_REWARDS.challenge_rewards.rule_reward_map.keys())
        num_categories = 0
        if self.GETAWAY_REWARDS is not None and self.GETAWAY_REWARDS.activity_rewards is not None:
            num_categories = len(self.GETAWAY_REWARDS.activity_rewards.activity_category_rewards.keys())
        default_participation_list = [False for _ in range(self.hour_offset_from_start + 1)]
        i = 0
        while i < len(progression):
            sim_id = progression[i]
            i += 1
            for j in range(num_challenges):
                challenge_guid = progression[i]
                challenge_progress = progression[i + 1]
                self._rule_hour_progression[challenge_guid][sim_id] = challenge_progress
                i += 2
            for k in range(num_categories):
                category = progression[i]
                category_progress = default_participation_list.copy()
                hour = 0
                while progression[i + 1 + hour] != MAX_UINT64:
                    category_progress[progression[i + 1 + hour]] = True
                    hour += 1
                self._reward_trait_progress[category][sim_id] = category_progress
                i += hour + 2
        for sim_info in services.active_household():
            sim_id = sim_info.sim_id
            self._ensure_full_tracking_data_is_available(sim_id)
            if self.GETAWAY_REWARDS.activity_rewards is not None:
                for category in self._reward_trait_progress:
                    if sim_id not in self._reward_trait_progress[category]:
                        self._reward_trait_progress[category][sim_id] = default_participation_list.copy()
            if self.GETAWAY_REWARDS.challenge_rewards is not None:
                for challenge_guid in self._rule_hour_progression:
                    if sim_id not in self._rule_hour_progression[challenge_guid]:
                        self._rule_hour_progression[challenge_guid][sim_id] = 0
        return True

    def _cleanup_custom_schedule_service_entry(self, stop_schedule:'bool'=False) -> 'None':
        custom_schedule_service = services.custom_schedule_service()
        custom_schedule_service.remove_scheduled_getaway(self.uid)
        if stop_schedule:
            custom_schedule_service.stop_active_schedule(from_getaway_teardown=True)

    def on_failure_to_load(self) -> 'None':
        self._cleanup_custom_schedule_service_entry()

    def save_data(self, travel_group_proto:'TravelGroupData') -> 'None':
        super().save_data(travel_group_proto)
        travel_group_proto.initiating_sim_id = self._getaway_initiator_id
        if self._lot_value is not None:
            travel_group_proto.lot_value = self._lot_value

    def _save_custom_travel_group(self, travel_group_proto:'TravelGroupData', writer:'sims4.PropertyStreamWriter') -> 'None':
        super()._save_custom_travel_group(travel_group_proto, writer)
        writer.write_uint64s(BLOCKLISTED_SIM_IDS_TOKEN, self._sim_id_blocklist)
        writer.write_uint64(HOUSEHOLD_ID_TOKEN, self._household_id)
        writer.write_uint32(DURATION_TOKEN, self._duration)
        writer.write_uint64(START_TIME_TOKEN, self._start_time.absolute_ticks())
        writer.write_uint64(END_TIME_TOKEN, self._end_time.absolute_ticks())
        writer.write_uint8s(RECURRING_DAYS_TOKEN, self._recurring_days)
        tracked_sim_ids = set()
        for category in self._reward_trait_progress:
            tracked_sim_ids.update(self._reward_trait_progress[category].keys())
        for rule in self._rule_hour_progression:
            tracked_sim_ids.update(self._rule_hour_progression[rule].keys())
        progression = []
        for sim_id in tracked_sim_ids:
            progression.append(sim_id)
            self._ensure_full_tracking_data_is_available(sim_id)
            for challenge in self.GETAWAY_REWARDS.challenge_rewards.rule_reward_map:
                sim_progression = self._rule_hour_progression[challenge.guid64][sim_id]
                progression.extend([challenge.guid64, sim_progression])
            for category in self.GETAWAY_REWARDS.activity_rewards.activity_category_rewards:
                progression.append(category)
                hours_participated = [index for (index, value) in enumerate(self._reward_trait_progress[category][sim_id]) if value is True]
                progression.extend(hours_participated)
                progression.append(MAX_UINT64)
        writer.write_uint64s(REWARDS_PROGRESSION_TOKEN, progression)

    def create_extend_vacation_dialog_msg(self) -> 'UI_pb2.ExtendVacation':
        msg = super().create_extend_vacation_dialog_msg()
        household = services.household_manager().get(self._household_id)
        if not household:
            logger.error('TravelGroupGetaway owning household_id {} is missing.', self._household_id, owner='jmoline')
        if household and self._zone_id == household.home_zone_id:
            msg.dialog_type = TravelGroup.EXTEND_VACATION_DIALOG_TYPE_GETAWAY_EARNINGS
        else:
            msg.dialog_type = TravelGroup.EXTEND_VACATION_DIALOG_TYPE_GETAWAY_RENTAL
        return msg

    def extend_vacation(self, duration_days:'int', cost:'int'=0) -> 'None':
        super().extend_vacation(duration_days, cost)
        getaway_player_facing_situations = services.get_zone_situation_manager().get_situations_by_type(self.get_situation_type())
        for situation in getaway_player_facing_situations:
            situation.add_situation_duration_change_op()

    def is_situation_running(self) -> 'bool':
        return True

    def get_source_uid(self) -> 'int':
        return self.uid

    def get_situation_type(self) -> 'Situation':
        return CustomScheduleTuning.SCHEDULE_PLAYER_FACING_SITUATION

    def get_situation_zone_id(self) -> 'int':
        return self._zone_id

    def get_creation_time(self) -> 'DateAndTime':
        return self._start_time

    def get_job_type_to_guest_infos(self) -> 'Iterator[SituationJob, List[SituationGuestInfo]]':
        return self._create_guest_list().job_type_to_guest_infos.items()

    def get_getaway_schedule(self) -> 'Optional[CustomSchedule]':
        custom_schedule_service = services.custom_schedule_service()
        return custom_schedule_service.get_planned_schedule(self.uid)

    def get_situation_duration_nights(self) -> 'Optional[int]':
        return self._duration

    def get_recurring_days(self) -> 'Tuple[int, ...]':
        return self._recurring_days

    def get_end_time(self) -> 'Optional[DateAndTime]':
        return self._end_time

    def create_calendar_entry(self) -> 'UI_pb2.CalendarEntry':
        calendar_entry = super().create_calendar_entry()
        schedule = self.get_getaway_schedule()
        if schedule and schedule.name:
            calendar_entry.getaway_name = schedule.name
        calendar_entry.getaway_duration = self._duration
        calendar_entry.getaway_recurring_days.extend(self.get_recurring_days())
        build_icon_info_msg(IconInfoData(icon_resource=CustomScheduleTuning.SCHEDULE_PLAYER_FACING_SITUATION.calendar_icon), None, calendar_entry.icon_info)
        return calendar_entry

