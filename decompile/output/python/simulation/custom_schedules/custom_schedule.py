# Decompiled with unpyc3
from __future__ import annotations
import clock
import itertools
import random
from autonomy.autonomy_modes import FullAutonomy
from autonomy.autonomy_request import AutonomyRequest, AutonomyPostureBehavior
from autonomy.settings import AutonomyRandomization
from clock import time_until_hour_of_day
from custom_schedules.custom_schedule_tuning import CustomScheduleTuning
from custom_schedules.getaway_challenge_tuning import GetawayChallenge
from custom_schedules.custom_schedule_data_classes import CustomScheduleData
from event_testing.resolver import SingleSimResolver
from interactions.aop import AffordanceObjectPair
from interactions.context import InteractionContext
from interactions.interaction_finisher import FinishingType
from interactions.priority import Priority
from objects import ALL_HIDDEN_REASONS_EXCEPT_UNINITIALIZED, ALL_HIDDEN_REASONS
from objects.components.types import WAITING_LINE_COMPONENT
from scheduling import Timeline
from sims.self_interactions import ForceChangeToCurrentOutfit
from sims4.log import Logger
from situations.bouncer.bouncer_types import BouncerRequestPriority, RequestSpawningOption
from situations.situation import Situation
from situations.situation_guest_list import SituationGuestList, SituationGuestInfo
from typing import TYPE_CHECKING
from custom_schedules.custom_schedule_data_classes import ScheduleTimeSlotData, TimeSlotAssignmentData
if TYPE_CHECKING:
    from clubs.club_tuning import ClubInteractionGroup
    from custom_schedules.custom_schedule_data_classes import ScheduleAssignmentData
    from custom_schedules.custom_schedule_outfit_tuning import _BaseCustomScheduleOutfit
    from custom_schedules.custom_schedule_preset_tuning import CustomSchedulePreset
    from date_and_time import DateAndTime, TimeSpan
    from interactions.base.interaction import Interaction
    from sims.household import Household
    from sims.outfits.outfit_enums import OutfitCategory
    from sims.sim import Sim
    from sims.sim_info import SimInfo
    from sims4.commands import Output
    from travel_group.travel_group import TravelGroup
    from travel_group.travel_group_getaway import TravelGroupGetaway
    from typing import Optional, Generator, List, Set, Tuple, Dict
import alarms
import elements
import services
import sims4.resources
from autonomy.autonomy_modifier import OffLotAutonomyRules
from buffs.buff import Buff
from business.business_enums import BusinessType
from date_and_time import create_time_span
from sims4.tuning.instances import create_tuning_blueprint_class
from singletons import DEFAULT
from statistics.static_commodity import SituationStaticCommodityData, StaticCommodity
from protocolbuffers import CustomSchedule_pb2
from protocolbuffers.FileSerialization_pb2 import TravelGroupData
logger = Logger('CustomSchedules', default_owner='cparrish')

