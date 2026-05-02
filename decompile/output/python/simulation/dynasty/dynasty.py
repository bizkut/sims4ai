# Decompiled with unpyc3
from __future__ import annotations
import telemetry_helper
from collections import defaultdict
import enum
from buffs.buff import Buff
from clubs.club_tuning import ClubRule, ClubRuleEncouragementStatus
from careers.career_enums import CareerPanelType
from distributor.ops import GenericProtocolBufferOp, SetDynastyNameDescriptionKey
from distributor.system import Distributor
from bucks.dynasty_bucks_tracker import DynastyBucksTracker
from dynasty.dynasty_enums import RemoveMemberReason
from event_testing.test_events import TestEvent
from protocolbuffers import UI_pb2
from distributor.shared_messages import build_icon_info_msg
from protocolbuffers import DistributorOps_pb2
from distributor.shared_messages import IconInfoData, create_icon_info_msg
import id_generator
import services
import sims4
from dynasty.dynasty_tunings import DynastyTunables
from event_testing.resolver import SingleSimResolver, DoubleSimResolver
from sims4 import protocol_buffer_utils, math
from sims4.localization import LocalizationHelperTuning
from sims4.tuning.instances import create_tuning_blueprint_class
from singletons import DEFAULT
from statistics.skill import SkillLevelType
from statistics.static_commodity import SituationStaticCommodityData
from typing import TYPE_CHECKING
from distributor.rollback import ProtocolBufferRollback
if TYPE_CHECKING:
    from interactions.base.interaction import Interaction
    from sims.sim_info import SimInfo
    from sims.sim_info_manager import SimInfoManager
    from typing import *
logger = sims4.log.Logger('Dynasty')
TELEMETRY_GROUP_DYNASTY = 'DYNA'
TELEMETRY_HOOK_DYNASTY_CREATE = 'STRT'
TELEMETRY_HOOK_DYNASTY_EDIT = 'EDIT'
TELEMETRY_HOOK_DYNASTY_HEIR = 'HEIR'
TELEMETRY_HOOK_DYNASTY_HEAD_TRANSFER = 'TRSF'
TELEMETRY_HOOK_DYNASTY_ALLIANCE = 'ALLI'
TELEMETRY_HOOK_DYNASTY_RIVALRY = 'RIVA'
TELEMETRY_FIELD_DYNASTY_ID = 'dyid'
TELEMETRY_FIELD_DYNASTY_TYPE = 'type'
TELEMETRY_FIELD_DYNASTY_VALUES = 'dval'
TELEMETRY_FIELD_DYNASTY_MEMBER_COUNT = 'sims'
TELEMETRY_FIELD_DYNASTY_RANK = 'rank'
TELEMETRY_FIELD_OTHER_DYNASTY_ID = 'dyix'
TELEMETRY_FIELD_NEW_HEAD_REASON = 'resn'
dynasty_telemetry_writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_DYNASTY)

class DynastyMessageType(enum.Int, export=False):
    ADD = 0
    REMOVE = 1
    UPDATE = 2
    UPDATE_MEMBERS_RANK = 3

class DynastyMemberPoses(enum.Int):
    FORMAL_STANDING = 0
    CEREBRAL = 1
    ECCENTRIC = 2
    EXTROVERT = 3
    FLIRTY = 4
    ADVENTUROUS = 5
    REBELLIOUS = 6
    SHAMEFUL = 7
    UNCOMFORTABLE = 8

class DynastyMemberData:

    def __init__(self):
        self.prestige = []
        self.dynasty_rank = 1
        self.add_new_day_record()

    def add_new_day_record(self):
        self.prestige.append(0)

    def update_current_day_prestige(self, value:'float'):
        if len(self.prestige) != 0:
            self.prestige[-1] += value

    def get_current_day_prestige(self):
        return self.prestige[-1]

    def get_total_prestige(self):
        return sum(self.prestige)

    def get_prestige_days(self, number_days):
        return sum(self.prestige[:number_days])

    def remove_oldest_data(self):
        if len(self.prestige) > DynastyTunables.DAYS_UNITY_AND_PRESTIGE_ACCUMULATED_INDIVIDUAL:
            del self.prestige[0]

    def save_data(self, dynasty_member_data, sim_info:'SimInfo'):
        dynasty_member_data.prestige.extend(self.prestige)
        dynasty_member_data.dynasty_rank = self.dynasty_rank
        if sim_info is not None:
            dynasty_member_data.is_black_sheep = DynastyTunables.BLACK_SHEEP_TRAIT is not None and sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT)

    def load_data(self, dynasty_member_data):
        if hasattr(dynasty_member_data, 'prestige'):
            self.prestige = list(dynasty_member_data.prestige)
            if len(self.prestige) == 0:
                self.prestige = [0]
        else:
            self.prestige = [0]
        self.dynasty_rank = dynasty_member_data.dynasty_rank

