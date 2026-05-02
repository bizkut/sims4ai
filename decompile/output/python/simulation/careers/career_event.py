# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
from protocolbuffers import SimObjectAttributes_pb2
from careers.career_event_zone_director import CareerEventZoneDirector
from careers.career_event_zone_requirement import RequiredCareerEventZoneTunableVariant
from event_testing.resolver import SingleSimResolver
from event_testing.tests import TunableTestSet
from interactions.utils.loot import LootActions
from objects import ALL_HIDDEN_REASONS
from sims4.localization import TunableLocalizedStringFactory, LocalizationHelperTuning
from sims4.protocol_buffer_utils import has_field
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable, TunableReference, TunableTuple, TunableRange, TunableList
from tunable_multiplier import TunableMultiplier
from tunable_time import TunableTimeSpan
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
from venues.venue_service import ZoneDirectorRequestType, VenueService
from venues.weekly_schedule_zone_director import WeeklyScheduleZoneDirector
import build_buy
import enum
import services
import sims4
logger = sims4.log.Logger('Careers', default_owner='tingyul')

class MedalPayout(TunableTuple):

    def __init__(self, *args, **kwargs):
        super().__init__(work_performance=TunableMultiplier.TunableFactory(description="""
                Multiplier on the base full day work performance (tunable at
                CareerLevel -> Performance Metrics -> Base Performance).
                """), money=TunableMultiplier.TunableFactory(description="""
                Multiplier on full day pay, determined by hourly wage (tunable
                at Career Level -> Simoleons Per Hour), multiplied by work day
                length (tunable at Career Level -> Work Scheduler), modified by
                any additional multipliers (e.g. tuning on Career Level ->
                Simolean Trait Bonus, Career Track -> Overmax, etc.).
                """), text=TunableLocalizedStringFactory(description="""
                Text shown at end of event notification/dialog if the Sim
                finishes at this medal.
                
                0 param - Sim in the career
                """), additional_loots=TunableList(description="""
                Any additional loot needed on this medal payout. Currently, this
                is used to award additional drama nodes/dialogs on this level.
                """, tunable=TunableReference(description="""
                    The loot action applied.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), **kwargs)

class CareerEventState(enum.Int, export=False):
    CREATED = 0
    REQUESTED = 1
    RUNNING = 2
    STOPPED = 3

class CareerEvent(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CAREER_EVENT)):
    INSTANCE_TUNABLES = {'required_zone': RequiredCareerEventZoneTunableVariant(description="""
            The required zone for this career event (e.g. the hospital lot for
            a doctor career event). The Sim involved in this event will
            automatically travel to this zone at the beginning of the work
            shift. The Sim will in general be prohibited from leaving this zone
            without work -- the lone exception is the Sim is allowed to travel
            for a career sub-event (e.g. a detective Sim running a career event
            requiring the police station lot is allowed to initiate the sub-
            event of investigating the crime scene at a commercial lot).
            """), 'zone_director': OptionalTunable(description="""
            An optional zone director to apply to the zone the career event
            takes place.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ZONE_DIRECTOR), pack_safe=True, class_restrictions=(CareerEventZoneDirector, WeeklyScheduleZoneDirector))), 'scorable_situation': OptionalTunable(description="""
            A situation which the player must complete. Work performance for
            the Sim will depend on how much the Sim accomplishes. This should
            be enabled for main events and disabled for sub events. Example:
            
            Detective Career. The career event that starts at the beginning of
            the work shift, going to the police station, will have a scorable
            situation. The sub event to go to the crime scene will not, as the
            career event will not be scored against it.
            """, tunable=TunableTuple(situation=TunableReference(description="""
                    Situation which the Sim in the career event will be scored by.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), allow_none=True, class_restrictions=('CareerEventSituation',)), medal_payout_tin=MedalPayout(description="""
                    Work performance and money payout if scorable situation
                    ends with a tin medal.
                    """), medal_payout_bronze=MedalPayout(description="""
                    Work performance and money payout if scorable situation
                    ends with a bronze medal.
                    """), medal_payout_silver=MedalPayout(description="""
                    Work performance and money payout if scorable situation
                    ends with a silver medal.
                    """), medal_payout_gold=MedalPayout(description="""
                    Work performance and money payout if scorable situation
                    ends with a gold medal.
                    """), no_situation_payout=OptionalTunable(description="""
                    Work performance and money payout if scorable situation
                    is not tuned.
                    """, tunable=MedalPayout())), enabled_by_default=True, disabled_value=None, disabled_name='sub_event', enabled_name='main_event'), 'tests': TunableTestSet(description="""
            Tests for if this career event is available to the Sim
            ParticipantType.Actor.
            """), 'loot_on_request': TunableReference(description="""
            Loot applied when the career event is requested to start. Happens
            before traveling.
            
            Example 1: A detective is at home and goes to work. This loot
            applies while the detective is still on the home lot, right before
            the travel to the police station happens.
            
            Example 2: A detective at the police station travels to a crime
            scene. This loot for the crime scene sub event applies while the
            detective is still at the police station, right before the travel.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True), 'loot_on_start': TunableReference(description="""
            Loot applied when the career event starts. Happens after travel.
            
            Example 1: A detective is at home and goes to work. This loot 
            applies at the police station, right after traveling.
            
            Example 2: A detective at the police station travels to a crime
            scene. This loot for the crime scene sub event applies at the
            crime scene lot, right after traveling.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True), 'loots_on_end': TunableList(description="""
            Loots applied when the career event ends.
            """, tunable=TunableReference(description="""
                A loot applied when the career event ends.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), allow_none=True, pack_safe=True)), 'loots_on_cleanup': TunableList(description="""
            Loots that are applied after the career event has been completely shut down. Not the same as loot on end
            which is processed while shutting down. Loot on cleanup will happen after the loot on end.
            """, tunable=TunableReference(description="""
                A loot applied on cleanup of the career event.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), 'cooldown': TunableRange(description="""
            How many work days before this career event will be offered again.
            """, tunable_type=int, minimum=0, default=0), 'subvenue': OptionalTunable(description="""
            If enabled, the zones venue will be changed to the specified subvenue
            at the start of the event, and returned to the primary venue at the
            end of the event.  Returning to the primary venue at the end of the event
            will occur immediately if the zone is not currently the active zone,
            otherwise it will will be delayed by the specified time in order
            to give the player time to leave the lot prior to being hit by the
            venue change loadscreen.
            """, tunable=TunableTuple(venue=TunableReference(description="""
                    The subvenue to change to.
                    """, manager=services.get_instance_manager(sims4.resources.Types.VENUE)), delay=TunableTimeSpan(description="""
                    How long to delay the restoration to the default venue type as
                    long as the zone remains active.
                    """, default_hours=1))), 'end_of_day_reports': OptionalTunable(description="""
            This is the end of shift performance report for an active career. This will be built
            using a string from each of the Sims that happens to be in the same active career event
            that are ending their shift at the same time. A header will be displayed along with a 
            bulleted list of the performance of each Sim.
            """, tunable=TunableTuple(description="""
                The data used to form the end of career event performance string. This will show for
                all sims in an active career event that matches this career event and ending at the
                same time.
                """, notification=TunableUiDialogNotificationSnippet(description="""
                    The tuning for the actual notification that shows up.
    
                    In order to get the string that is built for the performances you need to use
                    token 0. {0.String} will get you the string with the header and the bulleted
                    list together.
                    """), leave_early_notification=OptionalTunable(description="""
                    Optional alternate version of the notification
                    for when the sim leaves early.
                    """, tunable=TunableUiDialogNotificationSnippet(description="""
                        The tuning for the notification that shows up when a sim leaves early.
    
                        Uses a single sim resolver, with the sim leaving early as the sim, so if no tokens are 
                        specified the first token is the sim. Also has the string that contains the performance 
                        bullet points as am additional token, e.g. The performance bullet points and header, 
                        (should you choose to include them) will be {1.String}.
                        """)), header_string=OptionalTunable(description="""
                    When enabled a header string will appear above the performance strings. This is
                    not the same as the Title of the Notification which appears at the top of the 
                    notification that appears.
                    """, tunable=TunableLocalizedStringFactory(description="""
                        The string to act as the header to the performance string. This won't change at
                        all based on the Sim, it will just be a summary for what the report means.
                        """)), performance_strings=TunableList(description="""
                    A List of tests and localized strings. The string associated with the first test
                    that passes for the Sim in the career event will be added to the end of day
                    reports to show the result of that Sim.
    
                    Token 0 is the Sim whose performance you are reporting.
                    """, tunable=TunableTuple(description="""
                        A pair of tests and a localized string. If the tests pass then the localized
                        string will be added to the performance string.
                        """, tests=TunableTestSet(description="""
                            These tests must pass for the asscoiated string to be shown. The tests run
                            with Actor as the Sim who is currently in the career event being tested.    
                            """), individual_string=TunableLocalizedStringFactory(description="""
                            The performance string for the Sim for today's shift in an active career.
                            """)))))}

    @classmethod
    def _verify_tuning_callback(cls) -> 'None':
        if cls.subvenue and VenueService.get_variable_venue_source_venue(cls.subvenue.venue) is None:
            logger.error("Career Event {} is using a subvenue {} that isn't part of a variable venue", cls, cls.subvenue.venue)

    def __init__(self, career):
        self._career = career
        self._required_zone_id = None
        self._event_situation_id = 0
        self._state = CareerEventState.CREATED
        self.end_of_day_results_reported = False
        self._temp_household_ids = None

    @property
    def sim_info(self):
        return self._career.sim_info

    @property
    def career(self):
        return self._career

    def on_career_event_requested(self):
        self._advance_state(CareerEventState.REQUESTED)
        self._required_zone_id = self.required_zone.get_required_zone_id(self.sim_info)
        if self.subvenue:
            venue_manager = services.get_instance_manager(sims4.resources.Types.VENUE)
            venue = venue_manager.get(build_buy.get_current_venue(self._required_zone_id))
            current_source_venue = VenueService.get_variable_venue_source_venue(venue)
            if current_source_venue is not VenueService.get_variable_venue_source_venue(self.subvenue.venue):
                logger.error('Career Event {} with sub venue {} attempting to start on invalid venue {}.', self, self.subvenue.venue, venue)
            else:
                services.get_career_service().start_career_event_subvenue(self, self._required_zone_id, self.subvenue.venue)
        if self.loot_on_request is not None:
            resolver = SingleSimResolver(self._career.sim_info)
            self.loot_on_request.apply_to_resolver(resolver)

    def on_career_event_start(self):
        self._advance_state(CareerEventState.RUNNING)
        if self.loot_on_start is not None:
            resolver = SingleSimResolver(self._career.sim_info)
            self.loot_on_start.apply_to_resolver(resolver)

    def on_career_event_stop(self):
        if self._state == CareerEventState.STOPPED:
            logger.error('Attempting to call on_career_event_stop on {} for a second time. This should not happen.Please look into what is having on_career_event_stop called for a second time on the event.', self)
            return
        if self.subvenue:
            services.get_career_service().stop_career_event_subvenue(self, self._required_zone_id, self.subvenue.delay)
        self._advance_state(CareerEventState.STOPPED)
        resolver = SingleSimResolver(self._career.sim_info)
        for loot in self.loots_on_end:
            if loot is not None:
                loot.apply_to_resolver(resolver)
        if self._temp_household_ids:
            for household_id in self._temp_household_ids:
                household = services.household_manager().get(household_id)
                if not household:
                    continue
                for sim_info in household:
                    sim = sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
                    if not sim:
                        continue
                    sim.schedule_destroy_asap(post_delete_func=lambda : services.get_culling_service().cull_household(household, is_important_fn=lambda _: False), source=self, cause='Sim culled.')
                    break
                else:
                    services.get_culling_service().cull_household(household, is_important_fn=lambda _: False)
            self._temp_household_ids = None
        venue_service = services.venue_service()
        curr_zone_director = venue_service.get_zone_director()
        if not (curr_zone_director and self.zone_director):
            return
        if self.zone_director.guid64 != curr_zone_director.guid64:
            return
        curr_zone_director.on_career_event_stop(self)
        if curr_zone_director.has_career_events():
            return self.loots_on_cleanup
        if not self._career.is_multi_sim_active:
            return self.loots_on_cleanup
        if type(curr_zone_director) is venue_service.active_venue.zone_director:
            return self.loots_on_cleanup
        new_zone_director = venue_service.active_venue.zone_director()
        venue_service.change_zone_director(new_zone_director, True)
        return self.loots_on_cleanup

    def request_zone_director(self):
        if self.zone_director is not None:
            zone_director = self.zone_director(career_event=self)
            venue_service = services.venue_service()
            prior_zone_director = venue_service.get_zone_director()
            if prior_zone_director is not None:
                if self.career.is_multi_sim_active and prior_zone_director.guid64 == zone_director.guid64:
                    prior_zone_director.add_career_event(self)
                    return
                venue_service.change_zone_director(zone_director, True)
                return
            if self.career.is_multi_sim_active:
                requested_zone_director = venue_service.get_requested_zone_director(zone_director)
                if requested_zone_director:
                    requested_zone_director.add_career_event(self)
                    return
            preserve_state = self._state >= CareerEventState.RUNNING
            venue_service.request_zone_director(zone_director, ZoneDirectorRequestType.CAREER_EVENT, preserve_state=preserve_state)

    def get_event_situation_id(self):
        return self._event_situation_id

    def set_event_situation_id(self, event_situation_id):
        self._event_situation_id = event_situation_id

    def get_required_zone_id(self):
        return self._required_zone_id

    def _advance_state(self, state):
        logger.assert_log(state > self._state, 'Going backwards when trying to advance state. Old: {}, New: {}', self._state, state)
        self._state = state

    def start_from_zone_spin_up(self):
        if self._state == CareerEventState.REQUESTED:
            self.on_career_event_start()

    def get_career_event_data_proto(self):
        proto = SimObjectAttributes_pb2.CareerEventData()
        proto.career_event_id = self.guid64
        proto.event_situation_id = self._event_situation_id
        if self._required_zone_id is not None:
            proto.required_zone_id = self._required_zone_id
        if self._temp_household_ids:
            proto.temp_household_ids.extend(self._temp_household_ids)
        proto.state = self._state
        return proto

    def load_from_career_event_data_proto(self, proto):
        self._event_situation_id = proto.event_situation_id
        if has_field(proto, 'required_zone_id'):
            self._required_zone_id = proto.required_zone_id
        if proto.temp_household_ids:
            self._temp_household_ids = set(proto.temp_household_ids)
        self._state = CareerEventState(proto.state)

    def get_end_of_day_result_string_for_active_career(self, sim_info):
        resolver = SingleSimResolver(sim_info)
        for entry in self.end_of_day_reports.performance_strings:
            if entry.tests.run_tests(resolver):
                return entry.individual_string

    def build_end_of_day_notification(self, sim_info, performance_strings, left_early):
        header_string = self.end_of_day_reports.header_string(sim_info) if self.end_of_day_reports.header_string is not None else None
        bulleted_list = LocalizationHelperTuning.get_bulleted_list(header_string, *performance_strings)
        if left_early and self.end_of_day_reports.leave_early_notification is not None:
            notification = self.end_of_day_reports.leave_early_notification(sim_info, resolver=SingleSimResolver(sim_info))
        else:
            notification = self.end_of_day_reports.notification(sim_info)
        notification.show_dialog(additional_tokens=(bulleted_list,))

    def make_sim_temporary(self, sim_info:'SimInfo') -> 'None':
        if len(sim_info.household) > 1:
            logger.error('Temporary sims should be the only sim in their household, but trying to make {} in {} temp.', sim_info, sim_info.household)
            return
        if not sim_info.household.hidden:
            logger.error('Temporary sims should be in hidden household but trying to make {} in {} temp.', sim_info, sim_info.household)
            return
        if self._temp_household_ids is None:
            self._temp_household_ids = set()
        self._temp_household_ids.add(sim_info.household_id)

