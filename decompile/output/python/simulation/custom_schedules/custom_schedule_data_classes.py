# Decompiled with unpyc3
from __future__ import annotations
import services
import sims4
from custom_schedules.custom_schedule_tuning import CustomScheduleTuning
from custom_schedules.custom_schedule_outfit_tuning import CustomScheduleNoOutfitSetting, CustomScheduleOutfitSetting, CustomScheduleStyleAndColorSetting, CustomScheduleUniformSetting, CustomScheduleCategorySetting
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from clubs.club_tuning import ClubInteractionGroup, ClubRuleCriteriaBase
    from custom_schedules.getaway_challenge_tuning import GetawayChallenge
    from filters.tunable import DynamicSimFilter, FilterResult
    from typing import List, Mapping, Optional, Set
import sims4.log
from clubs.club_tuning import ClubTunables
from dataclasses import dataclass, field
from distributor.rollback import ProtocolBufferRollback
from filters.tunable import ClubCriteriaFilterTerm
from protocolbuffers import CustomSchedule_pb2
logger = sims4.log.Logger('CustomScheduleService', default_owner='cparrish')

@dataclass
class ScheduleAssignmentData:
    __annotations__['display_name'] = 'str'
    __annotations__['sim_count'] = 'int'
    __annotations__['sim_criteria'] = 'Set[ClubRuleCriteriaBase]'
    __annotations__['behaviors'] = 'Set[ClubInteractionGroup]'
    __annotations__['outfit'] = 'any'
    __annotations__['sim_ids'] = 'Set[int]'
    __annotations__['is_immutable'] = 'bool'
    __annotations__['id'] = 'int'
    __annotations__['display_name_lockey'] = 'Optional[int]'
    __annotations__['is_new'] = 'bool'

    def fill_proto_msg(self, msg:'CustomSchedule_pb2.ScheduleAssignment', validate_sims:'bool'=False, time_slot_override:'Optional[TimeSlotAssignmentData]'=None) -> 'None':
        msg.name = self.display_name
        msg.sim_count = self.sim_count if self.sim_count else 0
        for criteria in self.sim_criteria:
            with ProtocolBufferRollback(msg.sim_criteria) as criteria_msg:
                criteria.save(criteria_msg)
        if time_slot_override is None or time_slot_override.has_behavior_override:
            for behavior in self.behaviors:
                with ProtocolBufferRollback(msg.assignment_behaviors) as behavior_msg:
                    behavior_msg.instance = behavior.guid64
        msg.is_immutable = self.is_immutable
        if validate_sims:
            for sim_id in self.sim_ids:
                if self.is_sim_still_valid(sim_id, not services.current_zone().is_in_build_buy, self.display_name):
                    msg.sim_ids.append(sim_id)
        else:
            msg.sim_ids.extend(self.sim_ids)
        msg.id = self.id
        msg.is_new = self.is_new
        if self.display_name_lockey is not None:
            msg.premade_name.hash = self.display_name_lockey
        if (time_slot_override is None or time_slot_override.has_outfit_override) and self.outfit is not None:
            self.outfit.populate_proto(msg.assignment_outfit)

    def to_proto_msg(self) -> 'CustomSchedule_pb2.ScheduleAssignment':
        msg = CustomSchedule_pb2.ScheduleAssignment()
        self.fill_proto_msg(msg)
        return msg

    @staticmethod
    def from_proto_msg(proto_msg:'CustomSchedule_pb2.ScheduleAssignment', clear_sim_ids:'bool'=False, force_mutable:'bool'=False) -> 'ScheduleAssignmentData':
        sim_criteria = set()
        for criteria_data in proto_msg.sim_criteria:
            (criteria, _) = ClubTunables.load_criteria_from_proto(criteria_data)
            criteria.for_custom_schedules = True
            if criteria is not None:
                sim_criteria.add(criteria)
        interaction_group_manager = services.get_instance_manager(sims4.resources.Types.CLUB_INTERACTION_GROUP)
        behaviors = set()
        for behavior in proto_msg.assignment_behaviors:
            behavior = interaction_group_manager.get(behavior.instance)
            if behavior is None:
                continue
            behaviors.add(behavior())
        outfit_setting = proto_msg.assignment_outfit.outfit_setting
        outfit_data = None
        if outfit_setting == CustomScheduleOutfitSetting.NO_OUTFIT:
            outfit_data = CustomScheduleNoOutfitSetting()
        elif outfit_setting == CustomScheduleOutfitSetting.CATEGORY:
            outfit_data = CustomScheduleCategorySetting(outfit_category=proto_msg.assignment_outfit.outfit_category)
        elif outfit_setting == CustomScheduleOutfitSetting.STYLE_COLOR:
            outfit_data = CustomScheduleStyleAndColorSetting(style=proto_msg.assignment_outfit.outfit_style, color=proto_msg.assignment_outfit.outfit_color, style_enabled=proto_msg.assignment_outfit.style_enabled, color_enabled=proto_msg.assignment_outfit.color_enabled)
        elif outfit_setting == CustomScheduleOutfitSetting.OVERRIDE:
            outfit_data = CustomScheduleUniformSetting(masculine_adult=None, masculine_child=None, feminine_adult=None, feminine_child=None, masculine_adult_mannequin=proto_msg.assignment_outfit.assignment_uniform_adult_male, masculine_child_mannequin=proto_msg.assignment_outfit.assignment_uniform_child_male, feminine_adult_mannequin=proto_msg.assignment_outfit.assignment_uniform_adult_female, feminine_child_mannequin=proto_msg.assignment_outfit.assignment_uniform_child_female)
        sim_ids = set(sim_id for sim_id in proto_msg.sim_ids) if not clear_sim_ids else set()
        is_immutable = False if force_mutable else proto_msg.is_immutable
        premade_name = proto_msg.premade_name.hash if proto_msg.premade_name.hash != 0 else None
        schedule_assignment_data = ScheduleAssignmentData(proto_msg.name, proto_msg.sim_count, sim_criteria, behaviors, outfit_data, sim_ids, is_immutable, proto_msg.id, premade_name, proto_msg.is_new)
        return schedule_assignment_data

    def get_dynamic_filter(self, getaway_challenges:'Optional[List[GetawayChallenge]]') -> 'DynamicSimFilter':
        criteria_filter_term = ClubCriteriaFilterTerm(minimum_filter_score=0, force_filter_term=True, criteria=self.sim_criteria, for_custom_schedules=True)
        if getaway_challenges is None:
            return CustomScheduleTuning.SCHEDULE_RANDOM_ATTENDEE_FILTER(filter_terms=(criteria_filter_term,))
        challenge_filter_terms = ()
        for challenge in getaway_challenges:
            filter_term = challenge.get_filter_term(self.id, self.display_name)
            if filter_term is not None:
                challenge_filter_terms += (filter_term,)
        filter_terms = challenge_filter_terms + (criteria_filter_term,)
        return CustomScheduleTuning.SCHEDULE_RANDOM_ATTENDEE_FILTER(filter_terms=filter_terms)

    def sims_passing_filter(self, sim_constraints:'Optional[Set[int]]', blocked_sim_ids:'Set[int]', gsi_source:'str', getaway_challenges:'List[GetawayChallenge]') -> 'FilterResult':
        filter_result = services.sim_filter_service().submit_filter(self.get_dynamic_filter(getaway_challenges), None, sim_constraints=sim_constraints, requesting_sim_info=services.active_sim_info(), blacklist_sim_ids=blocked_sim_ids, allow_yielding=False, gsi_source_fn=lambda : gsi_source)
        return filter_result

    def is_sim_still_valid(self, sim_id:'int', skip_filter_check:'bool', name:'str', getaway_challenges:'Optional[List[GetawayChallenge]]'=None) -> 'bool':
        sim_info_manager = services.sim_info_manager()
        sim_info = sim_info_manager.get(sim_id)
        if not (sim_info and sim_info.can_instantiate_sim):
            return False
        if skip_filter_check:
            return True
        dynamic_filter = self.get_dynamic_filter(getaway_challenges)
        return services.sim_filter_service().does_sim_match_filter(sim_id, sim_filter=dynamic_filter, requesting_sim_info=services.active_sim_info(), include_rabbithole_sims=True, gsi_source_fn=lambda : name if name else self.display_name)

