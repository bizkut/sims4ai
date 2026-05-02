# Decompiled with unpyc3
from bucks.bucks_enums import BucksType
from bucks.bucks_tracker import BucksTrackerBase
from distributor.ops import SetBuckFunds
from distributor.system import Distributor
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableEnumEntry, TunableMapping, Tunable, TunableTuple, TunableReference
from sims4.tuning.tunable_base import ExportModes
import services
import sims4

class SimInfoBucksTracker(BucksTrackerBase):
    BUCK_TYPE_TO_CATEGORIES_MAPPING = TunableMapping(description="""
        A mapping of buck type to the categorized buck perks. 
        """, key_type=TunableEnumEntry(description="""
            A type of bucks that this kind of tracker holds.
            """, tunable_type=BucksType, default=BucksType.INVALID, pack_safe=True), value_type=TunableMapping(description="""
            Ordered list of buck perks categories that will appear in the 
            rewards UI along with the perks that belong in the category.
            """, key_type=Tunable(description="""
                An integer value used to set the specific order of the categories
                in the UI. the lower numbers are displayed first in the UI.
                """, tunable_type=int, default=0), value_type=TunableTuple(description="""
                Tuning structure holding all of the localized string data for the 
                tuned Perk Category.        
                """, category_name=TunableLocalizedString(description="""
                    This is the localized name of the category that will show up 
                    in the bucks UI.
                    """), category_tooltip=TunableLocalizedString(description="""
                    This is the description that will show up when the user hovers
                    over the catgory name for a while.
                    """), career_level_required=Tunable(description="""
                    The minimum career level required for this perk rank to be available,
                    0 value means that this feature is disabled. 
                    (currently only used by Nobility Perks feature)""", tunable_type=int, default=0), rewards=TunableMapping(description="""
                    An ordered list of the rewards that will appear in this
                    category.
                    """, key_type=Tunable(description="""
                        An integer value used to order the appearance of the rewards
                        inside of the category. The smaller numbers are sorted to
                        the front of the list.
                        """, tunable_type=int, default=0), value_type=TunableReference(description="""
                        The Buck Perk (reward) to display in the category panel of
                        the UI.
                        """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True, allow_none=True), allow_none=True, tuple_name='SimRewardCategoryMapping'), export_class_name='SimRewardCategoryInfoTuple'), tuple_name='SimCategoryMapping'), tuple_name='SimBuckToCategoryMapping', export_modes=ExportModes.ClientBinary)

    def distribute_bucks(self, bucks_type):
        op = SetBuckFunds(bucks_type, self._bucks[bucks_type], sim_id=self._owner.id)
        Distributor.instance().add_op_with_no_owner(op)

    def unlock_perk(self, perk, unlocked_by=None, suppress_telemetry=False):
        super().unlock_perk(perk, unlocked_by=unlocked_by, suppress_telemetry=suppress_telemetry)
        self._owner.trait_tracker.update_day_night_tracking_state(force_update=True)

    def lock_perk(self, perk, refund_cost=False, allow_distribute=True):
        super().lock_perk(perk, refund_cost=refund_cost, allow_distribute=allow_distribute)
        self._owner.trait_tracker.update_day_night_tracking_state(force_update=True, full_reset=True)

    def validate_perks(self, bucks_type, current_rank):
        bucks_perks_by_rank = SimInfoBucksTracker.BUCK_TYPE_TO_CATEGORIES_MAPPING.get(bucks_type, None)
        if bucks_perks_by_rank is None:
            return
        for (required_rank, tuning) in bucks_perks_by_rank.items():
            if required_rank > current_rank:
                for perk in tuning.rewards.values():
                    if perk is None:
                        continue
                    if self.is_perk_unlocked(perk):
                        self.lock_perk(perk, refund_cost=True)

