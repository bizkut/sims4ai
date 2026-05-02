# Decompiled with unpyc3
import alarms
import persistence_error_types
import telemetry_helper
from date_and_time import create_time_span
from distributor.ops import GenericProtocolBufferOp
from distributor.system import Distributor
from dynasty.dynasty_enums import RemoveMemberReason
from dynasty.dynasty_tunings import DynastyTunables
from event_testing.resolver import SingleSimResolver
from event_testing.test_events import TestEvent
from interactions.dynasty_unity_liability import DynastyPrestigeLiability
from protocolbuffers import GameplaySaveData_pb2, DistributorOps_pb2
import services
import operator
import game_services
from distributor.rollback import ProtocolBufferRollback
from dynasty.dynasty import Dynasty, DynastyMessageType, dynasty_telemetry_writer, TELEMETRY_HOOK_DYNASTY_RIVALRY, TELEMETRY_FIELD_DYNASTY_ID, TELEMETRY_FIELD_OTHER_DYNASTY_ID, TELEMETRY_HOOK_DYNASTY_ALLIANCE
from relationships.global_relationship_tuning import RelationshipGlobalTuning
from sims4 import math
from singletons import DEFAULT
from sims4.common import Pack
from sims4.service_manager import Service
from sims4.utils import classproperty
import sims4
logger = sims4.log.Logger('Dynasty')