@dataclass
class TimeSlotAssignmentData:
    __annotations__['id'] = 'int'
    __annotations__['assignment_overrides'] = 'ScheduleAssignmentData'
    __annotations__['has_behavior_override'] = 'bool'
    __annotations__['has_sim_overrides'] = 'bool'
    __annotations__['has_outfit_override'] = 'bool'
    __annotations__['has_count_override'] = 'bool'

    def fill_proto_msg(self, msg:'CustomSchedule_pb2.ScheduleTimeSlotAssignment') -> 'None':
        msg.assignment_id = self.id
        if self.assignment_overrides is not None and (self.has_behavior_override or (self.assignment_overrides.sim_ids or self.has_outfit_override) or self.has_count_override):
            self.assignment_overrides.fill_proto_msg(msg.assignment_overrides, time_slot_override=self)
        msg.has_behavior_override = self.has_behavior_override
        msg.has_sim_overrides = self.has_sim_overrides
        msg.has_outfit_override = self.has_outfit_override
        msg.has_count_override = self.has_count_override

    def to_proto_msg(self) -> 'CustomSchedule_pb2.ScheduleTimeSlotAssignment':
        msg = CustomSchedule_pb2.ScheduleTimeSlotAssignment()
        self.fill_proto_msg(msg)
        return msg

    @staticmethod
    def from_proto_msg(proto_msg:'CustomSchedule_pb2.ScheduleTimeSlotAssignment', clear_sim_ids:'bool', clear_current_sim_ids:'bool'=False, assignment_id_map:'Optional[Mapping[int, int]]'=None) -> 'TimeSlotAssignmentData':
        clear_sim_ids = clear_sim_ids or clear_current_sim_ids and not proto_msg.has_sim_overrides
        assignment_override = ScheduleAssignmentData.from_proto_msg(proto_msg.assignment_overrides, clear_sim_ids=clear_sim_ids)
        assignment_id = proto_msg.assignment_id
        if assignment_id_map and assignment_id in assignment_id_map:
            assignment_id = assignment_id_map[assignment_id]
        time_slot_assignment_data = TimeSlotAssignmentData(assignment_id, assignment_override, proto_msg.has_behavior_override, proto_msg.has_sim_overrides, proto_msg.has_outfit_override, proto_msg.has_count_override)
        return time_slot_assignment_data

