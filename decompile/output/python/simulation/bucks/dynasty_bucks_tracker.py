# Decompiled with unpyc3
import telemetry_helper
from bucks.bucks_enums import BucksType
from bucks.bucks_telemetry import perks_telemetry_writer, TELEMETRY_HOOK_PERKS_GAIN, TELEMETRY_FIELD_BUCKS_TYPE, TELEMETRY_FIELD_BUCKS_SOURCE, TELEMETRY_HOOK_PERKS_REFUND
from bucks.bucks_tracker import BucksTrackerBase
from distributor.ops import SetBuckFunds
from distributor.system import Distributor
from dynasty.dynasty_tunings import DynastyTunables
from event_testing.resolver import SingleSimResolver
from event_testing.test_events import TestEvent
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableMapping, Tunable, TunableTuple, TunableReference
from sims4.tuning.tunable_base import ExportModes
import services
import sims4.resources
TELEMETRY_FIELD_DYNASTY_ID = 'tyid'
TELEMETRY_FIELD_DYNASTY_LEVEL = 'leve'

class DynastyBucksTracker(BucksTrackerBase):
    BUCKS_TRACKER_REWARDS_CATEGORIES = TunableMapping(description="""
        Ordered list of Dynasty Bucks Reward categories that will appear in the 
        Dynasty Bucks rewards UI along with the perks that belong in the category.
        """, key_type=Tunable(description="""
            An integer value used to set the specific order of the categories
            in the UI. the lower numbers are displayed first in the UI.
            """, tunable_type=int, default=0), value_type=TunableTuple(description="""
            Tuning structure holding all of the localized string data for the 
            tuned Perk Category.        
            """, category_name=TunableLocalizedString(description="""
                This is the localized name of the category that will show up 
                in the Dynasty bucks UI.
                """), category_tooltip=TunableLocalizedString(description="""
            This is the description that will show up when the user hovers
            over the category name for a while.
            """), rewards=TunableMapping(description="""
            An ordered list of the rewards that will appear in this
            category.
            """, key_type=Tunable(description="""
                An integer value used to order the appearance of the rewards
                inside of the category. The smaller numbers are sorted to
                the front of the list.
                """, tunable_type=int, default=0), value_type=TunableReference(description="""
                The Buck Perk (reward) to display in the category panel of
                the UI.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True), tuple_name='RewardCategoryMapping'), export_class_name='RewardCategoryInfoTuple'), tuple_name='CategoryMapping', export_modes=ExportModes.ClientBinary)

    def distribute_bucks(self, bucks_type):
        if self._owner is not None and bucks_type in self._bucks:
            op = SetBuckFunds(bucks_type, self._bucks[bucks_type], sim_id=self._owner.get_head_sim_id())
            Distributor.instance().add_op_with_no_owner(op)

    def _award_rewards(self, perk, sim_info=None):
        if not perk.rewards:
            return
        member_infos = [sim_info] if sim_info is not None else self._owner_sim_info_gen()
        for member_info in member_infos:
            for reward in perk.rewards:
                reward().open_reward(member_info, reward_source=perk)

    def process_perk_purchase_event(self, perk):
        services.get_event_manager().process_event(TestEvent.PerkPurchased, sim_info=self.get_owner_sim_for_resolver(), bucks_type=perk.associated_bucks_type, perk=perk)

    def get_owner_sim_for_resolver(self):
        return self._owner.get_head_sim_info()

    def _award_loots(self, loot_list):
        for member_info in self._owner_sim_info_gen():
            resolver = SingleSimResolver(member_info)
            for loot in loot_list:
                loot.apply_to_resolver(resolver)

    def is_a_dependent_perk(self, current_perk, next_perk):
        next_level_perk = current_perk.next_level_perk
        while next_level_perk is not None:
            if next_level_perk == next_perk:
                return True
            next_level_perk = next_level_perk.next_level_perk
        return False

    def _most_recently_acquired_perks_gen(self, bucks_type):
        sorted_perks = list(self._unlocked_perks[bucks_type].keys())
        n = len(sorted_perks)
        for i in range(n):
            for j in range(n - i - 1):
                current_perk = sorted_perks[j]
                next_perk = sorted_perks[j + 1]
                current_timestamp = self._unlocked_perks[bucks_type][current_perk].timestamp
                next_timestamp = self._unlocked_perks[bucks_type][next_perk].timestamp
                should_swap = False
                if current_timestamp < next_timestamp:
                    should_swap = True
                elif current_timestamp == next_timestamp and self.is_a_dependent_perk(current_perk, next_perk):
                    should_swap = True
                if should_swap:
                    (sorted_perks[j], sorted_perks[j + 1]) = (sorted_perks[j + 1], sorted_perks[j])
        yield from sorted_perks

    def _owner_sim_info_gen(self):
        member_ids = list(self._owner.get_members())
        sim_info_manager = services.sim_info_manager()
        for sim_id in member_ids:
            sim_info = sim_info_manager.get(sim_id)
            if sim_info is not None:
                yield sim_info

    def load_data(self, owner_proto):
        super().load_data(owner_proto)
        if DynastyTunables.DYNASTY_BUCKS_TYPE in self._bucks:
            old_bucks_amount = self._bucks.pop(DynastyTunables.DYNASTY_BUCKS_TYPE)
            self.try_modify_bucks(DynastyTunables.DYNASTY_BUCKS_TYPE, old_bucks_amount, allow_distribute=False)

    def _handle_perk_unlock_telemetry(self, perk):
        if perk.associated_bucks_type is BucksType.INVALID:
            return
        total_prestige_stat = self._owner.get_total_prestige_stat()
        dynasty_level = total_prestige_stat.rank_level
        with telemetry_helper.begin_hook(perks_telemetry_writer, TELEMETRY_HOOK_PERKS_GAIN) as hook:
            hook.write_guid(TELEMETRY_FIELD_DYNASTY_ID, self._owner.id)
            hook.write_guid(TELEMETRY_FIELD_DYNASTY_LEVEL, dynasty_level)
            hook.write_guid(TELEMETRY_FIELD_BUCKS_SOURCE, perk.guid64)
            hook.write_int(TELEMETRY_FIELD_BUCKS_TYPE, perk.associated_bucks_type)

    def _handle_perk_lock_telemetry(self, perk):
        total_prestige_stat = self._owner.get_total_prestige_stat()
        dynasty_level = total_prestige_stat.rank_level
        with telemetry_helper.begin_hook(perks_telemetry_writer, TELEMETRY_HOOK_PERKS_REFUND) as hook:
            hook.write_guid(TELEMETRY_FIELD_DYNASTY_ID, self._owner.id)
            hook.write_guid(TELEMETRY_FIELD_DYNASTY_LEVEL, dynasty_level)
            hook.write_int(TELEMETRY_FIELD_BUCKS_TYPE, perk.associated_bucks_type)
            hook.write_guid(TELEMETRY_FIELD_BUCKS_SOURCE, perk.guid64)

