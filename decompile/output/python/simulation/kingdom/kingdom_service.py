# Decompiled with unpyc3
from __future__ import annotations
import sims4
import telemetry_helper
from careers.career_base import TELEMETRY_GROUP_CAREERS
from family_tree.family_tree_data_structures import FamilyTreeNodeKingdomData
from protocolbuffers.Localization_pb2 import LocalizedString
from distributor.rollback import ProtocolBufferRollback
from kingdom.kingdom_enums import KingdomPriority, KingdomRemoveCareerMode, KingdomPronounsGender, KingdomTitlePriority, KingdomCareerInheritanceReason
from sims.sim_info_types import Gender
from sims.sim_spawner import SimSpawner
from typing import TYPE_CHECKING
from world.region import Region
from ui import ui_tuning
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from careers.career_tracker import CareerTracker
    from careers.career_tuning import Career, CareerLevel
    from kingdom.kingdom_tuning import TaxLevel, TunableKingdomDecree
from collections import namedtuple as _namedtuple
LevelInheritingCandidatesSimIdsTuple = _namedtuple('LevelInheritingCandidatesTuple', 'level inheriting_candidates_sim_id')
from careers.career_enums import CareerCategory, CareerPanelType, CareerPromotionReason
from event_testing.test_events import TestEvent
from kingdom.kingdom import _kingdom
from kingdom.kingdom_decrees_controller import KingdomDecreesController
try:
    from protocolbuffers import Kingdom_pb2
    KingdomProtoClass = Kingdom_pb2
except ImportError:
    from protocolbuffers import GameplaySaveData_pb2
    KingdomProtoClass = GameplaySaveData_pb2
from protocolbuffers.FileSerialization_pb2 import SaveSlotData
from sims4.service_manager import Service, logger
from sims4.utils import classproperty
from sims4.common import Pack
from distributor.system import Distributor
from kingdom.kingdom_ops import KingdomUpdateOp
from kingdom.kingdom_tuning import KingdomTuning
from event_testing.resolver import SingleSimResolver, DoubleSimResolver
from sims4.localization import LocalizationHelperTuning, _create_localized_string
from ui.ui_dialog import UiDialogResponse, ButtonType
import persistence_error_types
import services
kingdom_telemetry_writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_CAREERS)
TELEMETRY_HOOK_CAREER_INHERITANCE = 'INHE'
TELEMETRY_INHERITANCE_REASON = 'resn'