class Dynasty:

    def __init__(self, dynasty_id=None):
        self.id = dynasty_id or id_generator.generate_object_id()
        self.name = ''
        self.description = ''
        self._icon = None
        self._icon_background = None
        self._head_sim_id = 0
        self._heir_sim_id = 0
        self._members = {}
        self._values = {}
        self._alliances = set()
        self._rivalries = set()
        self.bucks_tracker = DynastyBucksTracker(self)
        self._name_description_key = None
        self._aligned_buffs = {}
        self._misaligned_buffs = {}
        self._trait_encouragement_modifier = defaultdict(lambda : defaultdict(lambda : [int]))
        self._aligned_activities = {}
        self._misaligned_activities = {}
        self.dynasty_value_interacton_prestige_rewards = defaultdict(lambda : int)
        self._affordance_dirty_cache = set()
        self.child_or_older_member_count = 0
        self.has_active_household_members = False
        self._total_prestige = 0

    def update_from_data(self, dynasty_data, from_existing_dynasty=False, pre_made_dynasty=False) -> 'None':
        icon_from_ui = sims4.resources.get_key_from_protobuff(dynasty_data.icon)
        icon_background_from_ui = sims4.resources.get_key_from_protobuff(dynasty_data.icon_background)
        self.name = dynasty_data.name
        self.description = dynasty_data.description
        self._icon = icon_from_ui
        self._icon_background = icon_background_from_ui
        is_founding_dynasty = dynasty_data.dynasty_id == 0
        self._load_dynasty_values(dynasty_data, is_founding_dynasty=is_founding_dynasty)
        dynasty_service = services.dynasty_service()
        old_dynasty_head = dynasty_service.get_sim_dynasty(dynasty_data.head_sim_id)
        old_dynasty_spouse = dynasty_service.get_sim_dynasty(dynasty_data.spouse_sim_id)
        self.update_members(dynasty_data, from_existing_dynasty)
        if is_founding_dynasty:
            self.found_dynasty(dynasty_data.head_sim_id, dynasty_data.spouse_sim_id, dynasty_data.heir_sim_id, old_dynasty_head, old_dynasty_spouse, pre_made_dynasty=pre_made_dynasty)
        else:
            if self._head_sim_id != dynasty_data.head_sim_id:
                self.set_head(dynasty_data.head_sim_id)
            if self._heir_sim_id != dynasty_data.heir_sim_id:
                self.set_heir(dynasty_data.heir_sim_id, dynasty_founded=dynasty_data.dynasty_id != 0)
        if protocol_buffer_utils.has_field(dynasty_data, 'bucks_data'):
            self.bucks_tracker.load_data(dynasty_data)
        self.update_affordance_cache()
        self.distribute_dynasty_msg(DynastyMessageType.UPDATE)

    def update_members(self, dynasty_data, from_existing_dynasty=False) -> 'None':
        sim_info_manager = services.sim_info_manager()
        updated_members = [sim_info_manager.get(member_id) for member_id in dynasty_data.members]
        updated_member_ids = [sim.sim_id for sim in updated_members]
        dynasty_service = services.dynasty_service()
        for existing_member in tuple(self._members):
            if existing_member not in updated_member_ids:
                self.remove_member(existing_member, remove_reason=RemoveMemberReason.KICKED_OUT)
        for updated_member in updated_members:
            if from_existing_dynasty and dynasty_service.is_sim_in_dynasty(updated_member.sim_id):
                existing_dynasty = dynasty_service.get_sim_dynasty(updated_member.sim_id)
                if existing_dynasty:
                    dynasty_service.remove_member_from_dynasty(existing_dynasty.id, updated_member.sim_id, update_client=True)
            if updated_member.sim_id not in self._members:
                self.add_member(updated_member, dynasty_founded=dynasty_data.dynasty_id != 0)
            else:
                self.add_encouragement_buffs(updated_member.sim_id)

    def update_telemetry_event(self) -> 'None':
        with telemetry_helper.begin_hook(dynasty_telemetry_writer, TELEMETRY_HOOK_DYNASTY_EDIT, sim_info=self.get_head_sim_info()) as hook:
            hook.write_int(TELEMETRY_FIELD_DYNASTY_ID, self.id)
            values_str = ''
            for dynasty_value_id in self._values:
                values_str = values_str + str(dynasty_value_id) + ','
            hook.write_string(TELEMETRY_FIELD_DYNASTY_VALUES, values_str)
            hook.write_int(TELEMETRY_FIELD_DYNASTY_MEMBER_COUNT, len(self._members))

    def found_dynasty(self, head_sim_id, spouse_sim_id=0, heir_sim_id=0, old_dynasty_head=None, old_dynasty_spouse=None, pre_made_dynasty=False) -> 'None':
        if head_sim_id != 0:
            services.get_event_manager().process_event(event_type=TestEvent.DynastyFounded, sim_info=services.sim_info_manager().get(head_sim_id), event_dynasty_id=self.id)
        self.set_head(head_sim_id, found_dynasty=True, old_dynasty_head=old_dynasty_head, old_dynasty_spouse=old_dynasty_spouse)
        if spouse_sim_id != 0 and spouse_sim_id not in self._members:
            self.add_member(spouse_sim_id)
        if not pre_made_dynasty:
            for member_id in self.get_members():
                sim_info = services.sim_info_manager().get(member_id)
                if sim_info is not None:
                    resolver = SingleSimResolver(sim_info)
                    for loot_action in DynastyTunables.MEMBERS_LOOT_DYNASTY_FOUNDED:
                        loot_action.apply_to_resolver(resolver)
        if heir_sim_id != 0:
            self.set_heir(heir_sim_id, dynasty_founded=False)
        with telemetry_helper.begin_hook(dynasty_telemetry_writer, TELEMETRY_HOOK_DYNASTY_CREATE, sim_info=self.get_head_sim_info()) as hook:
            hook.write_int(TELEMETRY_FIELD_DYNASTY_ID, self.id)
            dynasty_creation_type = 0
            if old_dynasty_head is not None:
                dynasty_creation_type = 1 if old_dynasty_spouse is None else 2
            hook.write_int(TELEMETRY_FIELD_DYNASTY_TYPE, dynasty_creation_type)
            values_str = ''
            for dynasty_value_id in self._values:
                values_str = values_str + str(dynasty_value_id) + ','
            hook.write_string(TELEMETRY_FIELD_DYNASTY_VALUES, values_str)
            hook.write_int(TELEMETRY_FIELD_DYNASTY_MEMBER_COUNT, len(self._members))
        if not pre_made_dynasty:
            self.run_dynasty_prestige_pre_founding_simulation()
            self.set_dynasty_unity()
            self.update_rankings(update_client=False)
        self.has_active_household_members = not pre_made_dynasty
        self.distribute_dynasty_msg(DynastyMessageType.ADD)

    def run_dynasty_prestige_pre_founding_simulation(self):
        count = 0
        while count < DynastyTunables.DAYS_SIMULATION_PRESTIGE_ON_FOUND_DYNASTY:
            for (member_id, member_data) in self._members.items():
                sim_info = services.sim_info_manager().get(member_id)
                if sim_info is None:
                    continue
                self.apply_daily_trait_prestige(sim_info)
                self.apply_daily_career_prestige(sim_info)
                member_data.add_new_day_record()
            count += 1

    def set_dynasty_unity(self):
        head_sim_info = self.get_head_sim_info()
        if head_sim_info is None:
            return
        total_unity_stat = head_sim_info.get_statistic(DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC)
        unity = 0
        members = list(self.get_members())
        if self.child_or_older_member_count > 1:
            for i in range(len(members)):
                member_id = members[i]
                sim_info = services.sim_info_manager().get(member_id)
                if sim_info is not None and sim_info.is_child_or_older:
                    rel_tracker = sim_info.relationship_tracker
                    for j in range(i + 1, len(members)):
                        target_member_id = members[j]
                        target_sim_info = services.sim_info_manager().get(target_member_id)
                        if target_sim_info is not None and target_sim_info.is_child_or_older:
                            rel_score = rel_tracker.get_relationship_score(target_member_id)
                            unity += rel_score
            number_relations = math.comb(self.child_or_older_member_count, 2)
            total_unity_stat.set_value(total_unity_stat.zero_point + unity/number_relations)
        else:
            total_unity_stat.set_value(DynastyTunables.UNITY_ONE_PERSON_DYNASTY_VALUE)

    def remove_head_stats(self, sim_info:'SimInfo', remove_reason=RemoveMemberReason.LEFT_DYNASTY, reason_step_down=False) -> 'None':
        sim_info.remove_statistic(DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC)
        sim_info.remove_statistic(DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC)
        sim_info.remove_trait(DynastyTunables.HEAD_TRAIT)
        services.get_event_manager().process_event(event_type=TestEvent.DynastyStoppedBeingHead, sim_info=sim_info, event_dynasty_id=self.id)
        if reason_step_down:
            logger.warn('Sim {} is no longer head because they step down.', sim_info)
        else:
            logger.warn('Sim {} is no longer head because thy are removed from dynasty with reason:{}.', sim_info, remove_reason)

    def set_head(self, sim_id, found_dynasty:'bool'=False, update_client:'bool'=False, old_dynasty_head=None, old_dynasty_spouse=None, reason_death:'bool'=False, reason_step_down:'bool'=False) -> 'None':
        services.custom_schedule_service()
        sim_info_service = services.sim_info_manager()
        total_unity_value = 0
        total_prestige_value = 0
        total_spouse_prestige_value = 0
        new_head_sim_info = sim_info_service.get(sim_id)
        previous_dynasty_head = None
        if self._head_sim_id != 0:
            previous_dynasty_head = self._head_sim_id
            sim_info = sim_info_service.get(self._head_sim_id)
            if sim_info is not None:
                total_unity_value = self.get_total_unity_stat().get_value()
                total_prestige_value = self.get_total_prestige_stat().get_value()
                remove_reason = RemoveMemberReason.LEFT_DYNASTY
                if reason_death:
                    remove_reason = RemoveMemberReason.DEATH
                self.remove_head_stats(sim_info, remove_reason, reason_step_down)
            if reason_step_down or reason_death:
                with telemetry_helper.begin_hook(dynasty_telemetry_writer, TELEMETRY_HOOK_DYNASTY_HEAD_TRANSFER, sim_info=new_head_sim_info) as hook:
                    hook.write_int(TELEMETRY_FIELD_DYNASTY_ID, self.id)
                    hook.write_int(TELEMETRY_FIELD_NEW_HEAD_REASON, 1 if reason_death else 0)
        if found_dynasty and old_dynasty_head:
            existing_dynasty_head_sim_info = old_dynasty_head.get_head_sim_info()
            new_prestige_percentage = DynastyTunables.NEW_DYNASTY_START_PRESTIGE_PERCENTAGE_FROM_EXISTING
            if old_dynasty_spouse:
                spouse_dynasty_head_sim_info = old_dynasty_spouse.get_head_sim_info()
                new_prestige_percentage = DynastyTunables.NEW_DYNASTY_START_PRESTIGE_PERCENTAGE_FROM_MARRIAGE
                if spouse_dynasty_head_sim_info is not None:
                    total_prestige_stat = old_dynasty_spouse.get_total_prestige_stat()
                    total_spouse_prestige_value = total_prestige_stat.get_value()*new_prestige_percentage
            if existing_dynasty_head_sim_info is not None:
                total_prestige_stat = old_dynasty_head.get_total_prestige_stat()
                total_prestige_value = total_prestige_stat.get_value()*new_prestige_percentage
                if total_spouse_prestige_value != 0:
                    total_prestige_value = (total_prestige_value + total_spouse_prestige_value)/2
        self._head_sim_id = sim_id
        if new_head_sim_info is not None:
            if DynastyTunables.HEAD_TRAIT is not None:
                new_head_sim_info.add_trait(DynastyTunables.HEAD_TRAIT)
            if found_dynasty and DynastyTunables.FOUNDER_TRAIT is not None:
                new_head_sim_info.add_trait(DynastyTunables.FOUNDER_TRAIT)
            if new_head_sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT):
                self.set_black_sheep(new_head_sim_info, negate=True, update_client=True)
            if sim_id not in self._members:
                self.add_member(new_head_sim_info)
            if DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC is not None:
                from_transfer = True if previous_dynasty_head is not None else False
                new_head_sim_info.add_statistic(DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC, DynastyTunables.UNITY_ONE_PERSON_DYNASTY_VALUE if total_unity_value == 0 else total_unity_value, from_transfer=from_transfer, notify_watchers=not from_transfer)
            if DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC is not None:
                new_head_sim_info.add_statistic(DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC, DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC.initial_value if total_prestige_value == 0 else total_prestige_value, from_transfer=from_transfer, notify_watchers=not from_transfer)
            if not found_dynasty:
                if new_head_sim_info is not None:
                    resolver = SingleSimResolver(new_head_sim_info)
                    for loot_action in DynastyTunables.AFTER_FOUNDING_BECAME_HEAD_LOOT:
                        loot_action.apply_to_resolver(resolver)
        if self._head_sim_id == self._heir_sim_id:
            self.set_heir(0, update_client=True, become_head=True)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)
        services.get_event_manager().process_event(event_type=TestEvent.DynastyBecomeHead, sim_info=new_head_sim_info, event_dynasty_id=self.id)

    def set_prestige_decay_enabled(self, enabled:'bool'):
        dynasty_head = services.sim_info_manager().get(self._head_sim_id)
        if dynasty_head is not None:
            prestige_stat = dynasty_head.get_statistic(DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC)
            if prestige_stat is not None:
                prestige_stat.decay_enabled = enabled

    def get_head_sim_id(self):
        return self._head_sim_id

    def get_heir_sim_id(self):
        return self._heir_sim_id

    def get_head_sim_info(self):
        return services.sim_info_manager().get(self._head_sim_id)

    def get_heir_sim_info(self):
        return services.sim_info_manager().get(self._heir_sim_id)

    @property
    def icon(self) -> 'sims4.resources.Key':
        return self._icon

    @property
    def icon_background(self) -> 'sims4.resources.Key':
        return self._icon_background

    def add_member(self, sim_info, update_client:'bool'=False, dynasty_founded=True):
        if sim_info is None:
            return
        dynasty = services.dynasty_service().get_sim_dynasty(sim_info.id)
        if dynasty is not None:
            dynasty.remove_member(sim_info.id, update_client=True)
        if sim_info.is_selectable and not self.has_active_household_members:
            self.create_and_send_prestige_unity_stat_msg()
        self._members[sim_info.id] = DynastyMemberData()
        services.dynasty_service().on_sim_added_to_dynasty(sim_info, self)
        if sim_info.is_child_or_older:
            self.child_or_older_member_count += 1
        if DynastyTunables.MEMBER_TRAIT is not None:
            sim_info.add_trait(DynastyTunables.MEMBER_TRAIT)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)
        self.bucks_tracker.award_unlocked_perks(DynastyTunables.DYNASTY_BUCKS_TYPE, sim_info)
        if dynasty_founded:
            resolver = SingleSimResolver(sim_info)
            for loot_action in DynastyTunables.AFTER_FOUNDING_BECAME_MEMBER_LOOT:
                loot_action.apply_to_resolver(resolver)
            self.set_dynasty_unity()
            self.update_rankings(update_client=update_client)
        services.get_event_manager().process_event(event_type=TestEvent.DynastyJoined, sim_info=sim_info, event_dynasty_id=self.id)

    def get_next_head(self):
        if len(self._members) <= 1:
            return
        remaining_members = {}
        for (member_id, member_data) in self._members.items():
            if member_id != self._head_sim_id:
                remaining_members[member_id] = member_data.dynasty_rank
        sorted_members = dict(sorted(remaining_members.items(), key=lambda item: item[1]))
        for member_id in sorted_members:
            member_sim_info = services.sim_info_manager().get(member_id)
            if not member_sim_info is None and not member_sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT):
                if not member_sim_info.is_teen_or_older:
                    continue
                return member_sim_info
        for member_id in sorted_members:
            member_sim_info = services.sim_info_manager().get(member_id)
            if not member_sim_info is None:
                if member_sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT):
                    continue
                return member_sim_info
        for member_id in sorted_members:
            member_sim_info = services.sim_info_manager().get(member_id)
            if member_sim_info is None:
                continue
            return member_sim_info

    def remove_member(self, sim_id:'int', remove_reason=RemoveMemberReason.LEFT_DYNASTY, update_client:'bool'=False):
        head_sim_id = self._head_sim_id
        sim_info_manager = services.sim_info_manager()
        sim_info = sim_info_manager.get(sim_id)
        if self._head_sim_id == sim_id:
            head_removed = False
            if remove_reason != RemoveMemberReason.DYNASTY_REMOVED:
                if self._heir_sim_id != 0:
                    self.set_head(self._heir_sim_id, reason_death=remove_reason == RemoveMemberReason.DEATH)
                    head_removed = True
                elif len(self._members) == 2:
                    for member_id in self._members:
                        if member_id != head_sim_id:
                            self.set_head(member_id, reason_death=remove_reason == RemoveMemberReason.DEATH)
                            head_removed = True
                elif len(self._members) > 2:
                    next_head_sim_info = self.get_next_head()
                    if next_head_sim_info is not None:
                        self.set_head(next_head_sim_info.id, reason_death=remove_reason == RemoveMemberReason.DEATH)
                        head_removed = True
                elif remove_reason == RemoveMemberReason.DEATH:
                    if sim_info is None or services.active_household() != sim_info.household:
                        return
                    resolver = SingleSimResolver(sim_info)
                    dialog = DynastyTunables.DYNASTY_ENDED_HEAD_DEATH_TNS(sim_info, resolver)
                    dialog.show_dialog()
            if not head_removed and sim_info is not None:
                self.remove_head_stats(sim_info, remove_reason)
        if self._heir_sim_id == sim_id:
            if remove_reason != RemoveMemberReason.DYNASTY_REMOVED:
                self.set_heir(0, heir_removed_from_dynasty=True)
            else:
                sim_info.remove_trait(DynastyTunables.HEIR_TRAIT)
        head_sim_info = sim_info_manager.get(head_sim_id)
        if sim_info is not None:
            if remove_reason == RemoveMemberReason.KICKED_OUT:
                services.get_event_manager().process_event(event_type=TestEvent.DynastyKickedOut, sim_info=sim_info, event_dynasty_id=self.id)
            else:
                services.get_event_manager().process_event(event_type=TestEvent.DynastyLeft, sim_info=sim_info, event_dynasty_id=self.id)
            if DynastyTunables.MEMBER_TRAIT is not None:
                sim_info.remove_trait(DynastyTunables.MEMBER_TRAIT)
            if DynastyTunables.BLACK_SHEEP_TRAIT is not None and sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT):
                self.set_black_sheep(sim_info, negate=True)
            if head_sim_info is not None:
                double_sim_resolver = DoubleSimResolver(sim_info, head_sim_info)
                if remove_reason == RemoveMemberReason.KICKED_OUT and DynastyTunables.ON_SIM_REMOVED_DYNASTY_LOOT is not None:
                    DynastyTunables.ON_SIM_REMOVED_DYNASTY_LOOT.apply_to_resolver(double_sim_resolver)
                elif remove_reason == RemoveMemberReason.LEFT_DYNASTY and DynastyTunables.ON_SIM_LEFT_DYNASTY_LOOT is not None:
                    DynastyTunables.ON_SIM_LEFT_DYNASTY_LOOT.apply_to_resolver(double_sim_resolver)
            if sim_info.is_child_or_older:
                self.child_or_older_member_count -= 1
        del self._members[sim_id]
        self.remove_all_encouragement_buffs(sim_id)
        remove_dynasty = False if remove_reason == RemoveMemberReason.DYNASTY_REMOVED else len(self._members) == 0
        services.dynasty_service().on_sim_removed_from_dynasty(sim_id, remove_dynasty)
        if remove_reason != RemoveMemberReason.DYNASTY_REMOVED and not remove_dynasty:
            self.set_dynasty_unity()
            self.update_rankings(update_client=False)
            if update_client:
                self.distribute_dynasty_msg(DynastyMessageType.UPDATE)
        if head_sim_info is not None:
            double_sim_resolver = DoubleSimResolver(sim_info, head_sim_info)
            if DynastyTunables.AFTER_SIM_LEFT_OR_REMOVED_LOOT is not None:
                DynastyTunables.AFTER_SIM_LEFT_OR_REMOVED_LOOT.apply_to_resolver(double_sim_resolver)

    def get_members(self):
        return self._members.keys()

    def get_members_data(self):
        return self._members

    def get_values(self):
        return self._values

    def has_value(self, dynasty_value):
        return dynasty_value.guid64 in self._values

    def set_black_sheep(self, sim_info:'SimInfo', negate:'bool'=False, update_client:'bool'=False):
        if not self.is_member(sim_info.id):
            return
        if negate:
            sim_info.remove_trait(DynastyTunables.BLACK_SHEEP_TRAIT)
            services.get_event_manager().process_event(event_type=TestEvent.DynastyLostBlackSheepStatus, sim_info=sim_info, event_dynasty_id=self.id)
        else:
            sim_info.add_trait(DynastyTunables.BLACK_SHEEP_TRAIT)
            services.get_event_manager().process_event(event_type=TestEvent.DynastyBecomeBlackSheep, sim_info=sim_info, event_dynasty_id=self.id)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)

    def set_heir(self, sim_id, update_client:'bool'=False, dynasty_founded=True, heir_removed_from_dynasty=False, become_head=False):
        sim_info_manager = services.sim_info_manager()
        old_heir_sim_info = sim_info_manager.get(self._heir_sim_id)
        if old_heir_sim_info is not None:
            old_heir_sim_info.remove_trait(DynastyTunables.HEIR_TRAIT)
            services.get_event_manager().process_event(event_type=TestEvent.DynastyStoppedBeingHeir, sim_info=old_heir_sim_info, event_dynasty_id=self.id)
            if not become_head:
                resolver = SingleSimResolver(old_heir_sim_info)
                for loot_action in DynastyTunables.ON_SIM_REMOVED_AS_HEIR_LOOT:
                    loot_action.apply_to_resolver(resolver)
        self._heir_sim_id = sim_id
        new_heir_sim_info = sim_info_manager.get(sim_id)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)
        if new_heir_sim_info is None:
            return
        new_heir_sim_info.add_trait(DynastyTunables.HEIR_TRAIT)
        if dynasty_founded:
            resolver = SingleSimResolver(new_heir_sim_info)
            for loot_action in DynastyTunables.AFTER_FOUNDING_BECAME_HEIR_LOOT:
                loot_action.apply_to_resolver(resolver)
        services.get_event_manager().process_event(event_type=TestEvent.DynastyBecomeHeir, sim_info=new_heir_sim_info, event_dynasty_id=self.id)
        if self._heir_sim_id != 0:
            with telemetry_helper.begin_hook(dynasty_telemetry_writer, TELEMETRY_HOOK_DYNASTY_HEIR, sim_info=new_heir_sim_info) as hook:
                hook.write_int(TELEMETRY_FIELD_DYNASTY_ID, self.id)
                hook.write_int(TELEMETRY_FIELD_DYNASTY_RANK, 0 if dynasty_founded else 1)

    def is_member(self, sim_id):
        return sim_id in self._members

    def add_alliance(self, dynasty:'Dynasty', update_client:'bool'=True):
        self._alliances.add(dynasty.id)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)

    def remove_alliance(self, dynasty:'Dynasty', update_client:'bool'=True):
        self._alliances.remove(dynasty.id)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)

    def is_ally(self, dynasty:'Dynasty'):
        return dynasty.id in self._alliances

    def add_rivalry(self, dynasty:'Dynasty', update_client:'bool'=True):
        self._rivalries.add(dynasty.id)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)

    def remove_rivalry(self, dynasty:'Dynasty', update_client:'bool'=True):
        self._rivalries.remove(dynasty.id)
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE)

    def is_rival(self, dynasty:'Dynasty'):
        return dynasty.id in self._rivalries

    def get_member_aligned_careers_and_traits(self, sim_id:'int', member_message):
        sim_info = services.sim_info_manager().get(sim_id)
        for dynasty_value in self._values.values():
            for career in sim_info.careers.values():
                aligned_career_tracks = dynasty_value.career_tracks_aligned_visible.union(dynasty_value.career_tracks_aligned_hidden)
                aligned_career_tracks = [career_track.guid64 for career_track in aligned_career_tracks]
                career_track = career.current_track_tuning
                if career_track.guid64 in aligned_career_tracks:
                    with ProtocolBufferRollback(member_message.career_values) as career_values_data:
                        career_values_data.id = career.guid64
                        career_values_data.dynasty_value = dynasty_value.name
                        career_values_data.is_aligned = True
                misaligned_career_tracks = dynasty_value.career_tracks_misaligned_visible.union(dynasty_value.career_tracks_misaligned_hidden)
                misaligned_career_tracks = [career_track.guid64 for career_track in misaligned_career_tracks]
                if career_track.guid64 in misaligned_career_tracks:
                    with ProtocolBufferRollback(member_message.career_values) as career_values_data:
                        career_values_data.id = career.guid64
                        career_values_data.dynasty_value = dynasty_value.name
                        career_values_data.is_aligned = False
            for trait_modifier in dynasty_value.trait_modifiers:
                if sim_info.has_trait(trait_modifier.trait):
                    with ProtocolBufferRollback(member_message.trait_values) as trait_value_data:
                        trait_value_data.id = trait_modifier.trait.guid64
                        trait_value_data.dynasty_value = dynasty_value.name
                        if trait_modifier.value > 0:
                            trait_value_data.is_aligned = True

    def get_member_rank(self, sim_id:'int'):
        if sim_id not in self._members:
            return 0
        return self._members[sim_id].dynasty_rank

    def save_data(self, dynasty_save_data):
        dynasty_save_data.dynasty_id = self.id
        dynasty_save_data.name = self.name
        dynasty_save_data.description = self.description
        dynasty_save_data.icon = sims4.resources.get_protobuff_for_key(self._icon)
        dynasty_save_data.icon_background = sims4.resources.get_protobuff_for_key(self._icon_background)
        dynasty_save_data.head_sim_id = self._head_sim_id
        dynasty_save_data.heir_sim_id = self._heir_sim_id
        for (member_id, member_data) in self._members.items():
            with ProtocolBufferRollback(dynasty_save_data.members) as member_save_data:
                member_save_data.member_id = member_id
                sim_info = services.sim_info_manager().get(member_id)
                member_data.save_data(member_save_data, sim_info)
        dynasty_value_ids = []
        for dynasty_value in self._values:
            dynasty_value_ids.append(dynasty_value)
        dynasty_save_data.values.extend(dynasty_value_ids)
        dynasty_save_data.alliances.extend(self._alliances)
        dynasty_save_data.rivalries.extend(self._rivalries)
        self.bucks_tracker.save_data(dynasty_save_data)
        if hasattr(dynasty_save_data, 'total_prestige'):
            dynasty_save_data.total_prestige = self._total_prestige

    def load_data(self, dynasty_save_data):
        self.id = dynasty_save_data.dynasty_id
        self.name = dynasty_save_data.name
        self.description = dynasty_save_data.description
        self._icon = sims4.resources.get_key_from_protobuff(dynasty_save_data.icon)
        self._icon_background = sims4.resources.get_key_from_protobuff(dynasty_save_data.icon_background)
        self._head_sim_id = dynasty_save_data.head_sim_id
        self._heir_sim_id = dynasty_save_data.heir_sim_id
        self._load_dynasty_values(dynasty_save_data, is_from_load=True)
        for member_data in dynasty_save_data.members:
            if not hasattr(member_data, 'member_id'):
                continue
            self._members[member_data.member_id] = DynastyMemberData()
            self._members[member_data.member_id].load_data(member_data)
        self._alliances = set(dynasty_save_data.alliances)
        self._rivalries = set(dynasty_save_data.rivalries)
        self.bucks_tracker.load_data(dynasty_save_data)
        if hasattr(dynasty_save_data, 'total_prestige'):
            self._total_prestige = dynasty_save_data.total_prestige

    def _load_dynasty_values(self, dynasty_data, is_founding_dynasty:'bool'=False, is_from_load:'bool'=False):
        self.update_dynasty_values(dynasty_data.values, is_founding_dynasty=is_founding_dynasty, is_from_load=is_from_load)

    def update_dynasty_values(self, added_dynasty_value_ids:'[int]', removed_dynasty_value_ids:'Optional[[int]]'=None, is_founding_dynasty:'bool'=False, is_from_load:'bool'=False) -> 'None':
        values_to_remove = [dynasty_value_id for dynasty_value_id in self._values]
        if removed_dynasty_value_ids is not None:
            values_to_add = [dynasty_value_id for dynasty_value_id in self._values if dynasty_value_id not in removed_dynasty_value_ids]
        else:
            values_to_add = []
        values_to_add.extend(added_dynasty_value_ids)
        interaction_encouragement_data = {}
        self._remove_dynasty_values(values_to_remove)
        self._add_dynasty_values(values_to_add, interaction_encouragement_data)
        self._finalize_add_remove_dynasty_values(interaction_encouragement_data)
        difference = set(values_to_remove).symmetric_difference(set(values_to_add))
        if not is_from_load:
            if difference:
                self.update_telemetry_event()
                for sim_id in self._members:
                    services.get_event_manager().process_event(event_type=TestEvent.DynastyValueChange, sim_info=services.sim_info_manager().get(sim_id), event_dynasty_id=self.id)

    def _add_dynasty_values(self, dynasty_value_ids:'[int]', interaction_encouragement_data:'dict[Interaction, SituationStaticCommodityData]') -> 'None':
        snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
        for dynasty_value_id in dynasty_value_ids:
            dynasty_value = snippet_manager.get(dynasty_value_id)
            if not dynasty_value.is_available():
                continue
            dynasty_value_inst = dynasty_value()
            if dynasty_value_inst.value_type == DynastyTunables.DYNASTY_SKILL_TYPE and dynasty_value_inst.skill is None:
                continue
            self._values[dynasty_value_id] = dynasty_value_inst
            self._on_value_added(dynasty_value_inst, interaction_encouragement_data)
            for loot_action in dynasty_value.loot_on_dynasty_value_added:
                self.apply_loot_to_members(loot_action)

    def _remove_dynasty_values(self, dynasty_value_ids:'[int]') -> 'None':
        for removed_value_id in dynasty_value_ids:
            removed_value = self._values.pop(removed_value_id)
            self._on_value_removed(removed_value)
            for loot_action in removed_value.loot_on_dynasty_value_removed:
                self.apply_loot_to_members(loot_action)

    def apply_loot_to_members(self, loot_action):
        for member_id in self._members.keys():
            sim_info = services.sim_info_manager().get(member_id)
            if sim_info is None:
                continue
            resolver = SingleSimResolver(sim_info)
            loot_action.apply_to_resolver(resolver)

    def on_all_households_and_sim_infos_loaded(self, active_household) -> 'None':
        self.bucks_tracker.set_owner(self)
        sent_stats_to_client = False
        members_to_remove = []
        for member_id in self._members.keys():
            sim_info = services.sim_info_manager().get(member_id)
            if sim_info is None:
                members_to_remove.append(member_id)
            else:
                if sim_info.is_child_or_older:
                    self.child_or_older_member_count += 1
                services.dynasty_service().on_sim_added_to_dynasty(sim_info, self)
                if sim_info in active_household:
                    self.has_active_household_members = True
                    if not sent_stats_to_client:
                        self.create_and_send_prestige_unity_stat_msg()
                        sent_stats_to_client = True
        for member_id in members_to_remove:
            self.remove_member(member_id)
        head_sim_info = self.get_head_sim_info()
        if head_sim_info:
            total_prestige_stat = head_sim_info.get_statistic(DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC, add=False)
            if total_prestige_stat:
                self._total_prestige = total_prestige_stat.get_value()

    def daily_update(self, update_client:'bool'=True):
        head_sim_info = self.get_head_sim_info()
        total_prestige = 0
        for (member_id, member_data) in self._members.items():
            sim_info = services.sim_info_manager().get(member_id)
            if sim_info is None:
                continue
            double_sim_resolver = DoubleSimResolver(sim_info, head_sim_info)
            if self.has_active_household_members and DynastyTunables.MEMBERS_LOOT_PRE_DAILY_UPDATE is not None:
                DynastyTunables.MEMBERS_LOOT_PRE_DAILY_UPDATE.apply_to_resolver(double_sim_resolver)
            if not sim_info.is_selectable:
                total_prestige += self.apply_daily_trait_prestige(sim_info)
                total_prestige += self.apply_daily_career_prestige(sim_info)
        total_prestige_stat = self.get_total_prestige_stat()
        if total_prestige_stat:
            total_prestige_stat.add_value(total_prestige)
        for (member_id, member_data) in self._members.items():
            sim_info = services.sim_info_manager().get(member_id)
            if sim_info is None:
                continue
            double_sim_resolver = DoubleSimResolver(sim_info, head_sim_info)
            if self.has_active_household_members and DynastyTunables.MEMBERS_LOOT_POST_DAILY_UPDATE is not None:
                DynastyTunables.MEMBERS_LOOT_POST_DAILY_UPDATE.apply_to_resolver(double_sim_resolver)
            member_data.remove_oldest_data()
            member_data.add_new_day_record()
        self.update_rankings(update_client=update_client)

    @staticmethod
    def get_career_modifier(career, multiplier, career_track_ids=None):
        career_track = career.current_track_tuning
        if career_track_ids is not None and career_track.guid64 in career_track_ids:
            career_level = 0
            if career.career_panel_type == CareerPanelType.FREELANCE_CAREER:
                career_level = career.overmax_level + 1
            else:
                career_level = career.user_level
            career_level_modifier = DynastyTunables.DAILY_PRESTIGE_UNITY_CAREER_LEVEL_MAP.get(career_level, 0)
            return multiplier*career_level_modifier
        else:
            return 0

    def apply_daily_career_prestige(self, sim_info:'SimInfo', update_total_prestige=False, update_rankings=False):
        career_prestige = 0
        for career in sim_info.careers.values():
            aligned_prestige_value = 0
            for dynasty_value in self._values.values():
                aligned_career_tracks = dynasty_value.career_tracks_aligned_visible.union(dynasty_value.career_tracks_aligned_hidden)
                aligned_career_tracks = [career_track.guid64 for career_track in aligned_career_tracks]
                aligned_prestige_value = Dynasty.get_career_modifier(career, DynastyTunables.DAILY_PRESTIGE_ALIGNED_CAREER_MULTIPLIER, aligned_career_tracks)
                if aligned_prestige_value > 0:
                    self.update_individual_prestige(sim_info, aligned_prestige_value, dynasty_value=dynasty_value, update_total_prestige=update_total_prestige, update_rankings=update_rankings)
                    career_prestige += aligned_prestige_value
                    break
            if aligned_prestige_value > 0:
                pass
            else:
                for dynasty_value in self._values.values():
                    misaligned_career_tracks = dynasty_value.career_tracks_misaligned_visible.union(dynasty_value.career_tracks_misaligned_hidden)
                    misaligned_career_tracks = [career_track.guid64 for career_track in misaligned_career_tracks]
                    misaligned_prestige_value = Dynasty.get_career_modifier(career, DynastyTunables.DAILY_PRESTIGE_MISALIGNED_CAREER_MULTIPLIER, misaligned_career_tracks)
                    if misaligned_prestige_value < 0:
                        self.update_individual_prestige(sim_info, misaligned_prestige_value, dynasty_value=dynasty_value, update_total_prestige=update_total_prestige, update_rankings=False)
                        career_prestige += misaligned_prestige_value
                        break
        return career_prestige

    def apply_daily_trait_prestige(self, sim_info:'SimInfo'):
        prestige_value = 0
        for (dynasty_value_id, dynasty_value) in self.get_values().items():
            for trait_modifier in dynasty_value.trait_modifiers:
                if sim_info.has_trait(trait_modifier.trait):
                    prestige_value += self.update_individual_prestige(sim_info, trait_modifier.value, dynasty_value=dynasty_value, update_rankings=False)
        return prestige_value

    def cache_trait_prestige(self, sim_info:'SimInfo'):
        for (dynasty_value_id, dynasty_value) in self.get_values().items():
            dynasty_value_encouragement = 0
            self._trait_encouragement_modifier[sim_info.id][dynasty_value_id] = dynasty_value_encouragement
            for trait_modifier in dynasty_value.trait_modifiers:
                if sim_info.has_trait(trait_modifier.trait):
                    dynasty_value_encouragement += trait_modifier.value
                    self._trait_encouragement_modifier[sim_info.id][dynasty_value_id] = dynasty_value_encouragement

    def get_special_role_multiplier(self, sim_info:'SimInfo'):
        multiplier = 1
        if sim_info.id == self._head_sim_id:
            multiplier = DynastyTunables.HEAD_PRESTIGE_UNITY_MULTIPLIER
        elif sim_info.id == self._heir_sim_id:
            multiplier = DynastyTunables.HEIR_PRESTIGE_UNITY_MULTIPLIER
        elif sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT):
            multiplier = DynastyTunables.BLACK_SHEEP_PRESTIGE_UNITY_MULTIPLIER
        return multiplier

    def get_skill_prestige_multiplier(self, sim_info:'SimInfo', dynasty_value):
        skill_level_modifier = 1
        skill = sim_info.get_statistic(dynasty_value.skill.stat_type, add=False)
        if skill is not None:
            skill_level = skill.get_user_value()
            if skill.skill_level_type == SkillLevelType.MAJOR or skill.skill_level_type == SkillLevelType.VAMPIRE_LORE:
                skill_level_modifier = DynastyTunables.SKILL_LEVEL_PRESTIGE_MULTIPLIER_MAP_MAJOR.get(skill_level, 1)
            elif skill.skill_level_type == SkillLevelType.MINOR:
                skill_level_modifier = DynastyTunables.SKILL_LEVEL_PRESTIGE_MULTIPLIER_MAP_MINOR.get(skill_level, 1)
        return skill_level_modifier

    def get_total_unity_stat(self):
        head_sim_info = self.get_head_sim_info()
        total_unity_stat = head_sim_info.get_statistic(DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC, add=False)
        if total_unity_stat is None:
            head_sim_info.add_statistic(DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC, DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC.initial_value, notify_watchers=False)
            total_unity_stat = head_sim_info.get_statistic(DynastyTunables.DYNASTY_TOTAL_UNITY_STATISTIC, add=False)
            if total_unity_stat is None:
                logger.error('Could not add total unity stat to head: {} of Dynasty: {} does not exist.', head_sim_info, self, owner='bshefket')
            else:
                self.set_dynasty_unity()
        return total_unity_stat

    def get_total_prestige_stat(self):
        head_sim_info = self.get_head_sim_info()
        total_prestige_stat = head_sim_info.get_statistic(DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC, add=False)
        if total_prestige_stat is None:
            head_sim_info.add_statistic(DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC, self._total_prestige, notify_watchers=False)
            total_prestige_stat = head_sim_info.get_statistic(DynastyTunables.DYNASTY_TOTAL_PRESTIGE_STATISTIC, add=False)
            if total_prestige_stat is None:
                logger.error('Could not add total prestige stat to head: {} of Dynasty: {} does not exist.', head_sim_info, self, owner='bshefket')
        return total_prestige_stat

    def update_total_prestige(self, value):
        total_prestige_stat = self.get_total_prestige_stat()
        if total_prestige_stat:
            total_prestige_stat.add_value(value)
            self._total_prestige += value
        else:
            logger.error('Total prestige statistic of Dynasty: {} does not exist.', self, owner='bshefket')

    def update_individual_prestige(self, sim_info, value, dynasty_value=None, update_total_prestige=False, update_rankings=True):
        if sim_info is None or sim_info.id not in self._members.keys():
            return
        head_sim_info = self.get_head_sim_info()
        if head_sim_info is None:
            return
        role_multiplier = self.get_special_role_multiplier(sim_info)
        modified_value = value*role_multiplier*DynastyTunables.PRESTIGE_BALANCE_MULTIPLIER
        if dynasty_value is not None and dynasty_value.skill is not None:
            skill_multiplier = self.get_skill_prestige_multiplier(sim_info, dynasty_value)
            modified_value = modified_value*skill_multiplier
        self._members[sim_info.id].update_current_day_prestige(modified_value)
        self.send_prestige_headline_message(sim_info, value)
        if update_total_prestige:
            self.update_total_prestige(modified_value)
        if update_rankings:
            self.update_rankings()
        return modified_value

    def update_rankings(self, update_client:'bool'=True):
        total_prestige_dict = {}
        for (member_id, member_data) in self._members.items():
            total_prestige_dict[member_id] = member_data.get_total_prestige()
        sorted_rankings = dict(sorted(total_prestige_dict.items(), key=lambda item: item[1], reverse=True))
        rank = 1
        for member_id in sorted_rankings.keys():
            self._members[member_id].dynasty_rank = rank
            rank += 1
        if update_client:
            self.distribute_dynasty_msg(DynastyMessageType.UPDATE_MEMBERS_RANK)

    def get_member_pose(self, sim_info:'SimInfo') -> 'int':
        sim_id = sim_info.sim_id
        sim_secrets_service = services.sim_secrets_service()
        sim_scandals = []
        if sim_secrets_service is not None:
            sim_scandals = sim_secrets_service.get_sim_scandals(sim_id)
        if sim_scandals or sim_info.has_trait(DynastyTunables.BLACK_SHEEP_REPENTFUL_TRAIT):
            return DynastyMemberPoses.SHAMEFUL
        if sim_info.has_trait(DynastyTunables.BLACK_SHEEP_RESENTFUL_TRAIT):
            return DynastyMemberPoses.UNCOMFORTABLE
        for (dynasty_value_id, dynasty_value) in self._values.items():
            for (trait_tuple, value_tuple) in dynasty_value.trait_modifiers:
                if sim_info.has_trait(trait_tuple[1]) and value_tuple[1] > 0:
                    return dynasty_value.aligned_dynasty_member_pose
        return DynastyMemberPoses.FORMAL_STANDING

    def distribute_dynasty_msg(self, dynasty_message_type):
        distributor_op = DistributorOps_pb2.DynastyInfo()
        distributor_op.message_type = dynasty_message_type
        if hasattr(distributor_op, 'active_sim_id'):
            active_sim = services.get_active_sim()
            if active_sim:
                distributor_op.active_sim_id = active_sim.id
            else:
                distributor_op.active_sim_id = 0
        dynasty_data_msg = UI_pb2.DynastyUIData()
        sim_info_manager = services.sim_info_manager()
        if dynasty_message_type == DynastyMessageType.UPDATE_MEMBERS_RANK:
            self.add_dynasty_members_rank_update(dynasty_data_msg, sim_info_manager)
        else:
            self.add_dynasty_members(dynasty_data_msg, sim_info_manager)
            self.add_detailed_dynasty_data(dynasty_data_msg, sim_info_manager)
        distributor_op.dynasties.append(dynasty_data_msg)
        dynasty_data_op = GenericProtocolBufferOp(DistributorOps_pb2.Operation.SEND_DYNASTY_INFO, distributor_op)
        Distributor.instance().add_op_with_no_owner(dynasty_data_op)

    def add_dynasty_members_rank_update(self, msg, sim_info_manager:'SimInfoManager'):
        msg.dynasty_id = self.id
        for (member_id, member_data) in self._members.items():
            with ProtocolBufferRollback(msg.members) as member_msg:
                member_msg.member_id = member_id
                member_msg.member_rank = self.get_member_rank(member_id)
                total_unity_prestige = member_data.get_total_prestige()
                sim_info = sim_info_manager.get(member_id)
                if sim_info is not None:
                    if sim_info.is_selectable and total_unity_prestige < DynastyTunables.RANK_LOW_CONTRIBUTION_THRESHOLD_ACTIVE_SIM:
                        member_msg.is_poor_performer = True
                    elif not sim_info.is_selectable and total_unity_prestige < DynastyTunables.RANK_LOW_CONTRIBUTION_THRESHOLD_NPC:
                        member_msg.is_poor_performer = True
                    else:
                        member_msg.is_poor_performer = False
                else:
                    member_msg.is_poor_performer = False
        head_sim_info = sim_info_manager.get(self._head_sim_id)
        if head_sim_info is not None:
            total_prestige_stat = self.get_total_prestige_stat()
            if total_prestige_stat:
                msg.prestige_level = total_prestige_stat.rank_level
        else:
            msg.prestige_level = 0

    def add_dynasty_members(self, msg, sim_info_manager:'SimInfoManager'):
        msg.dynasty_id = self.id
        msg.head_sim_id = self._head_sim_id
        msg.heir_sim_id = self._heir_sim_id
        for (member_id, member_data) in self._members.items():
            sim_info = sim_info_manager.get(member_id)
            if sim_info:
                with ProtocolBufferRollback(msg.members) as member_msg:
                    member_msg.member_id = member_id
                    member_msg.member_rank = self.get_member_rank(member_id)
                    member_msg.is_black_sheep = sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT)
                    member_msg.member_pose = self.get_member_pose(sim_info)
                    self.get_member_aligned_careers_and_traits(member_id, member_msg)
                    total_unity_prestige = member_data.get_total_prestige()
                    if sim_info.is_selectable and total_unity_prestige < DynastyTunables.RANK_LOW_CONTRIBUTION_THRESHOLD_ACTIVE_SIM:
                        member_msg.is_poor_performer = True
                    elif not sim_info.is_selectable and total_unity_prestige < DynastyTunables.RANK_LOW_CONTRIBUTION_THRESHOLD_NPC:
                        member_msg.is_poor_performer = True
                    else:
                        member_msg.is_poor_performer = False

    def add_detailed_dynasty_data(self, msg, sim_info_manager:'SimInfoManager'):
        msg.name = self.name
        msg.description = self.description
        msg.icon = create_icon_info_msg(IconInfoData(icon_resource=self._icon))
        msg.icon_background = create_icon_info_msg(IconInfoData(icon_resource=self._icon_background))
        head_sim_info = sim_info_manager.get(self._head_sim_id)
        if head_sim_info is not None:
            total_prestige_stat = self.get_total_prestige_stat()
            if total_prestige_stat:
                msg.prestige_level = total_prestige_stat.rank_level
        else:
            msg.prestige_level = 0
        for (dynasty_value_id, dynasty_value) in self._values.items():
            with ProtocolBufferRollback(msg.values) as value_message:
                if dynasty_value.name is None or dynasty_value.icon is None:
                    continue
                value_message.value_id = dynasty_value.guid64
                value_message.value_name = dynasty_value.name
                value_message.value_type = dynasty_value.get_value_type()
                value_message.value_tooltip = LocalizationHelperTuning.get_new_line_separated_strings(*dynasty_value.get_tooltip())
                value_message.value_icon = create_icon_info_msg(IconInfoData(icon_resource=dynasty_value.icon))
        for dynasty_ally_id in self._alliances:
            msg.alliances.append(dynasty_ally_id)
        for dynasty_rival_id in self._rivalries:
            msg.rivalries.append(dynasty_rival_id)
        self.bucks_tracker.save_data(msg)

    def create_and_send_prestige_unity_stat_msg(self):
        sim_info_manager = services.sim_info_manager()
        head_sim_info = sim_info_manager.get(self._head_sim_id)
        if head_sim_info is not None:
            total_prestige_stat = self.get_total_prestige_stat()
            total_unity_stat = self.get_total_unity_stat()
            if total_prestige_stat:
                total_prestige_stat.create_and_send_commodity_update_msg(is_rate_change=True, allow_npc=True, from_add=True)
            if total_unity_stat:
                total_unity_stat.create_and_send_commodity_update_msg(is_rate_change=True, allow_npc=True, from_add=True)

    def set_name_and_description(self, name:'str', description:'str') -> 'None':
        self.name = name
        self.description = description
        self._name_description_key = None

    def set_name_and_description_key(self, name_key, description_key) -> 'None':
        self._name_description_key = (name_key.hash, description_key.hash)
        self._set_dynasty_name_description_key()

    def _set_dynasty_name_description_key(self) -> 'None':
        try:
            op = SetDynastyNameDescriptionKey(self._name_description_key[0], self._name_description_key[1], self.id)
            Distributor.instance().add_op_with_no_owner(op)
        except:
            pass

    def _add_dynasty_value_rules(self, dynasty_value):
        for aligned_rule in dynasty_value.aligned_activities:
            with_whom = None
            new_rule = ClubRule(action=aligned_rule, with_whom=with_whom, restriction=ClubRuleEncouragementStatus.ENCOURAGED)
            if dynasty_value.guid64 not in self._aligned_activities:
                self._aligned_activities[dynasty_value.guid64] = [new_rule]
            else:
                self._aligned_activities[dynasty_value.guid64].append(new_rule)
        for misaligned_rule in dynasty_value.misaligned_activities:
            with_whom = None
            new_rule = ClubRule(action=misaligned_rule, with_whom=with_whom, restriction=ClubRuleEncouragementStatus.ENCOURAGED)
            if dynasty_value.guid64 not in self._misaligned_activities:
                self._misaligned_activities[dynasty_value.guid64] = [new_rule]
            else:
                self._misaligned_activities[dynasty_value.guid64].append(new_rule)

    def dirty_affordance(self, affordance):
        self._affordance_dirty_cache.add(affordance)

    def update_affordance_cache(self):
        with services.object_manager().batch_commodity_flags_update():
            for affordance in self._affordance_dirty_cache:
                affordance.trigger_refresh_static_commodity_cache()
        self._affordance_dirty_cache.clear()

    def _finalize_add_remove_dynasty_values(self, interaction_encouragement_data:'dict[Interaction, SituationStaticCommodityData]') -> 'None':
        for (interaction, encouragement_data) in interaction_encouragement_data.items():
            interaction.add_additional_static_commodity_data(encouragement_data)
            self.dirty_affordance(interaction)
        self.update_affordance_cache()

    def _on_value_added(self, dynasty_value, interaction_encouragement_data:'dict[Interaction, SituationStaticCommodityData]'):
        self._add_dynasty_value_rules(dynasty_value)
        self.dynasty_value_interacton_prestige_rewards.clear()
        self._trait_encouragement_modifier.clear()

        def create_dynasty_identifiable_tuning(base_class, name):
            tuning_blueprint_cls = create_tuning_blueprint_class(base_class)
            tuning_blueprint = tuning_blueprint_cls(name)
            return tuning_blueprint

        for (dynasty_value_id, value) in self._values.items():
            if dynasty_value is value:
                self._aligned_buffs[dynasty_value_id] = create_dynasty_identifiable_tuning(Buff, 'aligned_dynasty_' + str(dynasty_value_id))
                self._aligned_buffs[dynasty_value_id].visible = False
                self._misaligned_buffs[dynasty_value_id] = create_dynasty_identifiable_tuning(Buff, 'misaligned_dynasty_' + str(dynasty_value_id))
                self._misaligned_buffs[dynasty_value_id].visible = False
        if dynasty_value.guid64 in self._aligned_activities:
            static_aligned_commodity_data = SituationStaticCommodityData(dynasty_value.autonomy_aligned_commodity, 1)
            for affordance in self._aligned_activities[dynasty_value.guid64]:
                for interaction in affordance.action():
                    interaction_encouragement_data[interaction] = static_aligned_commodity_data
        if dynasty_value.guid64 in self._misaligned_activities:
            static_misaligned_commodity_data = SituationStaticCommodityData(dynasty_value.autonomy_misaligned_commodity, 1)
            for affordance in self._misaligned_activities[dynasty_value.guid64]:
                for interaction in affordance.action():
                    if interaction not in interaction_encouragement_data.keys():
                        interaction_encouragement_data[interaction] = static_misaligned_commodity_data

    def _on_value_removed(self, dynasty_value):
        self.dynasty_value_interacton_prestige_rewards.clear()
        self._trait_encouragement_modifier.clear()
        if dynasty_value.guid64 in self._aligned_activities:
            static_aligned_commodity_data = SituationStaticCommodityData(dynasty_value.autonomy_aligned_commodity, 1)
            for affordance in self._aligned_activities[dynasty_value.guid64]:
                for interaction in affordance.action():
                    if interaction.has_additional_static_commodity(static_aligned_commodity_data):
                        interaction.remove_additional_static_commodity_data(static_aligned_commodity_data)
                        self.dirty_affordance(interaction)
            del self._aligned_activities[dynasty_value.guid64]
        if dynasty_value.guid64 in self._misaligned_activities:
            static_misaligned_commodity_data = SituationStaticCommodityData(dynasty_value.autonomy_misaligned_commodity, 1)
            for affordance in self._misaligned_activities[dynasty_value.guid64]:
                for interaction in affordance.action():
                    if interaction.has_additional_static_commodity(static_misaligned_commodity_data):
                        interaction.remove_additional_static_commodity_data(static_misaligned_commodity_data)
                        self.dirty_affordance(interaction)
            del self._misaligned_activities[dynasty_value.guid64]
        for member_id in self._members.keys():
            self.remove_dynasty_value_buff(member_id, dynasty_value.guid64)
        del self._aligned_buffs[dynasty_value.guid64]
        del self._misaligned_buffs[dynasty_value.guid64]

    def add_encouragement_buffs(self, sim_id):
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is not None:
            for dynasty_value in self._values.values():
                self.add_dynasty_value_buff(sim_id, dynasty_value)

    def remove_all_encouragement_buffs(self, sim_id):
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is not None:
            for buff in self._aligned_buffs.values():
                sim_info.remove_buff_by_type(buff)
            for buff in self._misaligned_buffs.values():
                sim_info.remove_buff_by_type(buff)

    def remove_dynasty_value_buff(self, sim_id, dynasty_value_guid64):
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is not None:
            if dynasty_value_guid64 in self._aligned_buffs:
                sim_info.remove_buff_by_type(self._aligned_buffs[dynasty_value_guid64])
            if dynasty_value_guid64 in self._misaligned_buffs:
                sim_info.remove_buff_by_type(self._misaligned_buffs[dynasty_value_guid64])

    def update_aligned_misaligned_buffs(self, sim_id):
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is not None:
            for dynasty_value in self._values.values():
                self.add_dynasty_value_buff(sim_id, dynasty_value)

    def add_dynasty_value_buff(self, sim_id, dynasty_value):
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is not None:
            for (dynasty_value_id, value) in self._values.items():
                if dynasty_value is value:
                    if sim_info.id in self._trait_encouragement_modifier and dynasty_value_id in self._trait_encouragement_modifier[sim_info.id]:
                        trait_encouragement = self._trait_encouragement_modifier[sim_info.id][dynasty_value_id]
                    else:
                        self.cache_trait_prestige(sim_info)
                        trait_encouragement = self._trait_encouragement_modifier[sim_info.id][dynasty_value_id]
                    if dynasty_value_id in self._aligned_buffs and not sim_info.has_buff(self._aligned_buffs[dynasty_value_id]) and trait_encouragement >= dynasty_value.autonomy_aligned_misaligned_threshold:
                        if dynasty_value_id in self._misaligned_buffs and sim_info.has_buff(self._misaligned_buffs[dynasty_value_id]):
                            sim_info.remove_buff_by_type(self._misaligned_buffs[dynasty_value_id])
                        sim_info.add_buff(self._aligned_buffs[dynasty_value_id], additional_static_commodities_to_add=(dynasty_value.autonomy_aligned_commodity,))
                    elif dynasty_value_id in self._misaligned_buffs and not sim_info.has_buff(self._misaligned_buffs[dynasty_value_id]) and trait_encouragement < dynasty_value.autonomy_aligned_misaligned_threshold:
                        if dynasty_value_id in self._aligned_buffs and sim_info.has_buff(self._aligned_buffs[dynasty_value_id]):
                            sim_info.remove_buff_by_type(self._aligned_buffs[dynasty_value_id])
                        sim_info.add_buff(self._misaligned_buffs[dynasty_value_id], additional_static_commodities_to_add=(dynasty_value.autonomy_misaligned_commodity,))
                    return

    def activities_gen(self, aligned:'bool'):
        if aligned:
            for rule_list in self._aligned_activities.values():
                for rule in rule_list:
                    yield rule
        else:
            for rule_list in self._misaligned_activities.values():
                for rule in rule_list:
                    yield rule

    def is_interaction_encouraged_by_dynasty_rules(self, interaction) -> 'ClubRuleEncouragementStatus':
        interaction_type = interaction.affordance.get_interaction_type()
        if any(interaction_type in rule.action() for rule in self.activities_gen(True)):
            return ClubRuleEncouragementStatus.ENCOURAGED
        if any(interaction_type in rule.action() for rule in self.activities_gen(False)):
            return ClubRuleEncouragementStatus.DISCOURAGED
        return ClubRuleEncouragementStatus.NO_EFFECT

    def is_interaction_encouraged_by_dynasty_rules_for_sim(self, sim_info:'SimInfo', interaction_type:'Interaction', aligned:'Optional[bool]', check_traits:'bool') -> 'bool':
        for (dynasty_value_id, dynasty_value) in self._values.items():
            trait_encouragement = 0
            if check_traits:
                if sim_info.id in self._trait_encouragement_modifier and dynasty_value_id in self._trait_encouragement_modifier[sim_info.id]:
                    trait_encouragement = self._trait_encouragement_modifier[sim_info.id][dynasty_value_id]
                else:
                    self.cache_trait_prestige(sim_info)
                    trait_encouragement = self._trait_encouragement_modifier[sim_info.id][dynasty_value_id]
            if aligned is None:
                if not check_traits or trait_encouragement >= dynasty_value.autonomy_aligned_misaligned_threshold and dynasty_value_id in self._aligned_activities:
                    if any(interaction_type in rule.action() for rule in self._aligned_activities[dynasty_value_id]):
                        return True
                elif not check_traits or trait_encouragement < dynasty_value.autonomy_aligned_misaligned_threshold and dynasty_value_id in self._misaligned_activities and any(interaction_type in rule.action() for rule in self._misaligned_activities[dynasty_value_id]):
                    return True
            elif aligned is True:
                if not check_traits or trait_encouragement >= dynasty_value.autonomy_aligned_misaligned_threshold and dynasty_value_id in self._aligned_activities and any(interaction_type in rule.action() for rule in self._aligned_activities[dynasty_value_id]):
                    return True
                    if aligned is False and (not check_traits or trait_encouragement < dynasty_value.autonomy_aligned_misaligned_threshold) and dynasty_value_id in self._misaligned_activities and any(interaction_type in rule.action() for rule in self._misaligned_activities[dynasty_value_id]):
                        return True
            elif aligned is False and (not check_traits or trait_encouragement < dynasty_value.autonomy_aligned_misaligned_threshold) and dynasty_value_id in self._misaligned_activities and any(interaction_type in rule.action() for rule in self._misaligned_activities[dynasty_value_id]):
                return True
        return False

    def get_interaction_score_multiplier(self, interaction, sim=DEFAULT) -> 'float':
        sim = interaction.sim if sim is DEFAULT else sim
        base_multiplier = 1
        sim_info = sim.sim_info
        if sim_info is None:
            return base_multiplier
        interaction_type = interaction.affordance.get_interaction_type()
        if not any(interaction_type in rule.action() for rule in self.activities_gen(True)) and not any(interaction_type in rule.action() for rule in self.activities_gen(False)):
            return base_multiplier
        if interaction.affordance.is_super:
            return DynastyTunables.DYNASTY_ENCOURAGEMENT_MULTIPLIER
        return DynastyTunables.DYNASTY_ENCOURAGEMENT_SUBACTION_MULTIPLIER

    def get_dynasty_value_for_interaction(self, interaction):
        interaction_type = interaction.affordance.get_interaction_type()
        for (dynasty_value_id, activity_list) in self._aligned_activities.items():
            if any(interaction_type in rule.action() for rule in activity_list):
                return self._values[dynasty_value_id]
        for (dynasty_value_id, activity_list) in self._misaligned_activities.items():
            if any(interaction_type in rule.action() for rule in activity_list):
                return self._values[dynasty_value_id]

    def send_prestige_headline_message(self, sim_info, reward):
        if reward != 0 and DynastyTunables.DYNASTY_PRESTIGE_ACTIVITY_POINT_CHANGE_HEADLINE is not None and sim_info is not None and sim_info.get_sim_instance():
            DynastyTunables.DYNASTY_PRESTIGE_ACTIVITY_POINT_CHANGE_HEADLINE.send_headline_message(sim_info, reward)

    def get_interaction_prestige_reward(self, dynasty_value, interaction) -> 'int':
        interaction_type = interaction.get_interaction_type()
        dynasty_value_interaction = (dynasty_value.guid64, interaction_type)
        if dynasty_value_interaction in self.dynasty_value_interacton_prestige_rewards:
            return self.dynasty_value_interacton_prestige_rewards[dynasty_value_interaction]
        if dynasty_value.guid64 in self._aligned_activities:
            for rule in self._aligned_activities[dynasty_value.guid64]:
                if interaction_type in rule.action():
                    self.dynasty_value_interacton_prestige_rewards[dynasty_value_interaction] = rule.action().club_bucks_reward*DynastyTunables.ALLIGNED_ACTIVITIES_MULTIPLIER
                    return self.dynasty_value_interacton_prestige_rewards[dynasty_value_interaction]
        if dynasty_value.guid64 in self._misaligned_activities:
            for rule in self._misaligned_activities[dynasty_value.guid64]:
                if interaction_type in rule.action():
                    self.dynasty_value_interacton_prestige_rewards[dynasty_value_interaction] = rule.action().club_bucks_reward*DynastyTunables.MISALLIGNED_ACTIVITIES_MULTIPLIER
                    return self.dynasty_value_interacton_prestige_rewards[dynasty_value_interaction]
        return 0

    def get_prestige_value(self):
        return self.get_total_prestige_stat().get_value()

    def get_unity_value(self):
        return self.get_total_unity_stat().get_value()

