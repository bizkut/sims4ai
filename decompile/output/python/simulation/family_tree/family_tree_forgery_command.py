# Decompiled with unpyc3
import services
import sims4.resources
from distributor import shared_messages
from distributor.system import Distributor
from family_tree.family_tree_forgery_ops import SecretChildChosenPartnerParentElement
from family_tree.family_tree_forgery_tuning import FamilyTreeForgeryTunables
from protocolbuffers import Consts_pb2, UI_pb2
from relationships.relationship_enums import FamilyMatrixType
from server_commands.argument_helpers import SimInfoParam
from sims4 import log
from sims4.commands import CommandType
from sims4.localization import _create_localized_string
from ui.ui_dialog_picker import SimPickerRow
logger = sims4.log.Logger('Family Tree Forgery', default_owner='rdiasrenno')

@sims4.commands.Command('family_tree_forgery.show_dialog', command_type=CommandType.Live)
def show_forgery_dialog(forger_sim_id:SimInfoParam, origin_sim:SimInfoParam=None, target_sim:SimInfoParam=None, _connection=None):
    forgery_service = services.family_tree_forgery_service()
    if forgery_service is None:
        return
    msg = UI_pb2.ShowFamilyTreeForgery()
    msg.forger_sim_id = forger_sim_id.id
    if origin_sim is not None:
        msg.origin_sim_id = origin_sim.id
    if target_sim is not None:
        msg.target_sim_id = target_sim.id
    if origin_sim is not None and target_sim is not None:
        ft_service = services.family_tree_service()
        pb_all_possible_relations = []
        for forgeable_type in FamilyTreeForgeryTunables.FORGEABLE_FAMILY_TYPES:
            pb_relation_options = UI_pb2.FamilyTreeForgeryRelationOptions()
            pb_all_possible_relations.append(pb_relation_options)
            target_rel_map_item = ft_service.type_map.get_by_relationship_type(forgeable_type)
            ancestry_path = forgery_service.get_ancestry_type_path(target_rel_map_item.matrix_tuple)
            ancestry_path_relbits = []
            for ancestry_path_step in ancestry_path:
                if ancestry_path_step != (0, 0):
                    map_ancestry_path_step = (ancestry_path_step[0], ancestry_path_step[1], FamilyMatrixType.CLOSE)
                    step_map_item = ft_service.type_map.get_by_matrix_tuple(map_ancestry_path_step)
                    ancestry_path_relbits.append(step_map_item.relbit.guid64 if step_map_item is not None else -1)
                else:
                    ancestry_path_relbits.append(0)
            pb_relation_options.relbit_ids.extend(ancestry_path_relbits)
            possible_paths = forgery_service.get_possible_forgery_paths(origin_sim.id, forgeable_type, target_sim.id)
            pb_possible_paths = []
            for path in possible_paths:
                pb_path_data = UI_pb2.FamilyTreeForgeryPath()
                pb_possible_paths.append(pb_path_data)
                path_sim_ids = []
                path_forged_to_next_states = []
                for path_step in path:
                    path_sim_ids.append(path_step[0])
                    path_forged_to_next_states.append(path_step[1])
                pb_path_data.sim_ids.extend(path_sim_ids)
                pb_path_data.forged_to_next_states.extend(path_forged_to_next_states)
            pb_relation_options.possible_paths.extend(pb_possible_paths)
        msg.all_possible_relations.extend(pb_all_possible_relations)
    op = shared_messages.create_message_op(msg, Consts_pb2.MSG_SHOW_FAMILY_TREE_FORGERY)
    Distributor.instance().add_op_with_no_owner(op)