@dataclass
class ScheduleTimeSlotData:
    __annotations__['start_time'] = 'int'
    __annotations__['scheduled_assignments'] = 'List[TimeSlotAssignmentData]'
    __annotations__['fallback_behavior'] = 'Optional[ClubInteractionGroup]'
    __annotations__['shuffled_behavior'] = 'Optional[ClubInteractionGroup]'

    def fill_proto_msg(self, msg:'CustomSchedule_pb2.ScheduleTimeSlot') -> 'None':
        msg.start_time = self.start_time
        for assignment in self.scheduled_assignments:
            with ProtocolBufferRollback(msg.assignments) as assignment_msg:
                assignment.fill_proto_msg(assignment_msg)
        if self.fallback_behavior is not None:
            msg.default_behavior.instance = self.fallback_behavior.guid64
        if self.shuffled_behavior is not None:
            msg.shuffled_behavior.instance = self.shuffled_behavior.guid64

    def to_proto_msg(self) -> 'CustomSchedule_pb2.ScheduleTimeSlot':
        msg = CustomSchedule_pb2.ScheduleTimeSlot()
        self.fill_proto_msg(msg)
        return msg

    @staticmethod
    def from_proto_msg(proto_msg:'CustomSchedule_pb2.ScheduleTimeSlot', clear_sim_ids:'bool', clear_current_sim_ids:'bool'=False, assignment_id_map:'Optional[Mapping[int, int]]'=None) -> 'ScheduleTimeSlotData':
        scheduled_assignments = []
        for assignment_proto in proto_msg.assignments:
            time_slot_assignment_data = TimeSlotAssignmentData.from_proto_msg(assignment_proto, clear_sim_ids, clear_current_sim_ids=clear_current_sim_ids, assignment_id_map=assignment_id_map)
            scheduled_assignments.append(time_slot_assignment_data)
        fallback_behavior = None
        if proto_msg.default_behavior is not None:
            interaction_group_manager = services.get_instance_manager(sims4.resources.Types.CLUB_INTERACTION_GROUP)
            fallback_behavior_tuning = interaction_group_manager.get(proto_msg.default_behavior.instance)
            if fallback_behavior_tuning is not None:
                fallback_behavior = fallback_behavior_tuning()
        shuffled_behavior = None
        if proto_msg.shuffled_behavior is not None:
            interaction_group_manager = services.get_instance_manager(sims4.resources.Types.CLUB_INTERACTION_GROUP)
            shuffled_behavior_tuning = interaction_group_manager.get(proto_msg.shuffled_behavior.instance)
            if shuffled_behavior_tuning is not None:
                shuffled_behavior = shuffled_behavior_tuning()
        return ScheduleTimeSlotData(proto_msg.start_time, scheduled_assignments, fallback_behavior, shuffled_behavior)