class KingdomService(Service):

    def __init__(self) -> 'None':
        super().__init__()
        self._kingdom_data = {}
        self._events_to_register = (TestEvent.SpouseEvent, TestEvent.OffspringCreated, TestEvent.ChildAdopted, TestEvent.HouseholdChanged)
        self._decrees_controller = KingdomDecreesController(self)
        self._updated_sim_ids = set()
        self._kingdom_titles = dict()
        self._kingdom_titles_cache = {}
        self._available_titles = dict()
        self._sim_career_levels = {}
        self._sim_virtual_neighborhoods = {}
        self._sim_info_manager = None
        self._neighborhood_names_cache = {}
        self._pending_to_update = {}

    @classproperty
    def save_error_code(cls):
        return persistence_error_types.ErrorCodes.SERVICE_SAVE_FAILED_KINGDOM_SERVICE

    @classproperty
    def required_packs(cls):
        return (Pack.EP21,)

    def on_zone_load(self):
        services.get_event_manager().register(self, self._events_to_register)
        self._sim_info_manager = services.sim_info_manager()
        self._sim_info_manager.on_sim_info_removed.append(self._on_sim_info_removed)
        self.update_sim_info_titles()

    def on_zone_unload(self):
        services.get_event_manager().unregister(self, self._events_to_register)
        if self._sim_info_manager is not None:
            self._sim_info_manager.on_sim_info_removed.remove(self._on_sim_info_removed)

    def save(self, save_slot_data:'SaveSlotData'=None, **kwargs) -> 'None':
        data = KingdomProtoClass.PersistableKingdomService()
        list_saved_neighborhoods = list(self._kingdom_data.keys())
        for (neighborhood_id, kingdom_neighborhood) in self._kingdom_data.items():
            neighborhood_data = data.neighborhoods.add()
            neighborhood_data.neighborhood_id = neighborhood_id
            for (sim_id, kingdom_sim) in kingdom_neighborhood.sims.items():
                sim_data = neighborhood_data.sims.add()
                sim_data.sim_id = kingdom_sim.sim_id
                sim_data.level = kingdom_sim.level
                sim_data.priority = kingdom_sim.priority
                sim_data.inheriting_sim_id = kingdom_sim.inheriting_sim_id
            self._decrees_controller.save(neighborhood_data)
            if neighborhood_id in self._kingdom_titles:
                neighborhood_data.titles.extend(self._kingdom_titles[neighborhood_id])
        for neighborhood_id in self._kingdom_titles:
            if neighborhood_id not in list_saved_neighborhoods:
                neighborhood_data = data.neighborhoods.add()
                neighborhood_data.neighborhood_id = neighborhood_id
                neighborhood_data.titles.extend(self._kingdom_titles[neighborhood_id])
        if hasattr(data, 'available_titles'):
            for (neighborhood_id, available_titles) in self._available_titles.items():
                for (dead_sim_id, candidates) in available_titles.items():
                    for level_inheriting_candidates in candidates:
                        with ProtocolBufferRollback(data.available_titles) as available_title_data:
                            available_title_data.neighborhood_id = neighborhood_id
                            available_title_data.dead_sim_id = dead_sim_id
                            available_title_data.career_level = level_inheriting_candidates.level
                            available_title_data.candidate_sim_id = level_inheriting_candidates.inheriting_candidates_sim_id
        if hasattr(data, 'sim_career_levels'):
            for (sim_id, level) in self._sim_career_levels.items():
                with ProtocolBufferRollback(data.sim_career_levels) as sim_career_level_data:
                    sim_career_level_data.sim_id = sim_id
                    sim_career_level_data.level = level
        if hasattr(data, 'sim_virtual_neighborhoods'):
            for (sim_id, neighborhood_id) in self._sim_virtual_neighborhoods.items():
                with ProtocolBufferRollback(data.sim_virtual_neighborhoods) as sim_virtual_neighborhood_data:
                    sim_virtual_neighborhood_data.sim_id = sim_id
                    sim_virtual_neighborhood_data.neighborhood_id = neighborhood_id
        save_slot_data.kingdom_service = data

    def load(self, **_) -> 'None':
        save_slot_data_msg = services.get_persistence_service().get_save_slot_proto_buff()
        if hasattr(save_slot_data_msg, 'kingdom_service'):
            data = save_slot_data_msg.kingdom_service
        else:
            data = save_slot_data_msg.gameplay_data.kingdom_service
        self._updated_sim_ids = set()
        for neighborhood_data in data.neighborhoods:
            neighborhood_id = neighborhood_data.neighborhood_id
            kingdom_neighborhood = _kingdom.KingdomNeighborhood(neighborhood_id)
            sims_dict = {}
            for sim_data in neighborhood_data.sims:
                kingdom_sim = _kingdom.KingdomSim(sim_data.sim_id, sim_data.level, sim_data.priority, sim_data.inheriting_sim_id)
                sims_dict[kingdom_sim.sim_id] = kingdom_sim
            kingdom_neighborhood.sims = sims_dict
            self._decrees_controller.load(neighborhood_data)
            self._kingdom_data[neighborhood_id] = kingdom_neighborhood
            self._kingdom_titles[neighborhood_id] = list(neighborhood_data.titles)
            self._generate_kingdom_titles_cache(neighborhood_id)
        if hasattr(data, 'affected_sim_ids'):
            self._updated_sim_ids.update(data.affected_sim_ids)
        if hasattr(data, 'available_titles'):
            for available_title_data in data.available_titles:
                neighborhood_id = available_title_data.neighborhood_id
                if neighborhood_id not in self._available_titles:
                    self._available_titles[neighborhood_id] = {}
                dead_sim_id = available_title_data.dead_sim_id
                if dead_sim_id not in self._available_titles[neighborhood_id]:
                    self._available_titles[neighborhood_id][dead_sim_id] = []
                level_inheriting_candidates_tuple = LevelInheritingCandidatesSimIdsTuple(available_title_data.career_level, available_title_data.candidate_sim_id)
                self._available_titles[neighborhood_id][dead_sim_id].append(level_inheriting_candidates_tuple)
        if hasattr(data, 'sim_career_levels'):
            for sim_career_level_data in data.sim_career_levels:
                self._sim_career_levels[sim_career_level_data.sim_id] = sim_career_level_data.level
        if hasattr(data, 'sim_virtual_neighborhoods'):
            for sim_virtual_neighborhood_data in data.sim_virtual_neighborhoods:
                self._sim_virtual_neighborhoods[sim_virtual_neighborhood_data.sim_id] = sim_virtual_neighborhood_data.neighborhood_id

    def get_or_create_neighborhood_data(self, neighborhood_id:'int') -> '_kingdom.KingdomNeighborhood':
        if neighborhood_id in self._kingdom_data:
            return self._kingdom_data[neighborhood_id]
        neighborhood_data = _kingdom.KingdomNeighborhood(neighborhood_id)
        return neighborhood_data

    def get_sim_data(self, neighborhood_data:'_kingdom.KingdomNeighborhood', sim_id:'int') -> 'Optional[_kingdom.KingdomSim]':
        for (kingdom_sim_id, kingdom_sim_data) in neighborhood_data.sims.items():
            if kingdom_sim_id == sim_id:
                return kingdom_sim_data

    def get_sim_info_noble_career(self, sim_info:'SimInfo') -> 'Optional[Career]':
        career_tracker = sim_info.career_tracker
        if career_tracker is None:
            return
        for career in list(career_tracker.get_careers_by_category_gen(CareerCategory.WorkFromHome)):
            if career.guid64 == KingdomTuning.NOBLE_CAREER.guid64:
                return career

    def get_sim_noble_career(self, sim_id:'int') -> 'Optional[Career]':
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            return
        return self.get_sim_info_noble_career(sim_info)

    def remove_noble_career(self, sim_id:'int', remove_career_mode:'KingdomRemoveCareerMode'=KingdomRemoveCareerMode.REMOVE) -> 'None':
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            return
        career = self.get_sim_noble_career(sim_id)
        if career is None:
            return
        if remove_career_mode == KingdomRemoveCareerMode.LAY_OFF:
            career.lay_off()
        else:
            career_tracker = sim_info.career_tracker
            career_tracker.remove_career(career.guid64)

    def change_noble_career_level(self, sim_id:'int', level:'int', level_difference:'int', reason:'CareerPromotionReason'=None) -> 'None':
        career = self.get_sim_noble_career(sim_id)
        if career is None:
            if sim_id in self._sim_career_levels:
                del self._sim_career_levels[sim_id]
            return
        self._sim_career_levels[sim_id] = level
        if level_difference > 0:
            career.promote(level_difference, reason=reason)
        else:
            career.demote(-level_difference)

    def get_noble_career_user_level(self, sim_id:'int') -> 'Optional[int]':
        career = self.get_sim_noble_career(sim_id)
        if career is None:
            return
        return career.user_level

    def get_noble_career_level(self, sim_id:'int') -> 'Optional[int]':
        career = self.get_sim_noble_career(sim_id)
        if career is None:
            return
        return career.level

    def process_kingdom_neighborhoods_data_updates(self, new_kingdoms:'list[_kingdom.KingdomNeighborhood]', affected_sim_ids:'list[int]') -> 'None':
        for new_kingdom in new_kingdoms:
            self._kingdom_data[new_kingdom.neighborhood_id] = new_kingdom
        if affected_sim_ids:
            for sim_id in affected_sim_ids:
                sim_info = services.sim_info_manager().get(sim_id)
                if sim_info is not None:
                    self.update_sim_info_title(sim_info)
        self.send_kingdom_update_op(new_kingdoms, affected_sim_ids)
        if affected_sim_ids:
            for sim_id in affected_sim_ids:
                sim_info = services.sim_info_manager().get(sim_id)
                if sim_info is not None:
                    career_tracker = sim_info.career_tracker
                    if career_tracker is not None:
                        career_tracker.resend_career_data()

    def send_kingdom_update_op(self, new_neighborhoods_data:'list[_kingdom.KingdomNeighborhood]', affected_sim_ids:'Optional[list[int]]'=None) -> 'None':
        decrees = {}
        taxes = {}
        for neighborhood_data in new_neighborhoods_data:
            decrees[neighborhood_data.neighborhood_id] = self._decrees_controller.get_enacted_decrees(neighborhood_data.neighborhood_id)
            taxes[neighborhood_data.neighborhood_id] = self._decrees_controller.get_tax_level(neighborhood_data.neighborhood_id)
        op = KingdomUpdateOp(new_neighborhoods_data, self._sim_career_levels, decrees, taxes, self._kingdom_titles, affected_sim_ids)
        distributor = Distributor.instance()
        distributor.add_op_with_no_owner(op)

    def get_common_data(self, sim_info:'SimInfo') -> 'tuple[Optional[_kingdom.KingdomSim], Optional[list[dict]], Optional[list[int]], Optional[list[_kingdom.KingdomNeighborhood]]]':
        sim_id = sim_info.id
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return (None, None, None, None)
        neighborhood_data = self.get_or_create_neighborhood_data(neighborhood_id)
        sim_data = self.get_sim_data(neighborhood_data, sim_id)
        (family, affected_sim_ids) = self.get_family_and_affected_sim_ids(sim_info)
        neighborhood_data_dic = dict()
        to_remove = []
        for family_member in family:
            neighborhood_id = family_member.get('neighborhood_id', neighborhood_id)
            if not neighborhood_id:
                to_remove.append(family_member)
            elif neighborhood_id not in neighborhood_data_dic:
                neighborhood_data_dic[neighborhood_id] = self.get_or_create_neighborhood_data(neighborhood_id)
        for family_member in to_remove:
            family.remove(family_member)
            if family_member['sim_id'] in affected_sim_ids:
                affected_sim_ids.remove(family_member['sim_id'])
        neighborhood_data_list = list(neighborhood_data_dic.values())
        return (sim_data, family, affected_sim_ids, neighborhood_data_list)

    def refresh_kingdom_data(self, sim_info:'SimInfo') -> 'None':
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return
        (_, family, affected_sim_ids, neighborhood_data) = self.get_common_data(sim_info)
        new_kingdoms = _kingdom.refresh_sims(family, affected_sim_ids, neighborhood_data)
        self.process_kingdom_neighborhoods_data_updates(new_kingdoms, affected_sim_ids)

    def on_joined(self, sim_info:'SimInfo', level:'int') -> 'None':
        self._sim_career_levels[sim_info.id] = level
        self.refresh_kingdom_data(sim_info)

    def process_inheriting_sim(self, neighborhood_id:'int', sim_info:'SimInfo', inheriting_sim_id:'int', career_level:'int') -> 'bool':
        inheriting_sim_info = services.sim_info_manager().get(inheriting_sim_id)
        if inheriting_sim_info is None:
            return False
        if self.get_sim_neighborhood_id(inheriting_sim_info) != neighborhood_id:
            return False
        affected_sim_career_level = self.get_noble_career_level(inheriting_sim_info.id)
        if affected_sim_career_level is None:
            return False
        if affected_sim_career_level < career_level:
            level_difference = career_level - affected_sim_career_level
            self.change_noble_career_level(inheriting_sim_info.id, career_level, level_difference, reason=CareerPromotionReason.KINGDOM_INHERIT_PROMISED_SIM)
            self.send_sim_inheriting_telemetry(inheriting_sim_info, KingdomCareerInheritanceReason.PROMISED)
        resolver = DoubleSimResolver(sim_info, inheriting_sim_info)
        for loot in KingdomTuning.PROMISED_SIM_INHERITING_LOOT:
            loot.apply_to_resolver(resolver)
        return True

    def send_sim_inheriting_telemetry(self, inheriting_sim_info:'SimInfo', reason:'KingdomCareerInheritanceReason') -> 'None':
        with telemetry_helper.begin_hook(kingdom_telemetry_writer, TELEMETRY_HOOK_CAREER_INHERITANCE, sim_info=inheriting_sim_info) as hook:
            hook.write_int(TELEMETRY_INHERITANCE_REASON, int(reason))

    def process_career_level_inheriting_candidates(self, neighborhood_id:'int', sim_info:'SimInfo', career_level:'int') -> 'None':
        affected_sim_ids = self.get_affected_sim_ids(sim_info)
        if neighborhood_id not in self._available_titles:
            self._available_titles[neighborhood_id] = {}
        self._available_titles[neighborhood_id][sim_info.id] = []
        for sim_id in affected_sim_ids:
            if sim_id == sim_info.id:
                continue
            affected_sim_info = services.sim_info_manager().get(sim_id)
            if affected_sim_info is not None and self.get_sim_neighborhood_id(affected_sim_info) == neighborhood_id:
                self._available_titles[neighborhood_id][sim_info.id].append(LevelInheritingCandidatesSimIdsTuple(career_level, affected_sim_info.id))
                affected_sim_career_level = self.get_noble_career_level(affected_sim_info.id)
                resolver = DoubleSimResolver(sim_info, affected_sim_info)
                loot_to_apply = KingdomTuning.NON_PROMISED_SIM_CANDIDATES_LOOT if affected_sim_career_level is not None and affected_sim_career_level < career_level else KingdomTuning.NON_PROMISED_SIM_NON_CANDIDATES_LOOT
                for loot in loot_to_apply:
                    loot.apply_to_resolver(resolver)

    def on_quit(self, sim_info:'SimInfo', career_level:'int') -> 'None':
        if sim_info.id in self._sim_career_levels:
            del self._sim_career_levels[sim_info.id]
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return
        (kingdom_sim, family, affected_sim_ids, neighborhood_data) = self.get_common_data(sim_info)
        if kingdom_sim is None:
            return
        (new_kingdoms, inheriting_sim_id) = _kingdom.sim_death_or_abdicate(family, affected_sim_ids, neighborhood_data, sim_info.id)
        self.process_kingdom_neighborhoods_data_updates(new_kingdoms, affected_sim_ids)
        has_inherited = False
        if inheriting_sim_id:
            has_inherited = self.process_inheriting_sim(neighborhood_id, sim_info, inheriting_sim_id, career_level)
        if not has_inherited:
            self.process_career_level_inheriting_candidates(neighborhood_id, sim_info, career_level)
        self.remove_sim_from_available_titles_candidates(sim_info)
        if sim_info.id in self._sim_virtual_neighborhoods:
            del self._sim_virtual_neighborhoods[sim_info.id]
        if sim_info.id in self._sim_career_levels:
            del self._sim_career_levels[sim_info.id]

    def get_primary_parent(self, sim_info:'SimInfo') -> 'Optional[SimInfo]':
        genealogy_tracker = sim_info.genealogy
        parents_id = list(genealogy_tracker.get_parent_sim_ids_gen())
        if len(parents_id) == 0:
            return
        for parent_id in parents_id:
            parent_sim_info = services.sim_info_manager().get(parent_id)
            if parent_sim_info is not None and self.get_sim_priority(parent_sim_info) == KingdomPriority.PRIMARY:
                return parent_sim_info

    def get_info_for_sim(self, sim_id:'int', sim_info:'SimInfo') -> 'Optional[dict]':
        sim_info = sim_info if sim_info.id == sim_id else services.sim_info_manager().get(sim_id)
        if sim_info is None:
            return
        spouse = sim_info.spouse_sim_id
        genealogy_tracker = sim_info.genealogy
        children_ids = list(genealogy_tracker.get_children_sim_ids_gen())
        parent_ids = list(genealogy_tracker.get_parent_sim_ids_gen())
        noble_career_level = self.get_noble_career_user_level(sim_info.id)
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        data = {'sim_id': sim_info.sim_id, 'age': sim_info.age, 'age_progress': sim_info.age_progress, 'spouse_sim_id': spouse if spouse is not None else 0, 'children_sim_ids': children_ids, 'noble_career_level': noble_career_level if noble_career_level is not None else 0, 'neighborhood_id': neighborhood_id if neighborhood_id is not None else 0, 'parent_sim_ids': parent_ids}
        return data

    def get_affected_sim_ids(self, sim_info:'SimInfo') -> 'list[int]':
        affected_sim_ids = [sim_info.id]
        genealogy_tracker = sim_info.genealogy
        children_ids = list(genealogy_tracker.get_children_sim_ids_gen())
        for child_id in children_ids:
            child_info = services.sim_info_manager().get(child_id)
            if child_info is not None:
                affected_sim_ids.append(child_info.id)
        spouse_info = sim_info.get_spouse_sim_info()
        if spouse_info is not None:
            affected_sim_ids.append(spouse_info.id)
        return affected_sim_ids

    def get_title_giving_sim_ids(self, sim_info:'SimInfo') -> 'list[int]':
        title_giving_sims = []
        genealogy_tracker = sim_info.genealogy
        parent_ids = list(genealogy_tracker.get_parent_sim_ids_gen())
        for parent_id in parent_ids:
            parent_info = services.sim_info_manager().get(parent_id)
            if parent_info is not None and self.has_noble_career(parent_info):
                title_giving_sims.append(parent_info.id)
        spouse_info = sim_info.get_spouse_sim_info()
        if spouse_info is not None and self.has_noble_career(spouse_info):
            title_giving_sims.append(spouse_info.id)
        return title_giving_sims

    def get_family_and_affected_sim_ids(self, sim_info:'SimInfo') -> '[list[dict], list[int]]':
        sims_to_retrieve = set()
        sims_to_retrieve.add(sim_info.id)
        affected_sim_ids = self.get_affected_sim_ids(sim_info)
        title_giving_sims = self.get_title_giving_sim_ids(sim_info)
        sims_to_retrieve.update(affected_sim_ids)
        sims_to_retrieve.update(title_giving_sims)
        family = []
        for sim in sims_to_retrieve:
            if sim in family:
                continue
            sim_data = self.get_info_for_sim(sim, sim_info)
            if sim_data is None:
                continue
            family.append(sim_data)
            for child_id in sim_data.get('children_sim_ids', []):
                if child_id in family:
                    continue
                child_sim_data = self.get_info_for_sim(child_id, sim_info)
                if child_sim_data is None:
                    continue
                family.append(child_sim_data)
            for parent_id in sim_data.get('parent_sim_ids', []):
                if parent_id in family:
                    continue
                parent_sim_data = self.get_info_for_sim(parent_id, sim_info)
                if parent_sim_data is None:
                    continue
                family.append(parent_sim_data)
            spouse_id = sim_data.get('spouse_sim_id', None)
            if spouse_id and spouse_id not in family:
                spouse_sim_data = self.get_info_for_sim(spouse_id, sim_info)
                if spouse_sim_data is None:
                    pass
                else:
                    family.append(spouse_sim_data)
        return (family, affected_sim_ids)

    def on_sim_promoted(self, sim_info:'SimInfo', level:'int') -> 'None':
        self._sim_career_levels[sim_info.id] = level
        self.refresh_kingdom_data(sim_info)

    def on_sim_demoted(self, sim_info:'SimInfo', level:'int') -> 'None':
        self._sim_career_levels[sim_info.id] = level
        self.refresh_kingdom_data(sim_info)

    def is_level_empty(self, neighborhood_id:'int', level:'int') -> 'bool':
        kingdom_data = self.get_or_create_neighborhood_data(neighborhood_id)
        for (sim_id, kingdom_sim) in kingdom_data.sims.items():
            if kingdom_sim.level == level:
                return False
        return True

    def sim_can_promote(self, sim_info:'SimInfo', target_career_level_reference:'CareerLevel') -> 'bool':
        sim_id = sim_info.id
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            return False
        (sim_data, family, affected_sim_ids, neighborhood_data) = self.get_common_data(sim_info)
        if sim_data is None:
            return False
        career = self.get_sim_info_noble_career(sim_info)
        if career is None:
            return False
        next_level_tuning = target_career_level_reference if target_career_level_reference is not None else career.next_level_tuning
        if next_level_tuning is None:
            return False
        if next_level_tuning not in KingdomTuning.EXCLUSIVE_CAREER_LEVELS:
            return True
        else:
            next_level = next_level_tuning.level
            if not self.is_level_empty(self.get_sim_neighborhood_id(sim_info), next_level):
                return False
        return True

    def get_sim_priority(self, sim_info:'SimInfo') -> 'int':
        sim_id = sim_info.id
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            return 0
        (sim_data, family, affected_sim_ids, neighborhood_data) = self.get_common_data(sim_info)
        if sim_data is None:
            return 0
        return sim_data.priority

    def set_inheriting_sim(self, sim_info:'SimInfo', inheriting_sim_info:'SimInfo') -> 'None':
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        kingdom_data = self.get_or_create_neighborhood_data(neighborhood_id)
        sim_data = self.get_sim_data(kingdom_data, sim_info.id)
        old_inheriting_sim = sim_data.inheriting_sim_id
        sim_data.inheriting_sim_id = inheriting_sim_info.id
        sims = kingdom_data.sims
        sims[sim_info.id] = sim_data
        kingdom_data.sims = sims
        if old_inheriting_sim:
            resolver = SingleSimResolver(services.sim_info_manager().get(old_inheriting_sim))
            for loot in KingdomTuning.REMOVED_AS_INHERITING_SIM_LOOT:
                loot.apply_to_resolver(resolver)

    def is_inheriting_sim(self, sim_info:'SimInfo') -> 'bool':
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return False
        kingdom_data = self.get_or_create_neighborhood_data(neighborhood_id)
        for (sim_id, sim_data) in kingdom_data.sims.items():
            if sim_data.inheriting_sim_id == sim_info.id:
                return True
        return False

    def has_inheriting_sim(self, sim_info:'SimInfo') -> 'bool':
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return False
        kingdom_data = self.get_or_create_neighborhood_data(neighborhood_id)
        sim_data = self.get_sim_data(kingdom_data, sim_info.id)
        if sim_data is None:
            return False
        return sim_data.inheriting_sim_id is not None and sim_data.inheriting_sim_id != 0

    def handle_spouse_event(self, sim_info:'SimInfo', resolver) -> 'None':
        spouse_sim_id = resolver.event_kwargs['spouse_sim_id']
        ex_spouse_sim_id = resolver.event_kwargs['ex_spouse_sim_id']
        sim_has_noble_career = self.get_sim_info_noble_career(sim_info) is not None
        spouse_sim_info = services.sim_info_manager().get(spouse_sim_id) if spouse_sim_id else services.sim_info_manager().get(ex_spouse_sim_id)
        spouse_has_noble_career = self.has_noble_career(spouse_sim_info)
        if not sim_has_noble_career and not spouse_has_noble_career:
            return
        self.refresh_kingdom_data(sim_info)

    def add_child(self, sim_info:'SimInfo') -> 'None':
        self.refresh_kingdom_data(sim_info)

    def handle_new_child_event(self, sim_info:'SimInfo') -> 'None':
        if self.get_primary_parent(sim_info) is None:
            return
        self.add_child(sim_info)

    def handle_offspring_created_event(self, resolver) -> 'None':
        for offspring_sim_info in resolver.event_kwargs['offspring_infos']:
            self.handle_new_child_event(offspring_sim_info)

    def handle_set_death_type_event(self, sim_info:'SimInfo') -> 'None':
        (_, _, extra_data) = self.get_virtual_career_data(sim_info)
        if extra_data is not None:
            family_tree_service = services.family_tree_service()
            if family_tree_service is not None:
                kingdom_data = FamilyTreeNodeKingdomData(localized_title=int(extra_data.get('key_title')) if extra_data.get('key_title') is not None else None, custom_title=extra_data.get('string_title', None), region_name=int(extra_data.get('region_name')) if extra_data.get('region_name') is not None else None, level=int(extra_data.get('level')) if extra_data.get('level') is not None else None)
                family_tree_service.set_node_dead_kingdom_data(sim_info.id, kingdom_data)
        career_level = self.get_noble_career_level(sim_info.id)
        if career_level is not None:
            return
        self.remove_from_kingdom(sim_info)

    def household_changed(self, sim_info:'SimInfo') -> 'None':
        (sim_data, _, _, _) = self.get_common_data(sim_info)
        if sim_data is None:
            return
        current_neighborhood_id = sim_info.get_neighborhood_id_of_home_zone()
        if current_neighborhood_id is not None and sim_info.id in self._sim_virtual_neighborhoods:
            del self._sim_virtual_neighborhoods[sim_info.id]
        self.refresh_kingdom_data(sim_info)

    def handle_event(self, sim_info, event_type, resolver):
        if event_type == TestEvent.SpouseEvent:
            self.handle_spouse_event(sim_info, resolver)
        elif event_type == TestEvent.OffspringCreated:
            self.handle_offspring_created_event(resolver)
        elif event_type == TestEvent.ChildAdopted:
            self.handle_new_child_event(resolver.event_kwargs['adopted_sim_info'])
        elif event_type == TestEvent.HouseholdChanged:
            self.household_changed(sim_info)

    def send_available_decrees_message(self, current_neighborhood:'int') -> 'None':
        self._decrees_controller.send_available_decrees_message(current_neighborhood)

    def set_enacted_decrees(self, sim, neighborhood_id:'int', enacted_decrees) -> 'None':
        self._decrees_controller.set_enacted_decrees(sim, neighborhood_id, enacted_decrees)
        new_neighborhood_data = self.get_or_create_neighborhood_data(neighborhood_id)
        self.send_kingdom_update_op([new_neighborhood_data])

    def is_decree_enacted(self, neighborhood_id:'int', decree_type:'int') -> 'bool':
        return self._decrees_controller.is_decree_enacted(neighborhood_id, decree_type)

    def set_tax_level(self, neighborhood_id:'int', tax_level:'TaxLevel') -> 'None':
        self._decrees_controller.set_tax_level(neighborhood_id, tax_level)

    def get_tax_level(self, neighborhood_id:'int') -> 'TaxLevel':
        return self._decrees_controller.get_tax_level(neighborhood_id)

    def get_neighborhood_sim_infos(self, neighborhood_id:'int') -> 'tuple':
        sim_infos = []
        kingdom_data = self.get_or_create_neighborhood_data(neighborhood_id)
        for sim_id in kingdom_data.sims:
            sim_info = services.sim_info_manager().get(sim_id)
            if sim_info is not None:
                sim_infos.append(sim_info)
        return tuple(sim_infos)

    def add_noble_career(self, sim_id:'int') -> 'None':
        (sim_data, _, _, _) = self.get_common_data(services.sim_info_manager().get(sim_id))
        if sim_data is None:
            return
        career_tracker = services.sim_info_manager().get(sim_id).career_tracker
        sim_info = services.sim_info_manager().get(sim_id)
        new_career = KingdomTuning.NOBLE_CAREER(sim_info)
        career_tracker.add_career(new_career, show_confirmation_dialog=False, user_level_override=sim_data.level + 1)

    def set_kingdom_titles(self, titles:'KingdomProtoClass.KingdomUpdatedTitles') -> 'None':
        self._kingdom_titles = {}
        kingdom_list = []
        affected_sim_ids = list()
        for neighborhood_id in titles.neighborhood_ids:
            self._kingdom_titles[neighborhood_id] = titles.titles
            kingdom_data = self.get_or_create_neighborhood_data(neighborhood_id)
            kingdom_list.append(kingdom_data)
            affected_sim_ids.extend(kingdom_data.sims.keys())
            self._generate_kingdom_titles_cache(neighborhood_id)
        self.send_kingdom_update_op(kingdom_list, affected_sim_ids)
        for sim_id in affected_sim_ids:
            sim_info = services.sim_info_manager().get(sim_id)
            if sim_info is not None:
                self.update_sim_info_title(sim_info)
                sim_info.career_tracker.resend_career_data()

    def _generate_kingdom_titles_cache(self, neighborhood_id:'int') -> 'None':
        if neighborhood_id not in self._kingdom_titles:
            return
        self._kingdom_titles_cache[neighborhood_id] = {}
        for kingdom_title in self._kingdom_titles[neighborhood_id]:
            if kingdom_title.level not in self._kingdom_titles_cache[neighborhood_id]:
                self._kingdom_titles_cache[neighborhood_id][kingdom_title.level] = {}
            kingdom_title_level = self._kingdom_titles_cache[neighborhood_id][kingdom_title.level]
            if kingdom_title.priority not in kingdom_title_level:
                kingdom_title_level[kingdom_title.priority] = {}
            kingdom_title_level_priority = kingdom_title_level[kingdom_title.priority]
            if sims4.protocol_buffer_utils.has_field(kingdom_title, 'male_title'):
                kingdom_title_level_priority[KingdomPronounsGender.MALE] = kingdom_title.male_title
            if sims4.protocol_buffer_utils.has_field(kingdom_title, 'female_title'):
                kingdom_title_level_priority[KingdomPronounsGender.FEMALE] = kingdom_title.female_title
            if sims4.protocol_buffer_utils.has_field(kingdom_title, 'neutral_title'):
                kingdom_title_level_priority[KingdomPronounsGender.NEUTRAL] = kingdom_title.neutral_title

    def has_noble_career(self, sim_info:'SimInfo') -> 'bool':
        if sim_info is None:
            return False
        return self.get_noble_career_level(sim_info.id) is not None

    def on_all_households_and_sim_infos_loaded(self, client):
        for sim_id in self._updated_sim_ids:
            noble_career = self.get_sim_noble_career(sim_id)
            if noble_career is None:
                continue
            current_level = self.get_noble_career_level(sim_id)
            current_stored_level = self._sim_career_levels.get(sim_id, -1)
            sim_info = services.sim_info_manager().get(sim_id)
            resolver = SingleSimResolver(sim_info)
            just_added = False
            if noble_career._current_work_start is None:
                noble_career.career_stop()
                noble_career.career_start(is_load=False)
                just_added = True
            if current_level is None or current_stored_level == -1:
                self._sim_career_levels[sim_id] = current_level
            elif current_level != current_stored_level:
                level_difference = current_stored_level - current_level
                if just_added:
                    current_time = services.time_service().sim_now
                    (end_time, _) = noble_career._work_scheduler.time_until_next_scheduled_event(current_time)
                    noble_career.set_career_end_time(current_time + end_time)
                if level_difference > 0:
                    noble_career.promote(level_difference)
                elif level_difference < 0:
                    noble_career.demote(-level_difference)
                    for loot in KingdomTuning.ON_AUTO_DEMOTE_LOOT:
                        loot.apply_to_resolver(resolver)
            if not self.is_inheriting_sim(sim_info) and sim_info.has_trait(KingdomTuning.PROMISED_TRAIT):
                for loot in KingdomTuning.REMOVED_AS_INHERITING_SIM_LOOT:
                    loot.apply_to_resolver(resolver)
        self.update_sim_info_titles()

    def set_sim_title(self, sim_info:'SimInfo', neighborhood_id:'int', kingdom_sim:'_kingdom.KingdomSim') -> 'None':
        title = None
        gender = self.get_sim_gender_by_pronouns(sim_info)
        priority = KingdomTitlePriority.TERTIARY if kingdom_sim.priority == KingdomPriority.TERTIARY else KingdomTitlePriority.PRIMARY_SECONDARY
        if neighborhood_id in self._kingdom_titles_cache and kingdom_sim.level in self._kingdom_titles_cache[neighborhood_id] and priority in self._kingdom_titles_cache[neighborhood_id][kingdom_sim.level] and gender in self._kingdom_titles_cache[neighborhood_id][kingdom_sim.level][priority]:
            sim_info.set_name_prefix_string(self._kingdom_titles_cache[neighborhood_id][kingdom_sim.level][priority][gender])
            sim_info.set_name_prefix_key(0)
            return
        level_data = KingdomTuning.DEFAULT_KINGDOM_TITLES.get(kingdom_sim.level + 1, None)
        if level_data:
            priority_data = level_data.tertiary_data if kingdom_sim.priority == KingdomPriority.TERTIARY else level_data.primary_data
            gender = self.get_sim_gender_by_pronouns(sim_info)
            if gender == KingdomPronounsGender.MALE:
                title = priority_data.male_title
            elif gender == KingdomPronounsGender.FEMALE:
                title = priority_data.female_title
            else:
                title = priority_data.neutral_title
        sim_info.set_name_prefix_key(title.hash if title is not None else 0)
        sim_info.set_name_prefix_string('')

    def update_sim_info_title(self, sim_info:'SimInfo') -> 'None':
        kingdom_data = self.get_sim_kingdom_neighborhood_data(sim_info)
        if kingdom_data is None:
            sim_info.set_name_prefix_key(0)
            sim_info.set_name_prefix_string('')
            return
        kingdom_sim = self.get_sim_data(kingdom_data, sim_info.id)
        if kingdom_sim is None:
            sim_info.set_name_prefix_key(0)
            sim_info.set_name_prefix_string('')
            return
        self.set_sim_title(sim_info, kingdom_data.neighborhood_id, kingdom_sim)

    def get_sim_gender_by_pronouns(self, sim_info:'SimInfo') -> 'KingdomPronounsGender':
        sim_packed_pronouns = sim_info.packed_pronouns
        if SimSpawner.current_language_supports_pronouns() and sim_packed_pronouns and not len(sim_packed_pronouns) == 0 or sim_packed_pronouns == KingdomTuning.DEFAULT_ENGLISH_PRONOUNS_STRINGS.empty:
            sim_gender = sim_info.gender
            if sim_gender == Gender.MALE:
                return KingdomPronounsGender.MALE
            return KingdomPronounsGender.FEMALE
        if sim_packed_pronouns == KingdomTuning.DEFAULT_ENGLISH_PRONOUNS_STRINGS.female:
            return KingdomPronounsGender.FEMALE
        if sim_packed_pronouns == KingdomTuning.DEFAULT_ENGLISH_PRONOUNS_STRINGS.male:
            return KingdomPronounsGender.MALE
        return KingdomPronounsGender.NEUTRAL

    def update_sim_info_titles(self) -> 'None':
        for (neighborhood_id, kingdom_data) in self._kingdom_data.items():
            for (sim_id, kingdom_sim) in kingdom_data.sims.items():
                sim_info = services.sim_info_manager().get(sim_id)
                if sim_info is None:
                    continue
                self.set_sim_title(sim_info, neighborhood_id, kingdom_sim)
                career_tracker = sim_info.career_tracker
                if career_tracker is not None:
                    career_tracker.resend_career_data()

    def get_enacted_decrees(self, neighborhood_id:'int') -> 'dict':
        return self._decrees_controller.get_enacted_decrees(neighborhood_id)

    def show_join_career_confirmation_popup(self, sim_info:'SimInfo', response_callback:'Callable', confirm_callback:'Callable') -> 'bool':
        join_career_warning_data = KingdomTuning.JOIN_CAREER_WARNING_DIALOG_DATA
        warning_description = None
        spouse_sim_info = sim_info.get_spouse_sim_info()
        genealogy_tracker = sim_info.sim_info.genealogy
        children_sim_infos = list(genealogy_tracker.get_child_sim_infos_gen())
        sim_info_careers = {}
        if spouse_sim_info is not None and spouse_sim_info.career_tracker is not None:
            for career in spouse_sim_info.career_tracker.get_work_careers():
                sim_info_careers[spouse_sim_info] = career
        for child in children_sim_infos:
            child_sim_info = services.sim_info_manager().get(child)
            if child_sim_info is not None and child_sim_info.career_tracker is not None:
                for career in child_sim_info.career_tracker.get_work_careers():
                    sim_info_careers[child_sim_info] = career
        if not sim_info_careers:
            return False
        lines = []
        for (sim_info, career) in sim_info_careers.items():
            (job, career, company) = career.get_career_text_tokens()
            line = join_career_warning_data.warning_sim_line_text(sim_info, job)
            lines.append(line)
        warning_description_sims = LocalizationHelperTuning.get_new_line_separated_strings(lines)
        warning_description = join_career_warning_data.warning_message(*warning_description_sims)
        responses = [UiDialogResponse(dialog_response_id=ButtonType.DIALOG_RESPONSE_OK, text=join_career_warning_data.accept_text, ui_request=UiDialogResponse.UiDialogUiRequest.NO_REQUEST), UiDialogResponse(dialog_response_id=ButtonType.DIALOG_RESPONSE_CANCEL, text=join_career_warning_data.cancel_text, ui_request=UiDialogResponse.UiDialogUiRequest.NO_REQUEST)]
        dialog = join_career_warning_data.dialog(owner=sim_info, resolver=SingleSimResolver(sim_info))
        dialog.text = lambda *_, **__: warning_description
        dialog.set_responses(responses)
        dialog.show_dialog(on_response=lambda dialog_instance: response_callback(dialog=dialog_instance, confirm_callback=confirm_callback))
        return True

    def get_primary_sim_for_sim(self, sim_info:'SimInfo') -> 'Optional[SimInfo]':
        (sim_data, _, neighborhood_data, _) = self.get_common_data(sim_info)
        if sim_data is not None and sim_data.priority == KingdomPriority.PRIMARY:
            return sim_info
        spouse_sim_info = sim_info.get_spouse_sim_info()
        if spouse_sim_info is not None:
            (sim_data, _, neighborhood_data, _) = self.get_common_data(spouse_sim_info)
            if sim_data is not None and sim_data.priority == KingdomPriority.PRIMARY:
                return spouse_sim_info
            else:
                primary_parent = self.get_primary_parent(neighborhood_data, sim_info)
                if primary_parent is not None:
                    return primary_parent
        else:
            primary_parent = self.get_primary_parent(neighborhood_data, sim_info)
            if primary_parent is not None:
                return primary_parent

    def can_claim_title(self, sim_info:'SimInfo', check_exclusive:'bool') -> 'bool':
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return False
        if neighborhood_id not in self._available_titles:
            return False
        available_titles = self._available_titles[neighborhood_id]
        for (dead_sim_id, candidates) in available_titles.items():
            for candidate in candidates:
                if sim_info.id == candidate.inheriting_candidates_sim_id:
                    candidate_career_level = self.get_noble_career_level(sim_info.id)
                    if candidate_career_level is None:
                        return False
                    diff = candidate.level - candidate_career_level
                    if diff > 0:
                        if not check_exclusive:
                            return True
                        else:
                            for level in KingdomTuning.EXCLUSIVE_CAREER_LEVELS:
                                if level.level == candidate.level:
                                    if self.is_level_empty(neighborhood_id, candidate.level):
                                        return True
                                    return False
                        return False
                        return True
        return False

    def claim_title(self, sim_info:'SimInfo', loot_actions:'list') -> 'None':
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return
        if neighborhood_id not in self._available_titles:
            return
        available_titles = self._available_titles[neighborhood_id]
        found_dead_sim_id = None
        max_diff = 0
        current_candidate_level = 0
        for (dead_sim_id, candidates) in available_titles.items():
            for candidate in candidates:
                if sim_info.id == candidate.inheriting_candidates_sim_id:
                    candidate_career_level = self.get_noble_career_level(sim_info.id)
                    diff = candidate.level - candidate_career_level
                    if diff > 0 and diff > max_diff:
                        max_diff = diff
                        found_dead_sim_id = dead_sim_id
                        current_candidate_level = candidate.level
        if found_dead_sim_id is None:
            logger.error('Sim {} tried to claim a title, but no suitable title was found.', sim_info.id)
            return
        self.change_noble_career_level(sim_info.id, current_candidate_level, max_diff, reason=CareerPromotionReason.KINGDOM_INHERIT_PROMISED_SIM)
        self.send_sim_inheriting_telemetry(sim_info, KingdomCareerInheritanceReason.NOT_PROMISED)
        for available_title in available_titles[found_dead_sim_id]:
            candidate_sim_info = services.sim_info_manager().get(available_title.inheriting_candidates_sim_id)
            resolver = SingleSimResolver(candidate_sim_info)
            if candidate_sim_info is not None:
                for loot in loot_actions:
                    loot.apply_to_resolver(resolver)
        del available_titles[found_dead_sim_id]
        self.refresh_kingdom_data(sim_info)

    def remove_sim_from_available_titles_candidates(self, sim_info:'SimInfo') -> 'None':
        neighborhood_id = self.get_sim_neighborhood_id(sim_info)
        if neighborhood_id is None:
            return
        if neighborhood_id not in self._available_titles:
            return
        available_titles = self._available_titles[neighborhood_id]
        available_titles_to_remove = []
        for (dead_sim_id, candidates) in available_titles.items():
            candidate_to_remove = None
            for candidate in candidates:
                if candidate.inheriting_candidates_sim_id == sim_info.id:
                    candidate_to_remove = candidate
                    break
            if candidate_to_remove:
                candidates.remove(candidate_to_remove)
                if not candidates:
                    available_titles_to_remove.append(dead_sim_id)
        for item in available_titles_to_remove:
            del available_titles[item]

    def get_virtual_career_data(self, sim_info:'SimInfo') -> 'tuple[CareerPanelType, bool, dict] | tuple[(None, None, None)]':
        for (neighborhood_id, kingdom_data) in self._kingdom_data.items():
            for (sim_id, sim_data) in kingdom_data.sims.items():
                if sim_id == sim_info.id:
                    region_name = self.get_neighborhood_name(neighborhood_id)
                    extra_data = dict()
                    extra_data['region_name'] = str(region_name.hash)
                    extra_data['priority'] = str(sim_data.priority)
                    extra_data['level'] = str(sim_data.level)
                    if sim_info.get_name_prefix_string():
                        extra_data['string_title'] = sim_info.get_name_prefix_string()
                    else:
                        extra_data['key_title'] = str(sim_info.get_name_prefix_key())
                    return (CareerPanelType.VIRTUAL_NOBLE_CAREER, True, extra_data)
        return (None, None, None)

    def set_sim_virtual_neighborhood(self, sim_id:'int', neighborhood_id:'int') -> 'None':
        self._sim_virtual_neighborhoods[sim_id] = neighborhood_id

    def get_sim_neighborhood_id(self, sim_info:'SimInfo') -> 'Optional[int]':
        if sim_info is not None:
            neighborhood_id = sim_info.get_neighborhood_id_of_home_zone()
            if neighborhood_id is not None:
                return neighborhood_id
            elif sim_info.id in self._sim_virtual_neighborhoods:
                return self._sim_virtual_neighborhoods[sim_info.id]
        elif sim_info.id in self._sim_virtual_neighborhoods:
            return self._sim_virtual_neighborhoods[sim_info.id]

    def get_sim_kingdom_neighborhood_data(self, sim_info:'SimInfo') -> 'Optional[_kingdom.KingdomNeighborhoodData]':
        for (neighborhood_id, kingdom_data) in self._kingdom_data.items():
            if sim_info.id in kingdom_data.sims:
                return kingdom_data

    def _on_sim_info_removed(self, sim_info:'SimInfo') -> 'None':
        (sim_data, family, affected_sim_ids, neighborhood_data) = self.get_common_data(sim_info)
        if sim_data is None:
            return
        noble_career_level = self.get_sim_noble_career(sim_info.id)
        self.on_quit(sim_info, noble_career_level)

    def get_company_name(self, sim_info) -> 'LocalizedString':
        neighborhood_data = self.get_sim_kingdom_neighborhood_data(sim_info)
        if neighborhood_data is None:
            return LocalizationHelperTuning.get_raw_text('')
        region_name = self.get_neighborhood_name(neighborhood_data.neighborhood_id)
        name_prefix_string = sim_info.get_name_prefix_string()
        name_prefix_key = sim_info.get_name_prefix_key()
        title_localized_string = LocalizationHelperTuning.get_raw_text(name_prefix_string) if name_prefix_string else _create_localized_string(name_prefix_key)
        return KingdomTuning.WORK_COMPANY_NAME(title_localized_string, region_name)

    def get_neighborhood_name(self, neighborhood_id:'int') -> 'LocalizedString':
        if neighborhood_id in self._neighborhood_names_cache:
            return self._neighborhood_names_cache[neighborhood_id]
        neighborhood_protobuff = services.get_persistence_service().get_neighborhood_proto_buff(neighborhood_id)
        region_id = neighborhood_protobuff.region_id
        region_instance = Region.REGION_DESCRIPTION_TUNING_MAP[region_id]
        region_name = ui_tuning.UiTuning.get_region_name_from_region(region_instance)
        self._neighborhood_names_cache[neighborhood_id] = region_name
        return region_name

    def remove_from_kingdom(self, sim_info:'SimInfo') -> 'None':
        neighborhood_data = self.get_sim_kingdom_neighborhood_data(sim_info)
        if neighborhood_data is None:
            return
        sims_dict = neighborhood_data.sims
        if sim_info.id in sims_dict:
            del sims_dict[sim_info.id]
        neighborhood_data.sims = sims_dict
        self._kingdom_data[neighborhood_data.neighborhood_id] = neighborhood_data
        self.send_kingdom_update_op([neighborhood_data], [sim_info.id])
        self.remove_sim_from_available_titles_candidates(sim_info)

    def get_sorted_exclusive_levels(self) -> 'list[int]':
        exclusive_levels = []
        for level in KingdomTuning.EXCLUSIVE_CAREER_LEVELS:
            exclusive_levels.append(level.level)
        exclusive_levels.sort()
        return exclusive_levels

    def household_merged(self, merged_sim_infos:'list[SimInfo]') -> 'None':
        sims_career_levels = {}
        exclusive_levels = self.get_sorted_exclusive_levels()
        new_kingdom_members = [sim_member for sim_member in merged_sim_infos if self.get_sim_kingdom_neighborhood_data(sim_member) is None]
        for sim_info in new_kingdom_members:
            neighborhood_id = self.get_sim_neighborhood_id(sim_info)
            kingdom_data = self.get_or_create_neighborhood_data(neighborhood_id)
            noble_career = self.get_sim_noble_career(sim_info.id)
            if noble_career:
                noble_career_level = noble_career.level
                sims_career_levels[sim_info] = noble_career_level
                career_tracker = sim_info.career_tracker
                career_tracker.remove_career(noble_career.guid64, post_quit_msg=False, update_ui=False)
                if noble_career_level in exclusive_levels and any(sim_data.level in exclusive_levels for sim_data in kingdom_data.sims.values()):
                    noble_career_level -= 1
                sims_career_levels[sim_info] = noble_career_level
        for (sim_info, level) in sims_career_levels.items():
            if sim_info in sims_career_levels:
                career_tracker = sim_info.career_tracker
                new_career = KingdomTuning.NOBLE_CAREER(sim_info)
                career_tracker.add_career(new_career, show_confirmation_dialog=False, show_join_msg=False, user_level_override=level + 1)
            self.refresh_kingdom_data(sim_info)

