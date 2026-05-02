# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from family_tree.family_tree_service import FamilyTreeService
    from sims import sim as Sim
import itertools
import caches
import clans
import clubs
import game_services
import interactions.utils.routing
import persistence_error_types
import services
import sims.household
import sims.sim_info_types
import sims4.log
from carry.carry_elements import run_fixup_carryable_sims, run_fixup_fairy_wings
from fame.fame_tuning import FameTunables
from filters.sim_filter_service import SimFilterGlobalBlacklistReason
from interactions.context import InteractionContext
from interactions.priority import Priority
from interactions.si_restore import SuperInteractionRestorer
from interactions.social.greeting_socials import greetings
from objects import ALL_HIDDEN_REASONS
from objects.object_manager import DistributableObjectManager
from services.relgraph_service import RelgraphService
from sims.occult.occult_enums import OccultType
from sims.outfits.outfit_enums import OutfitCategory
from sims.sim_info_firemeter import SimInfoFireMeter
from sims.sim_info_gameplay_options import SimInfoGameplayOptions
from sims.sim_info_lod import SimInfoLODLevel
from sims.sim_info_telemetry import SimInfoTelemetryManager
from sims.sim_info_types import SimZoneSpinUpAction
from sims4.callback_utils import CallableList
from sims4.collections import enumdict
from sims4.tuning.tunable import TunablePackSafeReference
from sims4.utils import classproperty
from traits.trait_type import TraitType
from ui import ui_tuning
with sims4.reload.protected(globals()):
    SIM_INFO_CAP_PER_LOD = None
logger = sims4.log.Logger('SimInfoManager', default_owner='manus')
relationship_setup_logger = sims4.log.Logger('DefaultRelSetup', default_owner='manus')