@dataclass
class GetawayChallengeGroupData:
    __annotations__['group_id'] = 'int'
    __annotations__['assignment_names'] = 'List[str]'
    __annotations__['assignment_ids_for_premades'] = 'List[int]'

@dataclass
class PreselectedGetawayChallengeData:
    __annotations__['challenge'] = 'int'
    __annotations__['challenge_groups'] = 'List[GetawayChallengeGroupData]'

    def fill_proto_msg(self, msg:'CustomSchedule_pb2.GetawaySelectedRule'):
        msg.rule_guid64 = self.challenge
        for group in self.challenge_groups:
            with ProtocolBufferRollback(msg.groups) as group_msg:
                group_msg.group_id = group.group_id
                if group.assignment_names:
                    group_msg.assignment_names.extend(group.assignment_names)
                if group.assignment_ids_for_premades:
                    group_msg.assignment_ids.extend(group.assignment_ids_for_premades)

    @staticmethod
    def from_proto_msg(proto_msg:'CustomSchedule_pb2.GetawaySelectedRule', assignment_id_map:'Optional[Mapping[int, int]]'=None) -> 'PreselectedGetawayChallengeData':
        challenge_groups = []
        for group_proto in proto_msg.groups:
            assignment_ids = list()
            if group_proto.assignment_ids:
                if assignment_id_map is not None:
                    for assignment_id in group_proto.assignment_ids:
                        if assignment_id in assignment_id_map:
                            assignment_ids.append(assignment_id_map[assignment_id])
                else:
                    assignment_ids.extend(group_proto.assignment_ids)
            assignment_names = list()
            if group_proto.assignment_names:
                assignment_names.extend(group_proto.assignment_names)
            group_data = GetawayChallengeGroupData(group_proto.group_id, assignment_names, assignment_ids)
            challenge_groups.append(group_data)
        return PreselectedGetawayChallengeData(proto_msg.rule_guid64, challenge_groups)