class CustomSchedule:

    def __init__(self, custom_schedule_data:'CustomScheduleData', is_getaway=False, associated_sim_ids:'Optional[Set[int]]'=None) -> 'None':
        self._affordance_dirty_cache = dict()
        self.name = custom_schedule_data.name
        self.premade_name = custom_schedule_data.display_name_lockey
        self._assignment_presets = custom_schedule_data.assignment_presets
        self._getaway_challenges = []
        self._preselected_getaway_challenges = custom_schedule_data.preselected_getaway_challenges
        getaway_challenges_data = custom_schedule_data.preselected_getaway_challenges
        if getaway_challenges_data:
            challenge_instance_manager = services.get_instance_manager(sims4.resources.Types.GETAWAY_CHALLENGE)
            for getaway_challenge_data in getaway_challenges_data:
                linked_challenge = challenge_instance_manager.get(getaway_challenge_data.challenge)
                if any(linked_challenge.guid64 == challenge.guid64 for challenge in self._getaway_challenges):
                    logger.warn('Skipping loading duplicate getaway challenge {}.', linked_challenge.guid64)
                else:
                    self._getaway_challenges.append(linked_challenge(self, getaway_challenge_data.challenge_groups))
        self._time_slots = custom_schedule_data.time_slots
        self._is_immutable = custom_schedule_data.is_immutable
        self._is_getaway = is_getaway
        self.travel_group_id = 0
        self._alarm_handle = None
        self._active_time_slot = None
        self._associated_sim_ids = associated_sim_ids if associated_sim_ids else set()
        self._assignment_buff_and_commodities = dict()
        self._time_slot_buff_and_commodities = dict()
        self.background_situations = dict()
        self._has_started = custom_schedule_data.has_started
        self._use_current_track_values = custom_schedule_data.use_current_track_values
        self._clear_autonomy_requests()

    @property
    def has_started(self) -> 'bool':
        return self._has_started

    @property
    def use_current_track_values(self) -> 'bool':
        return self._use_current_track_values

    @property
    def active_time_slot(self) -> 'ScheduleTimeSlotData':
        return self._active_time_slot

    @property
    def is_getaway(self) -> 'bool':
        return self._is_getaway

    @property
    def getaway_travel_group(self) -> 'Optional[TravelGroupGetaway]':
        travel_group = services.travel_group_manager().get(self.travel_group_id)
        if travel_group is not None and travel_group.group_type == TravelGroupData.GROUPTYPE_GETAWAY:
            return travel_group

    @property
    def getaway_challenges(self) -> 'List[GetawayChallenge]':
        return self._getaway_challenges

    @property
    def assignment_presets(self) -> 'List[ScheduleAssignmentData]':
        return self._assignment_presets

    @property
    def associated_sim_ids(self) -> 'Set[int]':
        return self._associated_sim_ids

    @property
    def time_slots(self) -> 'List[ScheduleTimeSlotData]':
        return self._time_slots

    def is_schedule_preset(self, custom_schedule_preset:'CustomSchedulePreset') -> 'bool':
        if not self._is_immutable:
            return False
        return self.premade_name == custom_schedule_preset.name().hash

    def start(self, travel_group:'Optional[TravelGroup]'=None) -> 'None':
        if travel_group is not None:
            if travel_group.group_type != TravelGroupData.GROUPTYPE_GETAWAY:
                logger.error('Non-getaway travel group provided while starting CustomSchedule.', travel_group, owner='jmoline')
                return
            self._is_getaway = True
            self.travel_group_id = travel_group.uid
        else:
            self._is_getaway = False
            self.travel_group_id = 0
        services.sim_spawner_service().register_sim_spawned_callback(self.fixup_sim_for_timeslot)
        if self._alarm_handle is None:
            time_service = services.time_service()
            first_timespan = time_until_hour_of_day(time_service.sim_now, time_service.sim_now.hour() + 1) + create_time_span(minutes=10)
            self._alarm_handle = alarms.add_alarm(self, first_timespan, self._setup_time_slots, cross_zone=self._is_getaway, repeating=True, repeating_time_span=create_time_span(hours=1))
        self._setup_time_slots(None)
        if self._is_getaway:
            for getaway_challenge in self._getaway_challenges:
                getaway_challenge.on_getaway_start(not self._has_started)
            self.getaway_travel_group.assign_beds()
        business_service = services.business_service()
        if business_service is not None:
            business_manager = business_service.get_business_manager_for_zone()
            if business_manager and business_manager.is_open and business_manager.business_type == BusinessType.SMALL_BUSINESS:
                business_manager.set_open(False)
        self._has_started = True

    def shutdown(self, from_schedule_edit:'bool'=False) -> 'None':
        if self._is_getaway:
            for getaway_challenge in self._getaway_challenges:
                getaway_challenge.on_getaway_end()
        self._remove_old_buffs_and_commodities()
        for assignment in self._active_time_slot.scheduled_assignments:
            sim_ids_to_remove = list(assignment.assignment_overrides.sim_ids)
            for sim_id in sim_ids_to_remove:
                self.remove_sim_from_schedule(sim_id, from_schedule_edit=from_schedule_edit)
        alarms.cancel_alarm(self._alarm_handle)
        services.sim_spawner_service().unregister_sim_spawned_callback(self.fixup_sim_for_timeslot)
        self._clear_autonomy_requests()

    def _clear_autonomy_requests(self):
        self._time_slot_transition_sim_queue = []
        self._time_slot_transition_blacklist_objects = []
        self._autonomy_request = None
        self._backup_request = None

    def _start_sim_background_situation(self, sim_info:'SimInfo', from_newly_spawned:'bool'=False) -> 'bool':
        if self._is_getaway:
            traveled_to_zone_sims = services.sim_info_manager().get_traveled_to_zone_sim_infos()
            if not (not (sim_info in services.active_household() and sim_info.zone_id != services.current_zone_id()) or services.zone_spin_up_service().is_finished and services.custom_schedule_service().in_active_getaway_zone) and not (sim_info not in traveled_to_zone_sims and not from_newly_spawned):
                return False
        background_situation_id = self.background_situations.get(sim_info.sim_id)
        if background_situation_id and background_situation_id in services.get_zone_situation_manager():
            return True
        guest_list = SituationGuestList(invite_only=True)
        guest_list.add_guest_info(SituationGuestInfo(sim_info.sim_id, CustomScheduleTuning.SCHEDULE_SIMULATION_SITUATION.default_job(), RequestSpawningOption.DONT_CARE, BouncerRequestPriority.EVENT_VIP, expectation_preference=True))
        situation_manager = services.get_zone_situation_manager()
        situation_type = CustomScheduleTuning.SCHEDULE_SIMULATION_SITUATION
        background_situation_id = situation_manager.create_situation(situation_type, guest_list=guest_list, user_facing=False, spawn_sims_during_zone_spin_up=True)
        if background_situation_id:
            self.background_situations[sim_info.sim_id] = background_situation_id
        return True

    def add_sim_to_schedule(self, sim_id:'int', assignment:'TimeSlotAssignmentData') -> 'None':
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            logger.warn("Failed to add sim {} to the schedule. It's SimInfo doesn't exist.", sim_id)
            return
        assignment_index = None
        for (index, scheduled_assignment) in enumerate(self._active_time_slot.scheduled_assignments):
            if scheduled_assignment.id == assignment.id:
                assignment_index = index
                break
        self._active_time_slot.scheduled_assignments[assignment_index].assignment_overrides.sim_ids.add(sim_id)
        self._associated_sim_ids.add(sim_id)
        if self._is_getaway:
            for getaway_challenge in self._getaway_challenges:
                getaway_challenge.on_sim_added(sim_id, assignment)
        sim_info.register_for_outfit_changed_callback(self._on_outfit_changed)
        sim_instance = sim_info.get_sim_instance()
        custom_schedule_service = services.custom_schedule_service()
        if self._start_sim_background_situation(sim_info) and not (not custom_schedule_service.is_sim_suspended(sim_info) and not (sim_instance and not sim_instance.is_on_active_lot())):
            return_to_lot_affordance = CustomScheduleTuning.RETURN_TO_LOT_AFFORDANCE
            context = InteractionContext(sim_instance, InteractionContext.SOURCE_SCRIPT, Priority.High)
            sim_instance.push_super_affordance(return_to_lot_affordance, None, context)
        if sim_instance and self.is_getaway:
            custom_schedule_service.start_player_facing_getaway_situation(sim_instance)
        getaway_travel_group = self.getaway_travel_group
        if getaway_travel_group is not None:
            sim_info = services.sim_info_manager().get(sim_id)
            if not sim_info:
                logger.error('Failed to find sim info for id {} being added to CustomSchedule {}', sim_id, self)
            elif getaway_travel_group.can_add_to_travel_group(sim_info):
                getaway_travel_group.add_sim_info(sim_info)
            elif sim_info not in getaway_travel_group:
                logger.warn('Failed to add sim info for id {} to the TravelGroup {}.', sim_id, getaway_travel_group)

    def update_background_situation_job_title(self, sim_info:'SimInfo') -> 'None':
        sim_instance = sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS_EXCEPT_UNINITIALIZED)
        if sim_instance is None:
            return
        situation_manager = services.get_zone_situation_manager()
        background_situation = situation_manager.get_situations_sim_is_in_by_type(sim_instance, CustomScheduleTuning.SCHEDULE_SIMULATION_SITUATION)
        if background_situation:
            background_situation[0].update_job_headline(sim_instance, None)

    def stop_sim_background_situation(self, sim_info:'SimInfo', skip_kicking_off_lot:'bool'=False) -> 'None':
        if self._is_getaway and not services.custom_schedule_service().in_active_getaway_zone:
            return
        background_situation_id = self.background_situations.get(sim_info.sim_id)
        situation_manager = services.get_zone_situation_manager()
        if background_situation_id is not None:
            situation_manager.destroy_situation_by_id(background_situation_id)
            self.background_situations.pop(sim_info.sim_id)
        if skip_kicking_off_lot:
            return
        sim_instance = sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS_EXCEPT_UNINITIALIZED)
        if sim_instance and services.current_zone_id() != sim_info.household.home_zone_id and sim_info.household_id != services.active_household_id():
            situation_manager.make_sim_leave_now_must_run(sim_instance)

    def stop_sim_player_facing_getaway_situation(self, sim_info:'SimInfo') -> 'None':
        if not self._is_getaway:
            return
        sim_instance = sim_info.get_sim_instance()
        situation_manager = services.get_zone_situation_manager()
        player_facing_situations = situation_manager.get_situations_sim_is_in_by_type(sim_instance, CustomScheduleTuning.SCHEDULE_PLAYER_FACING_SITUATION)
        for player_facing_situation in player_facing_situations:
            situation_manager.destroy_situation_by_id(player_facing_situation.id)

    def _remove_from_getaway_travel_group(self, sim_info:'SimInfo') -> 'None':
        getaway_travel_group = self.getaway_travel_group
        if getaway_travel_group is not None and sim_info and sim_info in getaway_travel_group:
            getaway_travel_group.remove_sim_info(sim_info, destroy_on_empty=False, skip_remove_from_schedule=True)

    def remove_sim_from_schedule(self, sim_id:'int', skip_removing_from_active_time_slot:'bool'=False, decrement_sim_count:'bool'=False, blocklist_sim:'bool'=False, skip_outfit_spin=False, from_schedule_edit:'bool'=False) -> 'None':
        sim_info_manager = services.sim_info_manager()
        kicked_sim_info = sim_info_manager.get(sim_id)
        if kicked_sim_info is None:
            logger.warn("Failed to remove sim {} from it's simulation situation. It's SimInfo doesn't exist.", sim_id)
            return
        kicked_sim_info.unregister_for_outfit_changed_callback(self._on_outfit_changed)
        kicked_sim_info.appearance_tracker.remove_appearance_modifiers(services.custom_schedule_service().mannequin_id, source=self)
        assignment = self.get_sim_assignment_from_time_slot(sim_id) if not skip_removing_from_active_time_slot else None
        outfit_data = self._get_assignment_outfit_data(assignment) if assignment is not None else None
        if skip_removing_from_active_time_slot:
            previous_time_slot = self.get_previous_time_slot()
            previous_assignment_data = self.get_sim_assignment_from_time_slot(sim_id, previous_time_slot)
            outfit_data = self._get_assignment_outfit_data(previous_assignment_data)
        else:
            self._remove_old_buffs_and_commodities(sim_id_override=sim_id, from_time_slot_change=False)
        self._remove_outfit_modifiers(kicked_sim_info, outfit_data, skip_outfit_spin=skip_outfit_spin)
        if sim_id in self._associated_sim_ids:
            self._associated_sim_ids.remove(sim_id)
        if self._is_getaway:
            if not from_schedule_edit:
                self._remove_from_getaway_travel_group(kicked_sim_info)
                for getaway_challenge in self._getaway_challenges:
                    getaway_challenge.on_sim_removed(sim_id)
        if decrement_sim_count:
            assignment_preset = self._assignment_presets[assignment.id] if assignment is not None else None
            if assignment_preset is None:
                logger.error('Failed to find the assignment preset {} was in.', kicked_sim_info)
            assignment_preset.sim_count -= 1
            for time_slot in self._time_slots:
                for scheduled_assignment in time_slot.scheduled_assignments:
                    if scheduled_assignment.id != assignment_preset.id:
                        continue
                    if scheduled_assignment.has_count_override:
                        scheduled_assignment.assignment_overrides.sim_count -= 1
        if blocklist_sim:
            if not self._is_getaway:
                logger.error("We shouldn't be blocklisting sims outside of Getaways.")
            for time_slot in self._time_slots:
                for scheduled_assignment in time_slot.scheduled_assignments:
                    if sim_id in scheduled_assignment.assignment_overrides.sim_ids:
                        scheduled_assignment.assignment_overrides.sim_ids.remove(sim_id)
            for assignment_preset in self._assignment_presets:
                if sim_id in assignment_preset.sim_ids:
                    assignment_preset.sim_ids.remove(sim_id)
            getaway_travel_group = self.getaway_travel_group
            if getaway_travel_group is not None:
                getaway_travel_group.block_sim_from_rejoining(sim_id)
        if not from_schedule_edit:
            self.stop_sim_background_situation(kicked_sim_info)
            self.stop_sim_player_facing_getaway_situation(kicked_sim_info)
        if skip_removing_from_active_time_slot or blocklist_sim:
            return
        if assignment is not None:
            for scheduled_assignment in self._active_time_slot.scheduled_assignments:
                if scheduled_assignment.id == assignment.id and sim_id in scheduled_assignment.assignment_overrides.sim_ids:
                    scheduled_assignment.assignment_overrides.sim_ids.remove(sim_id)
                    break

    def prepopulate_for_planner(self, keep_assigned_sims=False, attempt_to_fill_household_member:'bool'=True) -> 'None':
        if not self.is_getaway:
            return
        if attempt_to_fill_household_member and not self._prefill_sim_into_schedule(services.active_sim_info()):
            self._prefill_household_sim_into_schedule(services.active_household())
        for assignment in self.assignment_presets:
            self._prefill_assignment_preset(assignment, keep_assigned_sims=keep_assigned_sims)
        self._associated_sim_ids = set()

    def get_sim_assignment_from_time_slot(self, target_sim_id:'int', time_slot:'Optional[ScheduleTimeSlotData]'=None) -> 'Optional[TimeSlotAssignmentData]':
        time_slot = time_slot or self._active_time_slot
        for assignment in time_slot.scheduled_assignments:
            if assignment.has_sim_overrides or len(assignment.assignment_overrides.sim_ids) > 0:
                if target_sim_id in assignment.assignment_overrides.sim_ids:
                    return assignment
                    assignment_preset = self._assignment_presets[assignment.id]
                    if target_sim_id in assignment_preset.sim_ids:
                        return assignment
            else:
                assignment_preset = self._assignment_presets[assignment.id]
                if target_sim_id in assignment_preset.sim_ids:
                    return assignment

    def get_siminfos_active_in_time_slot(self, time_slot:'Optional[ScheduleTimeSlotData]'=None, active_household_only:'Optional[bool]'=False) -> 'List[SimInfo]':
        time_slot = time_slot or self._active_time_slot
        sim_info_manager = services.sim_info_manager()
        sim_infos = []
        for time_slot_assignment in time_slot.scheduled_assignments:
            if time_slot_assignment.has_sim_overrides or len(time_slot_assignment.assignment_overrides.sim_ids) > 0:
                for sim_id in time_slot_assignment.assignment_overrides.sim_ids:
                    sim_info = sim_info_manager.get(sim_id)
                    if sim_info is not None:
                        sim_infos.append(sim_info)
            else:
                for sim_id in self.assignment_presets[time_slot_assignment.id].sim_ids:
                    sim_info = sim_info_manager.get(sim_id)
                    if sim_info is not None:
                        sim_infos.append(sim_info)
        if not active_household_only:
            return sim_infos
        active_household_sim_infos = set(services.active_household())
        available_household_sim_infos = active_household_sim_infos.intersection(sim_infos)
        return list(available_household_sim_infos)

    def get_siminfos_active_at_time(self, time:'DateAndTime', active_household_only:'bool'=False) -> 'List[SimInfo]':
        time_slot = self.get_time_slot_for_hour(time.hour())
        return self.get_siminfos_active_in_time_slot(time_slot, active_household_only=active_household_only)

    def get_siminfos_in_all_time_slots(self, active_household_only:'bool'=False) -> 'Set[SimInfo]':
        sim_infos = set()
        for time_slot in self._time_slots:
            sim_infos.update(self.get_siminfos_active_in_time_slot(time_slot, active_household_only=active_household_only))
        return sim_infos

    def get_first_time_slot_time_of_day(self) -> 'TimeSpan':
        return clock.interval_in_sim_hours(self._time_slots[0].start_time)

    def get_getaway_sims_of_interest(self) -> 'Set[SimInfo]':
        sims_of_interest = set()
        sim_info_manager = services.sim_info_manager()
        for associated_sim_id in self._associated_sim_ids:
            associated_sim_info = sim_info_manager.get(associated_sim_id)
            if associated_sim_info is not None and associated_sim_info.has_buff(CustomScheduleTuning.GETAWAY_SIMS_OF_INTEREST_BUFF):
                sims_of_interest.add(associated_sim_info)
        return sims_of_interest

    def get_getaway_elimination_candidates(self) -> 'Set[SimInfo]':
        elim_candidates = set()
        sim_info_manager = services.sim_info_manager()
        for associated_sim_id in self._associated_sim_ids:
            associated_sim_info = sim_info_manager.get(associated_sim_id)
            if associated_sim_info is not None and associated_sim_info.has_buff(CustomScheduleTuning.GETAWAY_ELIMINATION_CANDIDATE_BUFF):
                elim_candidates.add(associated_sim_info)
        return elim_candidates

    def get_previous_time_slot(self) -> 'ScheduleTimeSlotData':
        previous_time_slot = self._time_slots[-1]
        for time_slot in self._time_slots:
            if time_slot.start_time < self._active_time_slot.start_time:
                previous_time_slot = time_slot
            else:
                return previous_time_slot

    def get_time_slot_for_hour(self, hour:'int') -> 'ScheduleTimeSlotData':
        target_time_slot = self._time_slots[-1]
        for time_slot in self._time_slots:
            if hour >= time_slot.start_time:
                target_time_slot = time_slot
            else:
                break
        return target_time_slot

    def _set_active_time_slot(self) -> 'None':
        current_hour = services.time_service().sim_now.hour()
        self._active_time_slot = self.get_time_slot_for_hour(current_hour)

    def _get_assignment_outfit_data(self, assignment:'TimeSlotAssignmentData') -> '_BaseCustomScheduleOutfit':
        if assignment.has_outfit_override:
            return assignment.assignment_overrides.outfit
        return self._assignment_presets[assignment.id].outfit

    def _on_outfit_changed(self, sim_info:'SimInfo', outfit_category_and_index:'Tuple[OutfitCategory, int]', old_outofit_category_and_index:'Tuple[OutfitCategory, int]') -> 'None':
        assignment = self.get_sim_assignment_from_time_slot(sim_info.id)
        if assignment is None:
            sim_info.unregister_for_outfit_changed_callback(self._on_outfit_changed)
            self.stop_sim_background_situation(sim_info.id)
            self._remove_from_getaway_travel_group(sim_info)
            return
        outfit_data = self._get_assignment_outfit_data(assignment)
        outfit_data.apply_outfit(sim_info, outfit_category_and_index, old_outofit_category_and_index, services.custom_schedule_service().mannequin_id)

    def _on_outfit_removed(self, sim_info:'SimInfo', *_) -> 'None':
        sim_info.appearance_tracker.remove_appearance_modifiers(services.custom_schedule_service().mannequin_id, source=self)

    def _autofill_sims_for_time_slot(self, active_sim_info:'SimInfo', time_slot_assignment:'TimeSlotAssignmentData', used_sim_ids:'Set[int]') -> 'None':
        assignment_id = time_slot_assignment.id
        assignment_preset = self._assignment_presets[assignment_id]
        desired_sim_count = assignment_preset.sim_count if not time_slot_assignment.has_count_override else time_slot_assignment.assignment_overrides.sim_count
        assigned_sims = time_slot_assignment.assignment_overrides.sim_ids
        desired_sim_count -= len(assigned_sims)
        blocked_sims = used_sim_ids.copy()
        getaway_travel_group = self.getaway_travel_group
        if getaway_travel_group is not None:
            blocked_sims.update(getaway_travel_group.blocked_sims)
        dynamic_assignment_filter = assignment_preset.get_dynamic_filter(self.getaway_challenges)
        filter_result = services.sim_filter_service().submit_matching_filter(sim_filter=dynamic_assignment_filter, number_of_sims_to_find=desired_sim_count, requesting_sim_info=active_sim_info, allow_yielding=False, allow_instanced_sims=True, blacklist_sim_ids=blocked_sims, gsi_source_fn=lambda : self.name)
        if not filter_result:
            resolver = SingleSimResolver(active_sim_info)
            dialog = CustomScheduleTuning.NO_COMPATIBLE_SIMS_WITH_CRITERIA_TNS(active_sim_info, resolver)
            dialog.show_dialog(additional_tokens=(assignment_preset.display_name,))
            return
        random.shuffle(filter_result)
        filter_result.sort(key=lambda result: result.score, reverse=True)
        safe_range = min([desired_sim_count, len(filter_result)])
        assignment_preset = self._assignment_presets[time_slot_assignment.id]
        for i in range(safe_range):
            sim_id = filter_result[i].sim_info.id
            self.add_sim_to_schedule(filter_result[i].sim_info.id, assignment=time_slot_assignment)
            used_sim_ids.add(sim_id)
            if self._is_getaway:
                assignment_preset.sim_ids.add(sim_id)

    def _insert_into_preset(self, sim_info:'SimInfo', assignment_preset:'ScheduleAssignmentData') -> 'None':
        old_assignment_sim_ids = assignment_preset.sim_ids.copy()
        assignment_preset.sim_ids.add(sim_info.sim_id)
        if len(assignment_preset.sim_ids) > assignment_preset.sim_count:
            filter_result = assignment_preset.sims_passing_filter(old_assignment_sim_ids, self._associated_sim_ids, self.name, self.getaway_challenges)
            random.shuffle(filter_result)
            filter_result.sort(key=lambda result: result.score, reverse=True)
            assignment_preset.sim_ids.remove(filter_result[-1].sim_info.sim_id)
        self._associated_sim_ids.add(sim_info.sim_id)

    def _prefill_sim_into_schedule(self, sim_info:'SimInfo') -> 'bool':
        for assignment in self.assignment_presets:
            if sim_info.sim_id in assignment.sim_ids:
                if assignment.is_sim_still_valid(sim_info.id, False, self.name, self.getaway_challenges):
                    return True
                assignment.sim_ids.remove(sim_info.id)
        for assignment in self.assignment_presets:
            if not assignment.is_sim_still_valid(sim_info.id, False, self.name, self.getaway_challenges):
                continue
            self._insert_into_preset(sim_info, assignment)
            return True
        return False

    def _prefill_household_sim_into_schedule(self, household:'Household') -> 'None':
        for assignment in self.assignment_presets:
            household_sim_ids = {sim_info.id for sim_info in household}
            household_sim_results = assignment.sims_passing_filter(household_sim_ids, self._associated_sim_ids, self.name, self.getaway_challenges)
            if not household_sim_results:
                continue
            random.shuffle(household_sim_results)
            household_sim_results.sort(key=lambda result: result.score, reverse=True)
            self._insert_into_preset(household_sim_results[0].sim_info, assignment)
            return

    def _prefill_assignment_preset(self, assignment_preset:'ScheduleAssignmentData', keep_assigned_sims=False) -> 'None':
        if not keep_assigned_sims:
            for sim_id in assignment_preset.sim_ids.copy():
                if not self._is_sim_still_valid(sim_id, assignment_preset, False):
                    assignment_preset.sim_ids.remove(sim_id)
                else:
                    self._associated_sim_ids.add(sim_id)
        desired_count = assignment_preset.sim_count - len(assignment_preset.sim_ids)
        if CustomScheduleTuning.MAX_ROLE_COUNT_TO_PRE_FILL is not None:
            max_fill = CustomScheduleTuning.MAX_ROLE_COUNT_TO_PRE_FILL - len(assignment_preset.sim_ids)
            desired_count = min(desired_count, max_fill) if max_fill > 0 else 0
        if desired_count == 0:
            return
        filter_result = assignment_preset.sims_passing_filter(None, self._associated_sim_ids, self.name, self.getaway_challenges)
        if not filter_result:
            logger.info('Failed to find any sims to prefill for {} assignment in {}', assignment_preset.display_name, self.name)
            return
        random.shuffle(filter_result)
        filter_result.sort(key=lambda result: result.score, reverse=True)
        safe_range = min([desired_count, len(filter_result)])
        for i in range(safe_range):
            sim_id = filter_result[i].sim_info.id
            assignment_preset.sim_ids.add(sim_id)
            self._associated_sim_ids.add(sim_id)

    def get_static_commodity_list_for_sim(self, sim_info:'SimInfo') -> 'Optional[List[StaticCommodity]]':
        active_time_slot = self.get_time_slot_for_hour(services.time_service().sim_now.hour())
        time_slot_assignment = self.get_sim_assignment_from_time_slot(sim_info.id, active_time_slot)
        if time_slot_assignment is None:
            return
        static_commodities = []
        desired_encouragements = [self.get_encouragement_name(active_time_slot), self.get_encouragement_name(active_time_slot, assignment=time_slot_assignment)]
        for commodity in sim_info.static_commodity_tracker:
            if type(commodity).__name__ in desired_encouragements:
                static_commodities.append(commodity)
        return static_commodities

    def _generate_encouragement_buff_and_commodity(self, encouragement_name:'str', interaction_groups:'List[ClubInteractionGroup]', ad_data:'int') -> 'Tuple[Buff, any]':
        encouragement_commodity = type(encouragement_name, (StaticCommodity, object), {'ad_data': ad_data})
        for interaction_group in interaction_groups:
            for affordance in interaction_group:
                static_commodity_data = SituationStaticCommodityData(encouragement_commodity, 1)
                affordance.add_additional_static_commodity_data(static_commodity_data)
                if static_commodity_data in self._affordance_dirty_cache:
                    self._affordance_dirty_cache[static_commodity_data].append(affordance)
                else:
                    self._affordance_dirty_cache[static_commodity_data] = [affordance]
        tuning_blueprint_cls = create_tuning_blueprint_class(Buff)
        encouragement_buff = tuning_blueprint_cls(encouragement_name)
        encouragement_buff.visible = False
        return (encouragement_buff, encouragement_commodity)

    def _push_spin_into_current_outfit_interaction(self, sim:'Sim') -> 'None':
        if services.custom_schedule_service().is_sim_suspended(sim.sim_info):
            return
        sim.sim_info.set_outfit_dirty(sim.get_current_outfit()[0])
        change_outfit_context = InteractionContext(sim, InteractionContext.SOURCE_SCRIPT, Priority.High)
        return sim.push_super_affordance(ForceChangeToCurrentOutfit, None, change_outfit_context)

    def _remove_outfit_modifiers(self, sim_info:'SimInfo', outfit_data:'_BaseCustomScheduleOutfit', skip_outfit_spin:'Optional[bool]'=False) -> 'None':
        if outfit_data is not None and outfit_data.should_spin_into_outfit(sim_info):
            sim_info.register_for_outfit_changed_callback(self._on_outfit_removed)
            kicked_sim_instance = sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS_EXCEPT_UNINITIALIZED)
            if kicked_sim_instance is not None and not skip_outfit_spin:
                self._push_spin_into_current_outfit_interaction(kicked_sim_instance)
            else:
                sim_info.set_current_outfit(sim_info.get_current_outfit())

    def suspend_functionality_for_sim(self, sim_info:'SimInfo') -> 'None':
        time_slot_assignment = self.get_sim_assignment_from_time_slot(sim_info.id)
        if time_slot_assignment is None:
            return
        outfit_data = self._get_assignment_outfit_data(time_slot_assignment)
        self._remove_outfit_modifiers(sim_info, outfit_data)
        self._remove_old_buffs_and_commodities(sim_info.id, from_time_slot_change=False)
        self.stop_sim_background_situation(sim_info, skip_kicking_off_lot=True)

    def fixup_sim_for_timeslot(self, sim_instance:'Sim') -> 'None':
        sim_info = sim_instance.sim_info
        if sim_info.id not in self._associated_sim_ids:
            return
        time_slot_assignment = self.get_sim_assignment_from_time_slot(sim_info.id)
        if time_slot_assignment is None:
            sim_info.unregister_for_outfit_changed_callback(self._on_outfit_changed)
            self.stop_sim_background_situation(sim_info.id)
            self._remove_from_getaway_travel_group(sim_info)
            return
        self._start_sim_background_situation(sim_info, from_newly_spawned=True)
        self._apply_buffs_and_commodities(time_slot_assignment, sim_info)
        outfit_data = self._get_assignment_outfit_data(time_slot_assignment)
        if outfit_data.should_spin_into_outfit(sim_info) and services.current_zone().is_zone_running:
            current_outfit = sim_info.get_current_outfit()
            self._on_outfit_changed(sim_info, current_outfit, current_outfit)

    def _nuke_old_interactions(self, sim_instance:'Sim') -> 'bool':
        allowed_affordance_lists = list(self._get_assignment_affordances_gen(sim_id=sim_instance.id))
        active_slot_fallback_behavior = self._get_current_fallback_behavior()
        return_value = True
        for interaction in itertools.chain(reversed(list(sim_instance.queue)), list(sim_instance.si_state.all_si_gen())):
            if interaction.priority == Priority.Critical:
                return_value = False
            else:
                super_affordance = interaction.super_affordance
                if super_affordance.provided_posture_type is not None:
                    continue
                if interaction.affordance in CustomScheduleTuning.BLACKLIST_INTERACTIONS_FROM_GETAWAY_CANCEL:
                    return_value = False
                else:
                    interaction_type = interaction.affordance.get_interaction_type()
                    if any(interaction_type in affordance_list for affordance_list in allowed_affordance_lists) or active_slot_fallback_behavior is not None and interaction_type in active_slot_fallback_behavior:
                        return_value = False
                    elif super_affordance is not interaction_type and (any(super_affordance in affordance_list for affordance_list in allowed_affordance_lists) or active_slot_fallback_behavior is not None and super_affordance in active_slot_fallback_behavior):
                        return_value = False
                    else:
                        interaction.cancel(FinishingType.PRIORITY, cancel_reason_msg='incompatible interaction cancelled from Time Slot change.')
        return return_value

    def _setup_interactions_for_current_time_slot(self) -> 'None':
        sim_info_manager = services.sim_info_manager()
        while self._time_slot_transition_sim_queue:
            sim_info = sim_info_manager.get(self._time_slot_transition_sim_queue.pop())
            sim_instance = sim_info.get_sim_instance()
            if sim_instance and FullAutonomy.test(sim_instance, skip_pending_interactions=True):
                if sim_info in services.active_household() and sim_instance.is_player_active():
                    continue
                if self._nuke_old_interactions(sim_instance):
                    break
                    self._clear_autonomy_requests()
        else:
            self._clear_autonomy_requests()
            return
        self._autonomy_request = AutonomyRequest(sim_instance, autonomy_mode=FullAutonomy, static_commodity_list=self.get_static_commodity_list_for_sim(sim_info), is_script_request=True, ignored_object_list=self._time_slot_transition_blacklist_objects, posture_behavior=AutonomyPostureBehavior.IGNORE_SI_STATE, autonomy_mode_label_override='CustomScheduleRequest')
        backup_ignore_set = set(self._time_slot_transition_blacklist_objects)
        for block_sim_id in self._time_slot_transition_sim_queue:
            block_sim_info = sim_info_manager.get(block_sim_id)
            if block_sim_info is None:
                continue
            block_sim_instance = block_sim_info.get_sim_instance()
            if block_sim_instance is None:
                continue
            backup_ignore_set.add(block_sim_instance)
        self._backup_request = AutonomyRequest(sim_instance, autonomy_mode=FullAutonomy, is_script_request=True, ignored_object_list=self._time_slot_transition_blacklist_objects, posture_behavior=AutonomyPostureBehavior.IGNORE_SI_STATE, autonomy_mode_label_override='CustomScheduleBackupRequest')
        sim_instance.cancel_actively_running_full_autonomy_request(long_delay=True)
        timeline = services.time_service().sim_timeline
        timeline.schedule(elements.GeneratorElement(self._run_autonomy_request))

    def _run_autonomy_request(self, timeline:'Timeline') -> 'bool':
        autonomy_request = self._autonomy_request
        if autonomy_request.sim in self._time_slot_transition_blacklist_objects:
            self._setup_interactions_for_current_time_slot()
            return True
            yield
        selected_interaction = None
        if autonomy_request and autonomy_request.static_commodity_list and autonomy_request.sim and FullAutonomy.test(autonomy_request.sim, skip_pending_interactions=True):
            selected_interaction = yield from services.autonomy_service().find_best_action_gen(timeline, self._autonomy_request, randomization_override=AutonomyRandomization.DISABLED)
        if self._autonomy_request is not autonomy_request:
            if selected_interaction:
                selected_interaction.invalidate()
            return False
            yield
        if not selected_interaction:
            if self._backup_request and self._backup_request.sim and FullAutonomy.test(self._backup_request.sim, skip_pending_interactions=True):
                selected_interaction = yield from services.autonomy_service().find_best_action_gen(timeline, self._backup_request, randomization_override=AutonomyRandomization.DISABLED)
        if self._autonomy_request is not autonomy_request:
            if selected_interaction:
                selected_interaction.invalidate()
            return False
            yield
        if selected_interaction is not None:
            if autonomy_request.sim and FullAutonomy.test(autonomy_request.sim, skip_pending_interactions=True) and AffordanceObjectPair.execute_interaction(selected_interaction):
                self._time_slot_transition_blacklist_objects.append(autonomy_request.sim)
                target = selected_interaction.target
                if not target.has_component(WAITING_LINE_COMPONENT):
                    if selected_interaction.has_reserve_all or not target.parts:
                        self._time_slot_transition_blacklist_objects.append(target)
                    else:
                        parts = set(target.parts)
                        valid_part_count = 0
                        while parts:
                            current_part = parts.pop()
                            if current_part.supports_affordance(selected_interaction.affordance):
                                valid_part_count += 1
                                parts -= set(current_part.get_overlapping_parts())
                                if valid_part_count >= 2:
                                    break
                        if valid_part_count < 2:
                            self._time_slot_transition_blacklist_objects.append(target)
            else:
                selected_interaction.invalidate()
        self._setup_interactions_for_current_time_slot()
        return True
        yield

    def _fixup_assignment_for_time_slot(self, assignment:'TimeSlotAssignmentData', previous_time_slot:'Optional[ScheduleTimeSlotData]') -> 'None':
        assignment_affordances = list(self._get_assignment_affordances_gen(assignment=assignment))
        (assignment_buff, assignment_commodity) = self._generate_encouragement_buff_and_commodity(self.get_encouragement_name(self.active_time_slot, assignment), assignment_affordances, CustomScheduleTuning.SCHEDULE_ENCOURAGEMENT_AD_DATA) if len(assignment_affordances) != 0 else (None, None)
        self._assignment_buff_and_commodities[assignment.id] = (assignment_buff, assignment_commodity)
        sim_info_manager = services.sim_info_manager()
        custom_schedule_service = services.custom_schedule_service()
        for sim_id in assignment.assignment_overrides.sim_ids:
            sim_info = sim_info_manager.get(sim_id)
            if custom_schedule_service.is_sim_suspended(sim_info):
                continue
            self._apply_buffs_and_commodities(assignment, sim_info)
            sim_instance = sim_info.get_sim_instance()
            current_outfit_data = self._get_assignment_outfit_data(assignment)
            if previous_time_slot is None:
                if current_outfit_data.should_spin_into_outfit(sim_info):
                    if services.current_zone().is_zone_running and sim_instance is not None:
                        self._push_spin_into_current_outfit_interaction(sim_instance)
                    else:
                        current_outfit = sim_info.get_current_outfit()
                        self._on_outfit_changed(sim_info, current_outfit, current_outfit)
                        previous_assignment = self.get_sim_assignment_from_time_slot(sim_id, previous_time_slot)
                        previous_outfit_data = self._get_assignment_outfit_data(previous_assignment) if previous_assignment else None
                        if previous_outfit_data == current_outfit_data:
                            continue
                        if (previous_outfit_data is not None and previous_outfit_data.should_spin_into_outfit(sim_info) or current_outfit_data.should_spin_into_outfit(sim_info)) and sim_instance is not None:
                            self._push_spin_into_current_outfit_interaction(sim_instance)
            else:
                previous_assignment = self.get_sim_assignment_from_time_slot(sim_id, previous_time_slot)
                previous_outfit_data = self._get_assignment_outfit_data(previous_assignment) if previous_assignment else None
                if previous_outfit_data == current_outfit_data:
                    continue
                if (previous_outfit_data is not None and previous_outfit_data.should_spin_into_outfit(sim_info) or current_outfit_data.should_spin_into_outfit(sim_info)) and sim_instance is not None:
                    self._push_spin_into_current_outfit_interaction(sim_instance)

    def _is_sim_still_valid(self, sim_id:'int', assignment_preset:'ScheduleAssignmentData', skip_filter_check:'bool') -> 'bool':
        return assignment_preset.is_sim_still_valid(sim_id, skip_filter_check, self.name, self.getaway_challenges)

    def _ensure_required_sims(self, assignment:'TimeSlotAssignmentData', used_sim_ids:'Set[int]') -> 'None':
        assignment_preset = self._assignment_presets[assignment.id]
        required_sim_ids = assignment.assignment_overrides.sim_ids
        if not required_sim_ids:
            required_sim_ids = assignment_preset.sim_ids
        unspawnable_sims = set()
        for sim_id in required_sim_ids:
            if not self._is_sim_still_valid(sim_id, assignment_preset, self.is_getaway):
                unspawnable_sims.add(sim_id)
        required_sim_ids.difference_update(unspawnable_sims)
        available_sim_count_for_assignment = len(required_sim_ids)
        target_sim_count = assignment.assignment_overrides.sim_count if assignment.has_sim_overrides or assignment.has_count_override else self._assignment_presets[assignment.id].sim_count
        desired_to_add = target_sim_count - available_sim_count_for_assignment
        if desired_to_add < 0:
            sims_to_remove = -1*desired_to_add
            relevant_sim_ids = list(required_sim_ids)
            active_household_sim_ids = [sim_info.id for sim_info in services.active_household().sim_info_gen()]
            random.shuffle(relevant_sim_ids)
            relevant_sim_ids.sort(key=lambda x: x not in active_household_sim_ids)
            for _ in range(sims_to_remove):
                relevant_sim_ids.pop()
            required_sim_ids.intersection_update(set(relevant_sim_ids))
        for sim_id in required_sim_ids:
            self.add_sim_to_schedule(sim_id, assignment)
        used_sim_ids.update(required_sim_ids)

    def _ensure_correct_sim_count(self, assignment:'TimeSlotAssignmentData', active_sim_info:'SimInfo', previous_time_slot:'ScheduleTimeSlotData', used_sim_ids:'Set[int]') -> 'None':
        available_sim_count_for_assignment = len(assignment.assignment_overrides.sim_ids)
        target_sim_count = assignment.assignment_overrides.sim_count if assignment.has_count_override else self._assignment_presets[assignment.id].sim_count
        desired_to_add = target_sim_count - available_sim_count_for_assignment
        if desired_to_add <= 0:
            return
        extra_rollover_sims = []
        if previous_time_slot is not None:
            for previous_assignment in previous_time_slot.scheduled_assignments:
                if previous_assignment.id == assignment.id:
                    extra_rollover_sims = [sim_id for sim_id in previous_assignment.assignment_overrides.sim_ids if sim_id not in used_sim_ids]
                    break
        if desired_to_add > 0:
            active_household_sim_ids = [sim_info.id for sim_info in services.active_household().sim_info_gen()]
            random.shuffle(extra_rollover_sims)
            extra_rollover_sims.sort(key=lambda x: x in active_household_sim_ids)
            assignment_preset = self._assignment_presets[assignment.id]
            while extra_rollover_sims and desired_to_add > 0:
                sim_id = extra_rollover_sims.pop()
                if not self._is_sim_still_valid(sim_id, assignment_preset, self.is_getaway):
                    continue
                used_sim_ids.add(sim_id)
                self.add_sim_to_schedule(sim_id, assignment)
                desired_to_add -= 1
        if desired_to_add > 0:
            self._autofill_sims_for_time_slot(active_sim_info, assignment, used_sim_ids)

    def _update_affordance_cache(self) -> 'None':
        with services.object_manager().batch_commodity_flags_update():
            for affordance_list in self._affordance_dirty_cache.values():
                for affordance in affordance_list:
                    affordance.trigger_refresh_static_commodity_cache()

    def _remove_old_buffs_and_commodities(self, sim_id_override:'Optional[int]'=None, from_time_slot_change:'bool'=True) -> 'None':
        commodities = []
        sim_info_manager = services.sim_info_manager()
        time_slot = self.get_previous_time_slot() if from_time_slot_change else self._active_time_slot
        (time_slot_buff, time_slot_commodity) = self._time_slot_buff_and_commodities.get(time_slot.start_time, (None, None))
        if time_slot_commodity is not None:
            commodities.append(time_slot_commodity)
        old_fallback_behavior = self.get_fallback_behavior(time_slot)
        for assignment in time_slot.scheduled_assignments:
            sims_to_modify = assignment.assignment_overrides.sim_ids if assignment.assignment_overrides.sim_ids else self._assignment_presets[assignment.id].sim_ids
            if sim_id_override is not None:
                if sim_id_override not in sims_to_modify:
                    continue
            (assignment_buff, assignment_commodity) = self._assignment_buff_and_commodities.get(assignment.id, (None, None))
            if assignment_commodity is not None:
                commodities.append(assignment_commodity)
            for sim_id in sims_to_modify:
                sim_info = sim_info_manager.get(sim_id)
                sim_info.remove_buff_by_type(assignment_buff)
                sim_info.remove_buff_by_type(time_slot_buff)
                old_behaviors = assignment.assignment_overrides.behaviors.copy() if assignment.has_behavior_override else self._assignment_presets[assignment.id].behaviors.copy()
                if old_fallback_behavior:
                    old_behaviors.add(old_fallback_behavior)
                for behavior in old_behaviors:
                    buff = behavior.custom_schedule_enabled.additional_buff.buff_type
                    sim_info.remove_buff_by_type(buff)
        if not from_time_slot_change:
            return
        relevant_commodity_data = []
        for (static_commodity_data, affordance_list) in self._affordance_dirty_cache.items():
            if static_commodity_data.static_commodity in commodities:
                relevant_commodity_data.append(static_commodity_data)
                with services.object_manager().batch_commodity_flags_update():
                    for affordance in affordance_list:
                        affordance.remove_additional_static_commodity_data(static_commodity_data)
                        affordance.trigger_refresh_static_commodity_cache()
                break
        for commodity_data in relevant_commodity_data:
            self._affordance_dirty_cache.pop(commodity_data, None)

    def _apply_buffs_and_commodities(self, time_slot_assignment:'TimeSlotAssignmentData', sim_info:'SimInfo'):
        (assignment_buff, assignment_commodity) = self._assignment_buff_and_commodities.get(time_slot_assignment.id, (None, None))
        if assignment_buff is not None and assignment_commodity is not None:
            sim_info.add_buff(assignment_buff, additional_static_commodities_to_add=(assignment_commodity,))
        (time_slot_buff, time_slot_commodity) = self._time_slot_buff_and_commodities.get(self._active_time_slot.start_time, (None, None))
        if time_slot_buff is not None and time_slot_commodity is not None:
            sim_info.add_buff(time_slot_buff, additional_static_commodities_to_add=(time_slot_commodity,))
        behaviors = time_slot_assignment.assignment_overrides.behaviors.copy() if time_slot_assignment.has_behavior_override else self._assignment_presets[time_slot_assignment.id].behaviors.copy()
        fallback_behavior = self._get_current_fallback_behavior()
        if fallback_behavior is not None:
            behaviors.add(fallback_behavior)
        for behavior in behaviors:
            if behavior.custom_schedule_enabled is None:
                logger.error('The behavior {} is tuned to not be supported by CustomSchedules.', behavior)
            else:
                buff = behavior.custom_schedule_enabled.additional_buff.buff_type
                if buff is not None and not sim_info.has_buff(buff):
                    sim_info.add_buff_from_op(buff, buff_reason=behavior.custom_schedule_enabled.additional_buff.buff_reason)

    def _setup_time_slots(self, alarm_handle:'Optional[alarms.AlarmHandle]') -> 'None':
        travel_group = self.getaway_travel_group
        if travel_group is not None and alarm_handle is not None:
            travel_group.track_participating_sims()
        previous_time_slot = self._active_time_slot
        self._set_active_time_slot()
        if previous_time_slot == self._active_time_slot and alarm_handle is not None:
            return
        if previous_time_slot is not None:
            self._remove_old_buffs_and_commodities()
        active_slot_fallback_behavior = self._get_current_fallback_behavior()
        (time_slot_buff, time_slot_commodity) = self._generate_encouragement_buff_and_commodity(self.get_encouragement_name(self._active_time_slot), [active_slot_fallback_behavior], CustomScheduleTuning.SCHEDULE_DEFAULT_BEHAVIOR_ENCOURAGEMENT_AD_DATA) if active_slot_fallback_behavior is not None else (None, None)
        self._time_slot_buff_and_commodities[self._active_time_slot.start_time] = (time_slot_buff, time_slot_commodity)
        active_sim_info = services.active_sim_info()
        used_sim_ids = set()
        for assignment in self._active_time_slot.scheduled_assignments:
            self._ensure_required_sims(assignment, used_sim_ids)
        for assignment in self._active_time_slot.scheduled_assignments:
            self._ensure_correct_sim_count(assignment, active_sim_info, previous_time_slot, used_sim_ids)
            self._fixup_assignment_for_time_slot(assignment, previous_time_slot)
        sim_info_manager = services.sim_info_manager()
        for sim_id in self._associated_sim_ids.copy():
            if sim_id not in used_sim_ids:
                self.remove_sim_from_schedule(sim_id, skip_removing_from_active_time_slot=True)
            elif alarm_handle:
                sim_info = sim_info_manager.get(sim_id)
                self.update_background_situation_job_title(sim_info)
        self._update_affordance_cache()
        if travel_group is not None:
            travel_group.refresh_affordance_goals(self)
        self._clear_autonomy_requests()
        if alarm_handle is None:
            sim_info_manager = services.sim_info_manager()
            for sim_id in self.associated_sim_ids:
                sim_info = sim_info_manager.get(sim_id)
                sim_instance = sim_info.get_sim_instance()
                if sim_instance and len(sim_instance.queue) == 0:
                    self._time_slot_transition_sim_queue.append(sim_id)
        else:
            self._time_slot_transition_sim_queue = list(self.associated_sim_ids.copy())
        if self._time_slot_transition_sim_queue:
            self._setup_interactions_for_current_time_slot()

    def get_encouragement_name(self, schedule_time_slot_data:'ScheduleTimeSlotData', assignment:'Optional[TimeSlotAssignmentData]'=None) -> 'str':
        if assignment is not None:
            encouragement_name = '{}_{}_Encouragement_{}'.format(self.name, schedule_time_slot_data.start_time, assignment.id)
        else:
            encouragement_name = '{}_{}_Encouragement'.format(self.name, schedule_time_slot_data.start_time)
        return encouragement_name

    def _get_assignment_affordances_gen(self, sim_id:'Optional[int]'=None, assignment:'Optional[TimeSlotAssignmentData]'=None) -> 'Generator[ClubInteractionGroup]':
        time_slot_assignment = assignment or self.get_sim_assignment_from_time_slot(sim_id)
        if not time_slot_assignment:
            return
        if time_slot_assignment.has_behavior_override:
            yield from time_slot_assignment.assignment_overrides.behaviors
        else:
            yield from self._assignment_presets[time_slot_assignment.id].behaviors

    def get_sim_assignment_affordances_gen(self, sim_id:'int') -> 'Generator[ClubInteractionGroup]':
        default_behavior = self._get_current_fallback_behavior()
        if default_behavior:
            yield default_behavior
        yield from self._get_assignment_affordances_gen(sim_id)

    @staticmethod
    def _get_multiplier(interaction:'Interaction', for_assignment:'bool'=False) -> 'float':
        default_multiplier = CustomScheduleTuning.SCHEDULE_ENCOURAGEMENT_MULTIPLIER if for_assignment else CustomScheduleTuning.SCHEDULE_ENCOURAGEMENT_FALLBACK_ACTION_MULTIPLIER
        if interaction.affordance.is_super:
            return default_multiplier
        return CustomScheduleTuning.SCHEDULE_ENCOURAGEMENT_SUBACTION_MULTIPLIER

    def get_interaction_score_multiplier(self, interaction:'Interaction', sim:'Sim') -> 'float':
        active_slot_fallback_behavior = self._get_current_fallback_behavior()
        interaction_type = interaction.affordance.get_interaction_type()
        interaction_in_fallback = active_slot_fallback_behavior is not None and interaction_type in active_slot_fallback_behavior
        if sim.id not in self._associated_sim_ids:
            getaway_travel_group = self.getaway_travel_group
            if getaway_travel_group is not None and services.current_zone_id() != getaway_travel_group.zone_id:
                return 1.0
            if not sim.is_on_active_lot():
                return 1.0
            autonomy_type = sim.get_off_lot_autonomy_rule().rule
            if autonomy_type != OffLotAutonomyRules.DEFAULT and autonomy_type != OffLotAutonomyRules.UNLIMITED and autonomy_type != OffLotAutonomyRules.ON_LOT_ONLY:
                return 1.0
            elif interaction_in_fallback:
                return CustomSchedule._get_multiplier(interaction)
            return 1.0
        if any(interaction_type in affordance_list for affordance_list in self._get_assignment_affordances_gen(sim_id=sim.id)):
            return CustomSchedule._get_multiplier(interaction, for_assignment=True)
        elif interaction_in_fallback:
            return CustomSchedule._get_multiplier(interaction)
        return 1.0

    def insert_sim_id_into_override(self, assignment_id:'int', sim_id:'int', output:'Output') -> 'None':
        assignment = self._assignment_presets[assignment_id] if len(self._assignment_presets) - 1 > assignment_id else None
        if assignment is None:
            output("Failed to insert sim into assignment id {}. The requested id does not exist in the schedule's presets.")
            return
        assignment.sim_ids.add(sim_id)
        self._associated_sim_ids.add(sim_id)
        output('Inserted sim {} into assignment preset ID {}'.format(sim_id, assignment_id))

    def _get_current_fallback_behavior(self) -> 'Optional[ClubInteractionGroup]':
        return self.get_fallback_behavior(self._active_time_slot)

    def get_fallback_behavior(self, time_slot:'ScheduleTimeSlotData') -> 'Optional[ClubInteractionGroup]':
        if time_slot.shuffled_behavior:
            return time_slot.shuffled_behavior
        return time_slot.fallback_behavior

    def set_activity_shuffle(self, time_slot_i:'int', activity:'ClubInteractionGroup') -> 'None':
        self._time_slots[time_slot_i].shuffled_behavior = activity

    def clear_activity_shuffles(self) -> 'None':
        for time_slot in self._time_slots:
            time_slot.shuffled_behavior = None

    def get_proto_msg(self) -> 'CustomSchedule_pb2.CustomSchedule':
        persisted_started_value = self._has_started if self._is_getaway else False
        custom_schedule_data = CustomScheduleData(self.name, self._assignment_presets, self._time_slots, self._is_immutable, self._preselected_getaway_challenges, self.premade_name, self.use_current_track_values, persisted_started_value)
        msg = CustomSchedule_pb2.CustomSchedule()
        custom_schedule_data.fill_proto_msg(msg)
        return msg