@sims4.commands.Command('family_tree_forgery.get_origin_or_target_sim', command_type=CommandType.Live)
def get_origin_or_target_sim(forger_sim:SimInfoParam, is_target:bool, opt_origin_sim:SimInfoParam=None, opt_target_sim:SimInfoParam=None, _connection=None):
    if forger_sim is None:
        sims4.commands.output('Could not find Sim to start forgery.', _connection)
        return
    picker_dialog = FamilyTreeForgeryTunables.GET_SIM_DIALOG(forger_sim)
    origin_results = services.sim_filter_service().submit_matching_filter(number_of_sims_to_find=700, sim_filter=FamilyTreeForgeryTunables.POTENTIAL_ORIGIN_SIMS_FILTER, requesting_sim_info=forger_sim, allow_yielding=False, allow_instanced_sims=True, display_dialog_only=True, gsi_source_fn='Family Tree Forgery Command: Select Origin Sim')
    target_results = services.sim_filter_service().submit_matching_filter(number_of_sims_to_find=700, sim_filter=FamilyTreeForgeryTunables.POTENTIAL_TARGET_SIMS_FILTER, requesting_sim_info=forger_sim, allow_yielding=False, allow_instanced_sims=True, display_dialog_only=True, gsi_source_fn='Family Tree Forgery Command: Select Target Sim')
    duplicate_sim_ids = [result.sim_info.sim_id for result in set(origin_results) & set(target_results)]
    if len(duplicate_sim_ids) > 0:
        logger.warn(f'Family Tree Forgery: {duplicate_sim_ids} found for both target and origin for forger {forger_sim}!', owner='rdiasrenno')
    forgery_service = services.family_tree_forgery_service()
    sims_with_existing_forgeries = [result.sim_info.sim_id for result in origin_results + target_results if forgery_service.does_sim_have_forged_edges(result.sim_info.sim_id)]
    results = target_results if is_target else origin_results
    for result in results:
        if not result.sim_info.sim_id in duplicate_sim_ids:
            if result.sim_info.sim_id in sims_with_existing_forgeries:
                continue
            dialog_row = SimPickerRow(result.sim_info.sim_id, tag=result.sim_info)
            picker_dialog.add_row(dialog_row)

    def on_selection(dialog):
        if not dialog.accepted:
            return
        chosen_sim = dialog.get_single_result_tag()
        new_origin_sim = chosen_sim if not is_target else opt_origin_sim
        new_target_sim = chosen_sim if is_target else opt_target_sim
        if new_origin_sim is not opt_origin_sim or new_target_sim is not opt_target_sim:
            show_forgery_dialog(forger_sim, new_origin_sim, new_target_sim, _connection)

    picker_dialog.show_dialog(on_response=on_selection)
    return True

@sims4.commands.Command('family_tree_forgery.select_path_step', command_type=CommandType.Live)
def select_path_step(forger_sim:SimInfoParam, sim_id_list:str, connection_name_hash:int, _connection=None):
    if forger_sim is None:
        sims4.commands.output('Could not find Sim to start forgery.', _connection)
        return
    sim_ids = sim_id_list.split('|')
    picker_dialog = FamilyTreeForgeryTunables.GET_SIM_DIALOG(forger_sim)
    sim_info_service = services.sim_info_manager()
    for sim_id_str in sim_ids:
        sim_id = int(sim_id_str)
        sim_info = sim_info_service.get(sim_id)
        if sim_info is None:
            connection_name = _create_localized_string(connection_name_hash)
            dialog_row = SimPickerRow(sim_id, name=connection_name, icon_info=FamilyTreeForgeryTunables.NONEXISTENT_SIM_ICON(None))
        else:
            dialog_row = SimPickerRow(sim_id, tag=sim_info)
        picker_dialog.add_row(dialog_row)

    def on_selection(dialog):
        if not dialog.accepted:
            return
        chosen_sim = dialog.get_single_result_tag()
        msg = UI_pb2.ShowFamilyTreeForgery()
        msg.path_sim_from_picker = chosen_sim.id
        op = shared_messages.create_message_op(msg, Consts_pb2.MSG_SHOW_FAMILY_TREE_FORGERY)
        Distributor.instance().add_op_with_no_owner(op)

    picker_dialog.show_dialog(on_response=on_selection)
    return True

@sims4.commands.Command('family_tree_forgery.complete_forgery', command_type=CommandType.Live)
def complete_forgery(forger_sim:SimInfoParam, origin_sim:SimInfoParam, target_sim:SimInfoParam, relbit_id:int, path_ids_str:str, _connection=None):
    ft_service = services.family_tree_service()
    forgery_service = services.family_tree_forgery_service()
    path_ids_str = path_ids_str.split('|')
    path_ids = []
    for sim_id_str in path_ids_str:
        path_ids.append(int(sim_id_str))
    relation_type = ft_service.type_map.get_by_relbit_id(relbit_id).relationship_type
    forgery_service.forge_connection(forger_sim, relation_type, path_ids)

@sims4.commands.Command('family_tree_forgery.set_secret_child', command_type=CommandType.Live)
def set_secret_child(pregnancy_sim:SimInfoParam, chosen_partner_parent_sim:SimInfoParam, _connection=None):
    pregnancy_tracker = pregnancy_sim.pregnancy_tracker
    if not pregnancy_tracker.is_pregnant:
        return False
    pregnancy_tracker.set_chosen_partner_parent(chosen_partner_parent_sim.sim_id if chosen_partner_parent_sim is not None else None)

@sims4.commands.Command('family_tree_forgery.set_secret_child_chosen_partner_parent', command_type=CommandType.Live)
def set_secret_child_chosen_partner_parent(pregnancy_sim:SimInfoParam, chosen_sim_type:int, _connection=None):
    if services.family_tree_forgery_service() is None:
        return
    SecretChildChosenPartnerParentElement.apply_chosen_sim(pregnancy_sim, chosen_sim_type)