@dataclass
class CustomScheduleData:
    __annotations__['name'] = 'str'
    __annotations__['assignment_presets'] = 'List[ScheduleAssignmentData]'
    __annotations__['time_slots'] = 'List[ScheduleTimeSlotData]'
    __annotations__['is_immutable'] = 'bool'
    __annotations__['preselected_getaway_challenges'] = 'List[PreselectedGetawayChallengeData]'
    __annotations__['display_name_lockey'] = 'Optional[int]'
    __annotations__['use_current_track_values'] = 'bool'
    has_started = field(default=False)
    __annotations__['has_started'] = 'bool'

    def fill_proto_msg(self, msg:'CustomSchedule_pb2.CustomSchedule', validate_sims:'bool'=False) -> 'None':
        msg.name = self.name
        for schedule_assignment in self.assignment_presets:
            with ProtocolBufferRollback(msg.assignment_presets) as schedule_assignment_msg:
                schedule_assignment.fill_proto_msg(schedule_assignment_msg, validate_sims=validate_sims)
        for time_slot_data in self.time_slots:
            with ProtocolBufferRollback(msg.time_slots) as time_slot_msg:
                time_slot_data.fill_proto_msg(time_slot_msg)
        for getaway_challenge_data in self.preselected_getaway_challenges:
            with ProtocolBufferRollback(msg.rules) as getaway_challenge_msg:
                getaway_challenge_data.fill_proto_msg(getaway_challenge_msg)
        msg.is_immutable = self.is_immutable
        if self.display_name_lockey is not None:
            msg.premade_name.hash = self.display_name_lockey
        msg.has_started = self.has_started
        msg.use_current_track_values = self.use_current_track_values

    def to_proto_msg(self) -> 'CustomSchedule_pb2.CustomSchedule':
        msg = CustomSchedule_pb2.CustomSchedule()
        self.fill_proto_msg(msg)
        return msg

    @staticmethod
    def from_proto_msg(proto_msg:'CustomSchedule_pb2.CustomSchedule', clear_sim_ids:'bool'=False, force_mutable:'bool'=False, clear_current_sim_ids:'bool'=False, track_challenge_override:'bool'=None) -> 'CustomScheduleData':
        assignment_presets = []
        assignment_id_map = {}
        for assignment_proto in proto_msg.assignment_presets:
            assignment_data = ScheduleAssignmentData.from_proto_msg(assignment_proto, clear_sim_ids=clear_sim_ids)
            new_assignment_id = len(assignment_presets)
            assignment_id_map[assignment_data.id] = new_assignment_id
            assignment_data.id = new_assignment_id
            assignment_presets.append(assignment_data)
        time_slots = []
        for time_slots_proto in proto_msg.time_slots:
            time_slot_data = ScheduleTimeSlotData.from_proto_msg(time_slots_proto, clear_sim_ids, clear_current_sim_ids=clear_current_sim_ids, assignment_id_map=assignment_id_map)
            time_slots.append(time_slot_data)
        getaway_challenges = []
        for getaway_rules_proto in proto_msg.rules:
            getaway_challenge_data = PreselectedGetawayChallengeData.from_proto_msg(getaway_rules_proto, assignment_id_map=assignment_id_map)
            getaway_challenges.append(getaway_challenge_data)
        premade_name = proto_msg.premade_name.hash if proto_msg.premade_name.hash != 0 else None
        is_immutable = False if force_mutable else proto_msg.is_immutable
        has_started = proto_msg.has_started
        if track_challenge_override is not None:
            use_current_track_values = track_challenge_override
        else:
            use_current_track_values = proto_msg.use_current_track_values
        custom_schedule_data = CustomScheduleData(proto_msg.name, assignment_presets, time_slots, is_immutable, getaway_challenges, premade_name, use_current_track_values, has_started)
        return custom_schedule_data

    def check_for_problems(self) -> 'None':
        for time_slot_data in self.time_slots:
            for schedule_assignment in time_slot_data.scheduled_assignments:
                if schedule_assignment.id < 0 or schedule_assignment.id >= len(self.assignment_presets):
                    logger.error('CustomSchedule assignment {} in time slot {} references an invalid assignment preset.', schedule_assignment.id, time_slot_data.start_time, owner='jmoline')
                elif self.assignment_presets[schedule_assignment.id] is None:
                    logger.error('CustomSchedule assignment {} in time slot {} maps to a missing assignment preset.', schedule_assignment.id, time_slot_data.start_time, owner='jmoline')
                elif self.assignment_presets[schedule_assignment.id].id != schedule_assignment.id:
                    logger.error('CustomSchedule assignment {} in time slot {} incorrectly maps to assignment preset {}.', schedule_assignment.id, time_slot_data.start_time, self.assignment_presets[schedule_assignment.id].id, owner='jmoline')