class DynastyService(Service):
    TRAIT_EVENTS = (TestEvent.TraitAddEvent, TestEvent.TraitRemoveEvent)

    def __init__(self) -> None:
        self._dynasties = {}
        self._sim_dynasties = {}
        self._events_to_register = (TestEvent.OffspringCreated, TestEvent.ChildAdopted, TestEvent.TraitAddEvent, TestEvent.TraitRemoveEvent, TestEvent.RelationshipChanged, TestEvent.AgedUp)
        self._offspring_selected_dynasties = {}
        self._alarm_handle = None
        self.dynasty_prestige_decay_enabled = True

    @classproperty
    def required_packs(cls):
        return (Pack.EP21,)

    def add_dynasty(self, dynasty_data, from_existing_dynasty=False, pre_made_dynasty=False) -> Dynasty:
        dynasty = Dynasty(dynasty_data.dynasty_id)
        self._dynasties[dynasty.id] = dynasty
        dynasty.update_from_data(dynasty_data, from_existing_dynasty, pre_made_dynasty=pre_made_dynasty)
        return dynasty

    def on_sim_added_to_dynasty(self, sim_info, dynasty) -> None:
        if dynasty.id not in self._dynasties:
            return
        self._sim_dynasties[sim_info.id] = dynasty.id
        self._add_dynasty_encouragement_buff(sim_info.id)
        if sim_info.whim_tracker is not None:
            sim_info.whim_tracker.validate_goals()

    def on_sim_removed_from_dynasty(self, sim_id, remove_dynasty=False) -> None:
        dynasty_id = self._sim_dynasties.pop(sim_id, None)
        if remove_dynasty:
            dynasty = self.get_dynasty(dynasty_id)
            if dynasty:
                self.remove_dynasty(dynasty)

    def _on_sim_spawned(self, sim_id:int):
        self._add_dynasty_encouragement_buff(sim_id)

    def _add_dynasty_encouragement_buff(self, sim_id:int) -> None:
        for dynasty in self._dynasties.values():
            if any(dynasty_sim_id == sim_id for dynasty_sim_id in dynasty.get_members()):
                dynasty.add_encouragement_buffs(sim_id)

    def get_interaction_score_multiplier(self, interaction, sim=DEFAULT):
        base_multiplier = 1
        sim = interaction.sim if sim is DEFAULT else sim
        sim_info = sim.sim_info
        if sim_info is None:
            return base_multiplier
        for dynasty in self._dynasties.values():
            for dynasty_sim_id in dynasty.get_members():
                if dynasty_sim_id == sim.id:
                    return dynasty.get_interaction_score_multiplier(interaction, sim)
        return base_multiplier

    def create_dynasty_prestige_liability(self, sim_info, interaction):
        liability = interaction.get_liability(DynastyPrestigeLiability.LIABILITY_TOKEN)
        if liability is not None:
            return
        dynasty = self.get_sim_dynasty(sim_info.id)
        if dynasty is None:
            return
        dynasty_value = dynasty.get_dynasty_value_for_interaction(interaction)
        if dynasty_value is None:
            return
        return DynastyPrestigeLiability(interaction, dynasty.id, dynasty_value)

    def remove_dynasty(self, dynasty):
        members_to_remove = []
        for member_id in dynasty.get_members():
            sim_info = services.sim_info_manager().get(member_id)
            if sim_info is not None:
                resolver = SingleSimResolver(sim_info)
                for loot_action in DynastyTunables.MEMBERS_LOOT_DYNASTY_REMOVED:
                    loot_action.apply_to_resolver(resolver)
            members_to_remove.append(member_id)
        for member_id in members_to_remove:
            dynasty.remove_member(member_id, remove_reason=RemoveMemberReason.DYNASTY_REMOVED)
        self._dynasties.pop(dynasty.id, None)
        dynasty.distribute_dynasty_msg(DynastyMessageType.REMOVE)

    def get_sim_dynasty(self, sim_id) -> Dynasty:
        dynasty_id = self._sim_dynasties.get(sim_id)
        if dynasty_id is not None:
            return self._dynasties.get(dynasty_id)

    def is_sim_in_dynasty(self, sim_id) -> bool:
        return sim_id in self._sim_dynasties

    def get_dynasty(self, dynasty_id) -> Dynasty:
        return self._dynasties.get(dynasty_id, None)

    def get_all_dynasties(self):
        return self._dynasties

    def add_member_to_dynasty(self, dynasty_id, sim_info, update_client:bool=False) -> None:
        if dynasty_id in self._dynasties:
            self._dynasties[dynasty_id].add_member(sim_info, update_client=update_client)

    def remove_member_from_dynasty(self, dynasty_id, sim_id:int, remove_reason=RemoveMemberReason.LEFT_DYNASTY, update_client:bool=False) -> None:
        if dynasty_id in self._dynasties:
            self._dynasties[dynasty_id].remove_member(sim_id, remove_reason=remove_reason, update_client=update_client)

    def add_alliance(self, dynasty_1, dynasty_2):
        dynasty_1.add_alliance(dynasty_2)
        dynasty_2.add_alliance(dynasty_1)
        with telemetry_helper.begin_hook(dynasty_telemetry_writer, TELEMETRY_HOOK_DYNASTY_ALLIANCE, sim_info=dynasty_1.get_head_sim_info()) as hook:
            hook.write_int(TELEMETRY_FIELD_DYNASTY_ID, dynasty_1.id)
            hook.write_int(TELEMETRY_FIELD_OTHER_DYNASTY_ID, dynasty_2.id)

    def end_alliance(self, dynasty_1, dynasty_2):
        dynasty_1.remove_alliance(dynasty_2)
        dynasty_2.remove_alliance(dynasty_1)

    def add_rivalry(self, dynasty_1, dynasty_2):
        dynasty_1.add_rivalry(dynasty_2)
        dynasty_2.add_rivalry(dynasty_1)
        with telemetry_helper.begin_hook(dynasty_telemetry_writer, TELEMETRY_HOOK_DYNASTY_RIVALRY, sim_info=dynasty_1.get_head_sim_info()) as hook:
            hook.write_int(TELEMETRY_FIELD_DYNASTY_ID, dynasty_1.id)
            hook.write_int(TELEMETRY_FIELD_OTHER_DYNASTY_ID, dynasty_2.id)

    def end_rivalry(self, dynasty_1, dynasty_2):
        dynasty_1.remove_rivalry(dynasty_2)
        dynasty_2.remove_rivalry(dynasty_1)

    def set_prestige_decay_enabled(self, value:bool) -> None:
        self.dynasty_prestige_decay_enabled = value
        for dynasty in self._dynasties.values():
            dynasty.set_prestige_decay_enabled(value)

    @classproperty
    def save_error_code(cls):
        return persistence_error_types.ErrorCodes.SERVICE_SAVE_FAILED_DYNASTY_SERVICE

    def save(self, save_slot_data=None, **__):
        if not hasattr(save_slot_data.gameplay_data, 'dynasty_service'):
            return
        dynasty_proto = GameplaySaveData_pb2.PersistableDynastyService()
        for (dynasty_id, dynasty) in self._dynasties.items():
            with ProtocolBufferRollback(dynasty_proto.dynasty_data) as dynasty_data:
                dynasty.save_data(dynasty_data)
        save_slot_data.gameplay_data.dynasty_service = dynasty_proto

    def load(self, **__):
        save_slot_data_msg = services.get_persistence_service().get_save_slot_proto_buff()
        if not hasattr(save_slot_data_msg.gameplay_data, 'dynasty_service'):
            return
        for dynasty_data in save_slot_data_msg.gameplay_data.dynasty_service.dynasty_data:
            dynasty = Dynasty(dynasty_data.dynasty_id)
            self._dynasties[dynasty.id] = dynasty
            dynasty.load_data(dynasty_data)

    def on_all_households_and_sim_infos_loaded(self, client):
        distributor_op = DistributorOps_pb2.DynastyInfo()
        distributor_op.message_type = DynastyMessageType.ADD
        active_household = services.active_household()
        dynasties_to_remove = []
        for (dynasty_id, dynasty) in self._dynasties.items():
            try:
                dynasty.on_all_households_and_sim_infos_loaded(active_household)
                if len(dynasty.get_members()) == 0:
                    dynasties_to_remove.append(dynasty)
                else:
                    sim_info_manager = services.sim_info_manager()
                    with ProtocolBufferRollback(distributor_op.dynasties) as dynasty_data_msg:
                        dynasty.add_dynasty_members(dynasty_data_msg, sim_info_manager)
                        dynasty.add_detailed_dynasty_data(dynasty_data_msg, sim_info_manager)
            except:
                logger.error('Unhandled error in on_all_households_and_sim_infos_loaded of dynasty: {}', dynasty_id)
        for dynasty in dynasties_to_remove:
            self.remove_dynasty(dynasty)
        self.send_dynasties_to_client(distributor_op)

    def on_zone_load(self):
        services.get_event_manager().register(self, self._events_to_register)
        services.sim_spawner_service().register_sim_spawned_callback(self._on_sim_spawned)
        self._add_alarm()
        if not game_services.service_manager.is_traveling:
            return
        active_household = services.active_household()
        for sim in active_household.sim_infos:
            dynasty = self.get_sim_dynasty(sim.sim_id)
            if dynasty is not None:
                dynasty.create_and_send_prestige_unity_stat_msg()

    def on_zone_unload(self):
        services.get_event_manager().unregister(self, self._events_to_register)
        services.sim_spawner_service().unregister_sim_spawned_callback(self._on_sim_spawned)
        self._clear_alarm()
        if not game_services.service_manager.is_traveling:
            for dynasty in self._dynasties.values():
                dynasty.has_active_household_members = False

    def handle_event(self, sim_info, event_type, resolver) -> None:
        if event_type == TestEvent.OffspringCreated:
            for offspring_sim_info in resolver.event_kwargs['offspring_infos']:
                self.handle_new_child_event(sim_info, offspring_sim_info)
            if sim_info.id in self._offspring_selected_dynasties:
                self._offspring_selected_dynasties.pop(sim_info.id)
        elif event_type == TestEvent.ChildAdopted:
            self.handle_new_child_event(sim_info, resolver.event_kwargs['adopted_sim_info'])
        elif event_type == TestEvent.RelationshipChanged:
            if 'delta' not in resolver.event_kwargs:
                return
            if 'track' not in resolver.event_kwargs:
                return
            delta = resolver.event_kwargs['delta']
            if delta != 0:
                track = resolver.event_kwargs['track']
                if track.stat_type == RelationshipGlobalTuning.REL_INSPECTOR_TRACK:
                    self.handle_relationship_changed_event(sim_info, resolver.event_kwargs['target_sim_id'], delta)
        elif event_type == TestEvent.AgedUp:
            self.handle_aged_up_event(sim_info)
        elif sim_info and event_type in self.TRAIT_EVENTS and sim_info.id in self._sim_dynasties:
            dynasty = self.get_sim_dynasty(sim_info.id)
            if dynasty is None:
                return
            dynasty.cache_trait_prestige(sim_info)
            dynasty.update_aligned_misaligned_buffs(sim_info)

    def handle_new_child_event(self, parent_sim_info, offspring_sim_info) -> None:
        if parent_sim_info is None or offspring_sim_info.is_pet:
            return
        dynasty = None
        if parent_sim_info.id in self._offspring_selected_dynasties:
            dynasty_id = self._offspring_selected_dynasties[parent_sim_info.id]
            dynasty = self._dynasties[dynasty_id]
        else:
            dynasty = self.get_sim_dynasty(parent_sim_info.id)
        if dynasty is None:
            return
        dynasty.add_member(offspring_sim_info, update_client=True)

    def select_dynasty_offspring(self, parent_sim_id, dynasty_id):
        self._offspring_selected_dynasties[parent_sim_id] = dynasty_id

    def _add_alarm(self):
        now = services.time_service().sim_now
        time_until_first_alarm = now.time_till_next_day_time(DynastyTunables.DAILY_UPDATE_TIME)
        self._profit_loop_alarm_handle = alarms.add_alarm(self, time_until_first_alarm, self._daily_update, repeating=True, repeating_time_span=create_time_span(days=1))

    def _clear_alarm(self):
        if self._alarm_handle is not None:
            alarms.cancel_alarm(self._alarm_handle)
            self._alarm_handle = None

    def handle_relationship_changed_event(self, sim_info, target_sim_id, delta) -> None:
        if sim_info is None or not sim_info.is_child_or_older:
            return
        dynasty = self.get_sim_dynasty(sim_info.id)
        if dynasty is None:
            return
        dynasty_target = self.get_sim_dynasty(target_sim_id)
        if dynasty_target is None:
            return
        if dynasty != dynasty_target:
            return
        target_sim_info = services.sim_info_manager().get(target_sim_id)
        if target_sim_info is None or not target_sim_info.is_child_or_older:
            return
        head_sim_info = dynasty.get_head_sim_info()
        if head_sim_info is None:
            return
        total_unity_stat = dynasty.get_total_unity_stat()
        if total_unity_stat:
            number_relations = math.comb(dynasty.child_or_older_member_count, 2)
            unity_update = delta/number_relations
            total_unity_stat.add_value(unity_update)

    def handle_aged_up_event(self, sim_info):
        if sim_info is None:
            return
        dynasty = self.get_sim_dynasty(sim_info.id)
        if dynasty is None:
            return
        if sim_info.is_child_or_older:
            dynasty.child_or_older_member_count += 1
            dynasty.set_dynasty_unity()

    def get_sim_dynasty_value_whims(self, sim_info) -> set:
        whimsets = set()
        if sim_info.is_child_or_older:
            dynasty = self.get_sim_dynasty(sim_info.sim_id)
            if dynasty:
                for dynasty_value in dynasty.get_values().values():
                    trait_sum = 0
                    for trait_modifier in dynasty_value.trait_modifiers:
                        if sim_info.has_trait(trait_modifier.trait):
                            trait_sum += trait_modifier.value
                    if trait_sum >= 0 and dynasty_value.whim_set is not None:
                        whimsets.add(dynasty_value.whim_set)
        return whimsets

    def _daily_update(self, alarm_handle):
        for (dynasty_id, dynasty) in self._dynasties.items():
            dynasty.daily_update()

    def send_dynasties_to_client(self, distributor_op):
        dynasty_data_op = GenericProtocolBufferOp(DistributorOps_pb2.Operation.SEND_DYNASTY_INFO, distributor_op)
        Distributor.instance().add_op_with_no_owner(dynasty_data_op)

    def on_death(self, sim_info) -> None:
        dynasty = self.get_sim_dynasty(sim_info.id)
        if dynasty is None:
            return
        self.remove_member_from_dynasty(dynasty.id, sim_info.id, remove_reason=RemoveMemberReason.DEATH, update_client=True)

    def handle_household_removal(self, household_id:int) -> None:
        household = services.household_manager().get(household_id)
        for sim_info in household.sim_info_gen():
            dynasty = self.get_sim_dynasty(sim_info.id)
            if dynasty is None:
                continue
            self.remove_member_from_dynasty(dynasty.id, sim_info.id, update_client=True)

    def save_options(self, options_proto):
        if hasattr(options_proto, 'dynasty_prestige_decay_enabled'):
            options_proto.dynasty_prestige_decay_enabled = self.dynasty_prestige_decay_enabled

    def load_options(self, options_proto):
        if hasattr(options_proto, 'dynasty_prestige_decay_enabled'):
            self.dynasty_prestige_decay_enabled = options_proto.dynasty_prestige_decay_enabled