class SimInfoManager(DistributableObjectManager):
    FATHER_WINTER_TRAIT = TunablePackSafeReference(description="""
        Father winter trait to search hidden households for to delete.  
        """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT))
    SIM_INFO_CAP = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._sim_infos_saved_in_zone = []
        self._sim_infos_saved_in_plex_group = []
        self._sim_infos_saved_in_open_street = []
        self._sims_traveled_to_zone = []
        self._sim_infos_injected_into_zone = []
        self._sim_info_to_spin_up_action = None
        self._startup_time = None
        self._sim_ids_to_skip_preroll = set()
        self._sim_infos_to_persist_carry = dict()
        self.on_sim_info_removed = CallableList()
        self._firemeter = None
        self._sim_info_telemetry_manager = SimInfoTelemetryManager()
        self._start_all_sims_opted_out_of_fame = False
        self._super_interaction_restorer = None
        self.acne_enabled = True
        self._whims_enabled = True
        self._sim_info_cap_override = None

    @classproperty
    def save_error_code(cls):
        return persistence_error_types.ErrorCodes.SERVICE_SAVE_FAILED_SIM_INFO_MANAGER

    def get_num_sim_infos_with_criteria(self, predicate):
        return sum(1 for sim_info in self.objects if predicate(sim_info))

    def get_num_sim_infos_with_lod(self, lod):
        return sum(1 for sim_info in self.objects if sim_info.lod == lod)

    def get_sim_infos_with_lod(self, lod):
        return set(sim_info for sim_info in self.objects if sim_info.lod == lod)

    def flush_to_client_on_teardown(self):
        for sim_info in self.objects:
            sim_info.flush_to_client_on_teardown()
        if self._firemeter is not None:
            self._firemeter.shutdown()
            self._firemeter = None

    def add_sim_info_if_not_in_manager(self, sim_info):
        if sim_info.id in self._objects:
            pass
        else:
            self.add(sim_info)

    def save(self, zone_data=None, open_street_data=None, **kwargs):
        self._sim_info_telemetry_manager.save()
        for sim_info in self.get_all():
            if sim_info.account_id is not None:
                sim_info.save_sim(full_service=True)

    def load(self, zone_data=None):
        self._sim_info_telemetry_manager.load()

    def load_options(self, options_proto):
        self.set_start_all_sims_opted_out_of_fame(options_proto.start_all_sims_opted_out_of_fame)
        self.set_acne_enabled(options_proto.acne_enabled)
        self.set_whims_enabled(options_proto.show_wants)

    def save_options(self, options_proto):
        options_proto.start_all_sims_opted_out_of_fame = self._start_all_sims_opted_out_of_fame
        options_proto.acne_enabled = self.acne_enabled
        options_proto.show_wants = self._whims_enabled

    def on_zone_unload(self):
        for sim_info in self.get_all():
            logger.assert_log(sim_info.account_id is not None, 'Bad assumption that sim info account can not be None: {}', sim_info)
            sim_info.on_zone_unload()

    def fixup_carryable_sims_on_load(self):
        sims_to_run_carry = set()
        for sim_id in self._sims_traveled_to_zone:
            sim_info = self.get(sim_id)
            sims_to_run_carry.add(sim_info)
        for sim_info in self._sim_infos_injected_into_zone:
            if sim_info.is_selectable:
                sims_to_run_carry.add(sim_info)
        active_household = services.active_household()
        if not active_household.has_home_zone_been_active():
            if active_household.home_zone_id == services.current_zone_id():
                for sim_info in active_household.sim_info_gen():
                    sims_to_run_carry.add(sim_info)
        run_fixup_carryable_sims(sims_to_run_carry, self._sim_infos_to_persist_carry)

    def try_fixup_fairy_wings_on_load(self) -> 'None':
        sims_in_fairy_form = set()
        has_traveled = self.has_any_traveled_sims
        for sim_info in self._sim_info_to_spin_up_action.keys():
            if sim_info.occult_tracker is not None and sim_info.occult_tracker.in_occult_form(OccultType.FAIRY) and OccultType.FAIRY in sim_info.current_occult_types and (has_traveled or sim_info.restore_wings):
                sims_in_fairy_form.add(sim_info)
        run_fixup_fairy_wings(sims_in_fairy_form)

    def save_persisted_carryable_sims(self, carrying_sim_ids:'List[int]', carryable_sim_ids:'List[int]') -> 'None':
        for i in range(len(carrying_sim_ids)):
            carrying_sim_id = carrying_sim_ids[i]
            carryable_sim_id = carryable_sim_ids[i]
            sim_info = self.get(carrying_sim_id)
            carryable_sim_info = self.get(carryable_sim_id)
            if not sim_info is None:
                if carryable_sim_info is None:
                    continue
                self._sim_infos_to_persist_carry[sim_info] = carryable_sim_info

    def on_zone_load(self):
        zone = services.current_zone()
        plexes_in_group = services.get_plex_service().get_plex_zones_in_group(zone.id)
        for sim_info in tuple(self.values()):
            sim_info.on_zone_load()
            if sim_info.sim_id in self._sims_traveled_to_zone:
                sim_info._serialization_option = sims.sim_info_types.SimSerializationOption.UNDECLARED
            elif sim_info.serialization_option == sims.sim_info_types.SimSerializationOption.LOT:
                if sim_info.zone_id == zone.id:
                    self._sim_infos_saved_in_zone.append(sim_info)
                elif sim_info.zone_id in plexes_in_group:
                    self._sim_infos_saved_in_plex_group.append(sim_info)
                    if sim_info.serialization_option == sims.sim_info_types.SimSerializationOption.UNDECLARED:
                        if sim_info.zone_id == zone.id and (not sim_info.is_baby or sim_info.lives_here):
                            self._sim_infos_injected_into_zone.append(sim_info)
                            if sim_info.serialization_option == sims.sim_info_types.SimSerializationOption.OPEN_STREETS and sim_info.world_id == zone.open_street_id:
                                self._sim_infos_saved_in_open_street.append(sim_info)
                    elif sim_info.serialization_option == sims.sim_info_types.SimSerializationOption.OPEN_STREETS and sim_info.world_id == zone.open_street_id:
                        self._sim_infos_saved_in_open_street.append(sim_info)
            elif sim_info.serialization_option == sims.sim_info_types.SimSerializationOption.UNDECLARED:
                if sim_info.zone_id == zone.id and (not sim_info.is_baby or sim_info.lives_here):
                    self._sim_infos_injected_into_zone.append(sim_info)
                    if sim_info.serialization_option == sims.sim_info_types.SimSerializationOption.OPEN_STREETS and sim_info.world_id == zone.open_street_id:
                        self._sim_infos_saved_in_open_street.append(sim_info)
            elif sim_info.serialization_option == sims.sim_info_types.SimSerializationOption.OPEN_STREETS and sim_info.world_id == zone.open_street_id:
                self._sim_infos_saved_in_open_street.append(sim_info)

    def on_all_households_and_sim_infos_loaded(self, client):
        father_winters = []
        for sim_info in tuple(self.values()):
            sim_info.on_all_households_and_sim_infos_loaded()
            if sim_info.has_trait(SimInfoManager.FATHER_WINTER_TRAIT):
                father_winters.append(sim_info)
        if len(father_winters) > 1:
            played_sim_ids = set()
            for sim_info in father_winters:
                self._remove_father_winter(sim_info, played_sim_ids)

    def _remove_father_winter(self, sim_info, played_sim_ids):
        if sim_info.id in played_sim_ids:
            return
        household = sim_info.household
        if household:
            if household.is_played_household:
                played_sim_ids.add(sim_info.id)
                return
            if not household.hidden:
                return
        if sim_info.is_instanced(allow_hidden_flags=ALL_HIDDEN_REASONS):
            return
        for relationship in sim_info.relationship_tracker:
            if relationship.is_object_rel:
                continue
            if relationship.sim_id_b in played_sim_ids:
                return
            sim_info_b = self.get(relationship.sim_id_b)
            if sim_info_b is None:
                continue
            sim_info_b_household = sim_info_b.household
            if sim_info_b_household is None:
                continue
            if sim_info_b_household.is_played_household:
                played_sim_ids.add(sim_info_b.id)
                return
        sim_info.remove_permanently()

    def add_sims_to_zone(self, sim_list):
        self._sims_traveled_to_zone.extend(sim_list)
        if game_services.service_manager.is_traveling:
            for sim_id in sim_list:
                sim_info = self.get(sim_id)
                if sim_info is not None:
                    sim_info.load_for_travel_to_current_zone()

    def remove_sim_from_traveled_sims(self, sim_id):
        self._sims_traveled_to_zone.remove(sim_id)

    def on_spawn_sims_for_zone_spin_up(self, client):
        traveled_sim_infos = []
        for sim_id in tuple(self._sims_traveled_to_zone):
            if sim_id == 0:
                self._sims_traveled_to_zone.remove(sim_id)
            else:
                sim_info = self.get(sim_id)
                if sim_info is None:
                    logger.error('sim id {} for traveling did not spawn because sim info does not exist.', sim_id, owner='msantander')
                else:
                    traveled_sim_infos.append(sim_info)
        services.current_zone().venue_service.process_traveled_and_persisted_and_resident_sims_during_zone_spin_up(traveled_sim_infos, self._sim_infos_saved_in_zone, self._sim_infos_saved_in_plex_group, self._sim_infos_saved_in_open_street, self._sim_infos_injected_into_zone)

    def _update_greeting_relationships_on_zone_spinup(self):
        instanced_sims = list(self.instanced_sims_gen())
        for sim in instanced_sims:
            sim_info = sim.sim_info
            traveled_sim_infos = self.get_traveled_to_zone_sim_infos()
            if sim_info in traveled_sim_infos:
                for other_sim in instanced_sims:
                    other_sim_info = other_sim.sim_info
                    if sim_info is other_sim_info:
                        continue
                    if other_sim_info in traveled_sim_infos:
                        greetings.add_greeted_rel_bit(sim_info, other_sim_info)
                    else:
                        greetings.remove_greeted_rel_bit(sim_info, other_sim_info)
            elif sim_info in self._sim_infos_injected_into_zone:
                for other_sim in instanced_sims:
                    other_sim_info = other_sim.sim_info
                    if sim_info is other_sim_info:
                        continue
                    greetings.remove_greeted_rel_bit(sim_info, other_sim_info)

    def on_spawn_sim_for_zone_spin_up_completed(self, client):
        relgraph_initializable = RelgraphService.RELGRAPH_ENABLED and not RelgraphService.is_relgraph_initialized()
        for sim_info in self.values():
            instanced_sim = sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
            if instanced_sim is None:
                if sim_info.commodity_tracker is not None:
                    sim_info.commodity_tracker.start_low_level_simulation()
            elif sim_info.is_baby:
                instanced_sim.enable_baby_state()
            if relgraph_initializable:
                sim_info.push_to_relgraph()
        if not game_services.service_manager.is_traveling:
            family_tree_service = services.family_tree_service()
            family_tree_service.set_genealogy_bits(validate_current_bits=True)
        relationship_service = services.relationship_service()
        for sim_info in client.selectable_sims:
            relationship_service.send_relationship_info(sim_info.sim_id)
        for sim_info in itertools.chain(self._sim_infos_saved_in_zone, self._sim_infos_saved_in_open_street, self._sim_infos_injected_into_zone):
            if not sim_info.is_baby and sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS) is None:
                if not sim_info.lives_here:
                    sim_info.inject_into_inactive_zone(sim_info.vacation_or_home_zone_id)
                else:
                    if sim_info.travel_group is not None:
                        continue
                    sim_info.inject_into_inactive_zone(0)
        RelgraphService.relgraph_cull(self.values())
        self._update_greeting_relationships_on_zone_spinup()

    def update_greeted_relationships_on_spawn(self, sim_info):
        for other_sim in self.instanced_sims_gen():
            other_sim_info = other_sim.sim_info
            if other_sim_info is sim_info:
                continue
            greetings.remove_greeted_rel_bit(sim_info, other_sim_info)

    def try_set_sim_fame_option_to_global_option(self, sim_info):
        if not sim_info.get_gameplay_option(SimInfoGameplayOptions.FREEZE_FAME):
            tracker = sim_info.get_tracker(FameTunables.FAME_RANKED_STATISTIC)
            if tracker is not None:
                fame_value = tracker.get_value(FameTunables.FAME_RANKED_STATISTIC)
                if fame_value <= FameTunables.FAME_RANKED_STATISTIC.min_value + 1:
                    sim_info.allow_fame = not self._start_all_sims_opted_out_of_fame

    def set_start_all_sims_opted_out_of_fame(self, start_opted_out):
        self._start_all_sims_opted_out_of_fame = start_opted_out
        for sim_info in self.values():
            self.try_set_sim_fame_option_to_global_option(sim_info)

    def set_acne_enabled(self, is_enabled):
        self.acne_enabled = is_enabled
        for sim_info in self.objects:
            body_type_level_tracker = sim_info.body_type_level_tracker
            if body_type_level_tracker is None:
                continue
            body_type_level_tracker.set_acne_enabled(is_enabled)

    def set_whims_enabled(self, is_enabled):
        self._whims_enabled = is_enabled
        for sim_info in self.objects:
            whim_tracker = sim_info.whim_tracker
            if whim_tracker is None:
                continue
            whim_tracker.set_enabled(is_enabled)
            if is_enabled:
                sim_info.trait_tracker.enable_traits_of_type(TraitType.FEAR)
            else:
                sim_info.trait_tracker.disable_traits_of_type(TraitType.FEAR)

    def get_traveled_to_zone_sim_infos(self):
        result = []
        for sim_id in self._sims_traveled_to_zone:
            sim_info = self.get(sim_id)
            if sim_info is None:
                logger.error('Game does not know sim_info (id {}) who was travelling.', sim_id)
            else:
                result.append(sim_info)
        return result

    @property
    def has_any_traveled_sims(self):
        return bool(self._sims_traveled_to_zone)

    def get_sim_infos_saved_in_zone(self):
        return list(self._sim_infos_saved_in_zone)

    def get_sim_infos_saved_in_plex_group(self):
        return list(self._sim_infos_saved_in_plex_group)

    def get_sim_infos_saved_in_open_streets(self):
        return list(self._sim_infos_saved_in_open_street)

    def instantiatable_sims_info_gen(self):
        for info in self.get_all():
            if info.can_instantiate_sim:
                yield info

    def instanced_sims_gen(self, allow_hidden_flags=0):
        for info in self.get_all():
            sim = info.get_sim_instance(allow_hidden_flags=allow_hidden_flags)
            if sim is not None:
                yield sim

    def instanced_sims_on_active_lot_gen(self, allow_hidden_flags=0, include_spawn_point=False):
        for sim in self.instanced_sims_gen(allow_hidden_flags=allow_hidden_flags):
            if sim.is_on_active_lot(include_spawn_point=include_spawn_point):
                yield sim

    def instanced_sim_info_including_baby_gen(self, allow_hidden_flags=0):
        object_manager = services.object_manager()
        for sim_info in self.get_all():
            if sim_info.is_baby:
                sim_or_baby = object_manager.get(sim_info.id)
            else:
                sim_or_baby = sim_info.get_sim_instance(allow_hidden_flags=allow_hidden_flags)
            if sim_or_baby is not None:
                yield sim_info

    def instanced_sims_no_imaginary_friends(self, allow_hidden_flags:'int'=0) -> 'Sim':
        imaginary_friend_service = services.get_imaginary_friend_service()
        for info in self.get_all():
            sim = info.get_sim_instance(allow_hidden_flags=allow_hidden_flags)
            if sim is not None:
                if not imaginary_friend_service is not None and imaginary_friend_service.is_imaginary_friend(sim.id):
                    continue
                yield sim

    def get_player_npc_sim_count(self):
        npc = 0
        player = 0
        for sim in self.instanced_sims_gen(allow_hidden_flags=ALL_HIDDEN_REASONS):
            if sim.is_selectable:
                player += 1
            elif sim.sim_info.is_npc:
                npc += 1
        return (player, npc)

    def are_npc_sims_in_open_streets(self):
        return any(s.is_npc and not s.is_on_active_lot() for s in self.instanced_sims_gen(allow_hidden_flags=ALL_HIDDEN_REASONS))

    def get_sim_info_by_name(self, first_name, last_name):
        first_name = first_name.lower()
        last_name = last_name.lower()
        for info in self.get_all():
            if info.first_name.lower() == first_name and info.last_name.lower() == last_name:
                return info

    def auto_satisfy_sim_motives(self):
        for sim in self.instanced_sims_gen():
            statistics = list(sim.commodities_gen())
            for statistic in statistics:
                if not statistic.has_auto_satisfy_value():
                    continue
                statistic.set_to_auto_satisfy_value()

    def handle_event(self, sim_info, event, resolver):
        self._sim_started_startup_interaction(sim_info, event, resolver)

    def _run_preroll_autonomy(self):
        used_target_list = []
        for sim_info in self.get_sims_for_spin_up_action(SimZoneSpinUpAction.PREROLL):
            sim = sim_info.get_sim_instance()
            if sim is None:
                continue
            caches.clear_all_caches()
            sim.set_allow_route_instantly_when_hitting_marks(True)
            (interaction_started, interaction_target) = sim.run_preroll_autonomy(used_target_list)
            if interaction_started:
                logger.debug('sim: {} started interaction:{} as part of preroll autonomy.', sim, interaction_started)
                if interaction_target is not None and not interaction_target.allow_preroll_multiple_targets:
                    used_target_list.append(interaction_target)
                    logger.debug('sim: {} failed to choose interaction as part of preroll autonomy.', sim)
            else:
                logger.debug('sim: {} failed to choose interaction as part of preroll autonomy.', sim)

    def _run_startup_interactions(self, create_startup_interactions_function):
        try:
            create_startup_interactions_function()
        except Exception as e:
            logger.exception('Exception raised while trying to startup interactions.', exc=e)

    def schedule_sim_spin_up_action(self, sim_info, action, can_override=False):
        if self._sim_info_to_spin_up_action is None:
            return
        if sim_info in self._sim_info_to_spin_up_action and not can_override:
            logger.error('Setting spin up action twice for Sim:{} first:{} second:{}', sim_info, self._sim_info_to_spin_up_action[sim_info], action)
        self._sim_info_to_spin_up_action[sim_info] = action

    def get_sims_for_spin_up_action(self, action):
        if self._sim_info_to_spin_up_action is None:
            return
        results = []
        for (sim_info, scheduled_action) in self._sim_info_to_spin_up_action.items():
            if scheduled_action == action:
                results.append(sim_info)
        return results

    def restore_sim_si_state(self):
        self._super_interaction_restorer = SuperInteractionRestorer()
        self._super_interaction_restorer.restore_sim_si_state()

    def restore_sim_queued_si_state(self):
        self._super_interaction_restorer.restore_sim_queued_si_state()
        self._super_interaction_restorer = None

    def verify_travel_sims_outfits(self):
        for traveled_sim_id in self._sims_traveled_to_zone:
            sim_info = self.get(traveled_sim_id)
            if sim_info is not None and sim_info.get_current_outfit()[0] == OutfitCategory.BATHING:
                sim_info.set_current_outfit((OutfitCategory.EVERYDAY, 0))

    def drive_vehicles_on_travel(self):
        object_manager = services.object_manager()
        for traveled_sim_id in self._sims_traveled_to_zone:
            sim_info = self.get(traveled_sim_id)
            vehicle_id = sim_info._vehicle_id
            sim_info._vehicle_id = None
            if vehicle_id is None:
                continue
            sim = sim_info.get_sim_instance()
            if sim is None:
                continue
            vehicle = object_manager.get(vehicle_id)
            if vehicle is None:
                logger.error('{} traveled on a vehicle, but it does not exist.', sim, owner='rmccord')
            else:
                parented_vehicle = sim.parented_vehicle
                if parented_vehicle is not None:
                    continue
                sim.set_allow_route_instantly_when_hitting_marks(True)
                vehicle.vehicle_component.push_drive_affordance(sim)

    def run_preroll_autonomy(self):
        self._run_startup_interactions(self._run_preroll_autonomy)
        self.verify_travel_sims_outfits()
        self.drive_vehicles_on_travel()

    def push_sims_to_go_home(self):
        go_home_affordance = ui_tuning.UiTuning.GO_HOME_INTERACTION
        if go_home_affordance is None:
            return
        for sim_info in self.get_sims_for_spin_up_action(SimZoneSpinUpAction.PUSH_GO_HOME):
            sim = sim_info.get_sim_instance()
            if sim is not None:
                tolerance = sim.get_off_lot_autonomy_rule().tolerance
                if not sim.is_on_active_lot(tolerance=tolerance):
                    context = interactions.context.InteractionContext(sim, interactions.context.InteractionContext.SOURCE_SCRIPT, interactions.priority.Priority.High)
                    if sim.push_super_affordance(go_home_affordance, None, context):
                        logger.debug('sim: {} pushed to go home.', sim, owner='sscholl')
                    else:
                        logger.warn('Failed to push sim to go home from open street: {}', sim_info, owner='msantander')

    def set_aging_enabled_on_all_sims(self, is_aging_enabled_for_sim_info_fn, update_callbacks=True):
        for sim_info in self.objects:
            sim_info.set_aging_enabled(is_aging_enabled_for_sim_info_fn(sim_info), update_callbacks=update_callbacks)

    def set_aging_speed_on_all_sims(self, speed):
        for sim_info in self.objects:
            sim_info.set_aging_speed(speed)

    def set_sim_to_skip_preroll(self, sim_id):
        self._sim_ids_to_skip_preroll.add(sim_id)

    def trigger_firemeter(self):
        if self._firemeter is not None:
            self._firemeter.trigger()

    def on_loading_screen_animation_finished(self):
        for sim_info in self.objects:
            sim_info.on_loading_screen_animation_finished()
        daycare_service = services.daycare_service()
        if daycare_service is not None:
            daycare_service.on_loading_screen_animation_finished()
        self._sims_traveled_to_zone.clear()
        self._sim_infos_saved_in_open_street.clear()
        self._sim_infos_saved_in_plex_group.clear()
        self._sim_infos_saved_in_zone.clear()
        self._sim_ids_to_skip_preroll.clear()
        self._sim_infos_to_persist_carry.clear()
        self._sim_infos_injected_into_zone.clear()
        self._sim_info_to_spin_up_action = None
        self._firemeter = SimInfoFireMeter()

    def on_client_connect(self, client):
        self._sim_info_to_spin_up_action = {}

    def is_sim_id_valid(self, sim_id):
        sim = self.get(sim_id)
        return sim is not None and sim.can_instantiate_sim

    def on_sim_info_created(self):
        self._sim_info_telemetry_manager.on_sim_info_created()

    def remove_permanently(self, sim_info):
        sim_id = sim_info.id
        sim_filter_service = services.sim_filter_service()
        try:
            sim_filter_service.add_sim_id_to_global_blacklist(sim_id, SimFilterGlobalBlacklistReason.SIM_INFO_BEING_REMOVED)
            clubs.on_sim_killed_or_culled(sim_info)
            clans.on_sim_killed_or_culled(sim_info)
            sim_info.relationship_tracker.destroy_all_relationships()
            self.remove(sim_info)
            self.on_sim_info_removed(sim_info)
        finally:
            sim_filter_service.remove_sim_id_from_global_blacklist(sim_id, SimFilterGlobalBlacklistReason.SIM_INFO_BEING_REMOVED)

    def _recalculate_sim_info_cap(self):
        total = sims.household.Household.MAXIMUM_SIZE
        for lod in SimInfoLODLevel:
            if self._sim_info_cap_override is None:
                cap_count = SIM_INFO_CAP_PER_LOD.get(lod)
            else:
                cap_count = self._sim_info_cap_override.get(lod, SIM_INFO_CAP_PER_LOD.get(lod))
            if cap_count is not None:
                total += cap_count
        self.SIM_INFO_CAP = total

    def get_sim_info_cap_override(self):
        return self._sim_info_cap_override

    def get_sim_info_cap_override_per_lod(self, sim_info_lod):
        if self._sim_info_cap_override is None:
            return
        return self._sim_info_cap_override.get(sim_info_lod, None)

    def set_sim_info_cap_override(self, sim_info_lod, new_cap_level):
        if self._sim_info_cap_override is None:
            self._sim_info_cap_override = enumdict(SimInfoLODLevel)
        self._sim_info_cap_override[sim_info_lod] = new_cap_level
        self._recalculate_sim_info_cap()

    def clear_sim_info_cap_override_for_lod(self, sim_info_lod):
        if self._sim_info_cap_override is None:
            return
        if sim_info_lod not in self._sim_info_cap_override:
            return
        del self._sim_info_cap_override[sim_info_lod]
        self._recalculate_sim_info_cap()

