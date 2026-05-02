# Decompiled with unpyc3
from distributor import shared_messages
from distributor.system import Distributor
from dynasty.dynasty import Dynasty, DynastyMessageType
from dynasty.dynasty_enums import RemoveMemberReason
from dynasty.dynasty_values import DynastyValue
from event_testing.resolver import DoubleSimResolver
from protocolbuffers import GameplaySaveData_pb2, UI_pb2, Consts_pb2
import services
import operator
import sims4.commands
import sims4.log
from google.protobuf import text_format
from server_commands.argument_helpers import OptionalSimInfoParam, get_optional_target
from sims4.commands import CommandType
from sims4.common import Pack
from dynasty.dynasty_tunings import DynastyTunables
from ui.ui_dialog_picker import SimPickerRow
logger = sims4.log.Logger('Dynasty')
DYNASTY_CREATION_MODE = 0
DYNASTY_CREATION_BASED_OTHERS_MODE = 1
DYNASTY_HEAD_VIEW_MODE = 2
DYNASTY_MEMBER_VIEW_MODE = 3
DYNASTY_NON_MEMBER_VIEW_MODE = 4

def _get_predefined_members(dynasty_service, sim_id):
    main_sim_info = services.sim_info_manager().get(sim_id)
    valid_sim_infos = []
    sim_filter_service = services.sim_filter_service()
    relationship_service = services.relationship_service()
    relbits = DynastyTunables.MEMBERS_AUTOPOPULATED_RELBITS
    for sim_info in services.sim_info_manager().get_all():
        resolver = DoubleSimResolver(main_sim_info, sim_info)
        if dynasty_service.get_sim_dynasty(sim_info.sim_id):
            continue
        found_relbit = False
        for rel_bit in relbits:
            if relationship_service.has_bit(main_sim_info.sim_id, sim_info.sim_id, rel_bit):
                found_relbit = True
                break
        if not found_relbit:
            pass
        elif not DynastyTunables.MEMBER_PICKER_HEAD_TESTS.run_tests(resolver):
            pass
        else:
            results = sim_filter_service.submit_filter(DynastyTunables.MEMBER_PICKER_SIM_FILTER, callback=None, requesting_sim_info=main_sim_info, sim_constraints=(sim_info.sim_id,), include_rabbithole_sims=True, allow_yielding=False)
            if results:
                valid_sim_infos.append((sim_info, results[0].score))
    for (sim_info, _) in sorted(valid_sim_infos, key=operator.itemgetter(1), reverse=True):
        yield sim_info.sim_id

def _generate_eligible_sims_list(existing_member_sim_ids, include_existing_members:bool=False):
    active_sim_info = services.active_sim_info()
    test = DynastyTunables.MEMBER_PICKER_HEAD_TESTS
    sim_filter_service = services.sim_filter_service()
    valid_sim_infos = []
    family_tree_service = services.family_tree_service()
    for sim_info in services.sim_info_manager().get_all():
        if not include_existing_members:
            if sim_info.sim_id in existing_member_sim_ids:
                continue
            resolver = DoubleSimResolver(active_sim_info, sim_info)
            if not test.run_tests(resolver):
                continue
        results = sim_filter_service.submit_filter(DynastyTunables.MEMBER_PICKER_SIM_FILTER, callback=None, requesting_sim_info=active_sim_info, sim_constraints=(sim_info.sim_id,), include_rabbithole_sims=True, allow_yielding=False)
        if results:
            valid_sim_infos.append((sim_info, results[0].score))
    for sim_id in existing_member_sim_ids:
        if sim_id == active_sim_info.sim_id:
            if include_existing_members:
                valid_sim_infos.append((sim_info, 1))
                if family_tree_service is not None:
                    family_sim_info = family_tree_service.get_family_sim_infos_gen(sim_id)
                    sim_member_info = services.sim_info_manager().get(sim_id)
                    for sim_info in family_sim_info:
                        if not any(sim == sim_info for (sim, _) in valid_sim_infos):
                            if sim_info.sim_id in existing_member_sim_ids:
                                continue
                            resolver = DoubleSimResolver(sim_info, sim_member_info)
                            if not DynastyTunables.MEMBER_PICKER_MEMBER_TESTS.run_tests(resolver):
                                continue
                            results = sim_filter_service.submit_filter(DynastyTunables.MEMBER_PICKER_SIM_FILTER, callback=None, requesting_sim_info=sim_member_info, sim_constraints=(sim_info.sim_id,), allow_yielding=False)
                            if results:
                                valid_sim_infos.append((sim_info, results[0].score))
        elif family_tree_service is not None:
            family_sim_info = family_tree_service.get_family_sim_infos_gen(sim_id)
            sim_member_info = services.sim_info_manager().get(sim_id)
            for sim_info in family_sim_info:
                if not any(sim == sim_info for (sim, _) in valid_sim_infos):
                    if sim_info.sim_id in existing_member_sim_ids:
                        continue
                    resolver = DoubleSimResolver(sim_info, sim_member_info)
                    if not DynastyTunables.MEMBER_PICKER_MEMBER_TESTS.run_tests(resolver):
                        continue
                    results = sim_filter_service.submit_filter(DynastyTunables.MEMBER_PICKER_SIM_FILTER, callback=None, requesting_sim_info=sim_member_info, sim_constraints=(sim_info.sim_id,), allow_yielding=False)
                    if results:
                        valid_sim_infos.append((sim_info, results[0].score))
    return valid_sim_infos

@sims4.commands.Command('dynasty.found_dynasty', command_type=sims4.commands.CommandType.DebugOnly)
def found_dynasty(opt_sim:OptionalSimInfoParam=None, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    proto = GameplaySaveData_pb2.SetDynastyData()
    proto.head_sim_id = sim_info.id
    services.dynasty_service().add_dynasty(dynasty_data=proto)
    dynasty = services.dynasty_service().get_sim_dynasty(sim_id=sim_info.id)
    return dynasty is not None

@sims4.commands.Command('dynasty.found_dynasty_with_relatives', command_type=sims4.commands.CommandType.Automation)
def found_dynasty_with_relatives(opt_sim:OptionalSimInfoParam=None, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    proto = GameplaySaveData_pb2.SetDynastyData()
    proto.head_sim_id = sim_info.id
    dynasty_service = services.dynasty_service()
    dynasty_service.add_dynasty(dynasty_data=proto)
    dynasty = services.dynasty_service().get_sim_dynasty(sim_id=sim_info.id)
    for member_id in _get_predefined_members(dynasty_service, sim_info.id):
        sim_info = services.sim_info_manager().get(member_id)
        if sim_info is not None:
            dynasty.add_member(sim_info, update_client=True)
    return dynasty is not None

@sims4.commands.Command('dynasty.create_dynasty', command_type=CommandType.Live)
def create_dynasty(dynasty_data:str=None, from_existing_dynasty:bool=False, _connection=None):
    if dynasty_data is None:
        return False
    proto = GameplaySaveData_pb2.SetDynastyData()
    text_format.Merge(dynasty_data, proto)
    services.dynasty_service().add_dynasty(dynasty_data=proto, from_existing_dynasty=from_existing_dynasty)

@sims4.commands.Command('dynasty.update_dynasty', command_type=CommandType.Live)
def update_dynasty(dynasty_data:str=None, _connection=None):
    if dynasty_data is None:
        return False
    proto = GameplaySaveData_pb2.SetDynastyData()
    text_format.Merge(dynasty_data, proto)
    dynasty = services.dynasty_service().get_dynasty(proto.dynasty_id)
    if dynasty is None:
        return
    dynasty.update_from_data(dynasty_data=proto)

@sims4.commands.Command('dynasty.show_dynasties', command_type=sims4.commands.CommandType.Automation)
def show_dynasties(_connection=None):
    dynasties = services.dynasty_service().get_all_dynasties()
    if not dynasties:
        log = 'Dynasty; Status:NoDynasties'
        sims4.commands.automation_output(log, _connection)
        sims4.commands.cheat_output(log, _connection)
        return
    log = 'Dynasty; Status:Begin'
    sims4.commands.automation_output(log, _connection)
    sims4.commands.cheat_output(log, _connection)
    for (dynasty_id, dynasty) in dynasties.items():
        head_sim_info = dynasty.get_head_sim_info()
        log = 'Dynasty; Status:Data, DynastyId:{}, DynastyName:{}, DynastyHeadSimName:{}, DynastyHeadSimID:{}'.format(dynasty_id, dynasty.name, head_sim_info, head_sim_info.id)
        sims4.commands.automation_output(log, _connection)
        sims4.commands.cheat_output(log, _connection)
    log = 'Dynasty; Status:End'
    sims4.commands.automation_output(log, _connection)
    sims4.commands.cheat_output(log, _connection)

@sims4.commands.Command('dynasty.add_member', command_type=CommandType.DebugOnly)
def add_member(opt_sim:OptionalSimInfoParam=None, dynasty_id:int=0, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    if dynasty_id == 0:
        dynasty = services.dynasty_service().get_sim_dynasty(services.active_sim_info().id)
        if dynasty is not None:
            dynasty_id = dynasty.id
    services.dynasty_service().add_member_to_dynasty(dynasty_id, sim_info, update_client=True)

@sims4.commands.Command('dynasty.remove_member', command_type=CommandType.Live)
def remove_member(opt_sim:OptionalSimInfoParam=None, dynasty_id:int=0, update_client:bool=False, removed_forcefully:bool=False, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    if dynasty_id == 0:
        dynasty = services.dynasty_service().get_sim_dynasty(services.get_active_sim().id)
        if dynasty is not None:
            dynasty_id = dynasty.id
    remove_reason = RemoveMemberReason.KICKED_OUT if removed_forcefully else RemoveMemberReason.LEFT_DYNASTY
    services.dynasty_service().remove_member_from_dynasty(dynasty_id, sim_info.id, remove_reason=remove_reason, update_client=update_client)

@sims4.commands.Command('dynasty.add_member_prestige', command_type=CommandType.Live)
def add_member_prestige(opt_sim:OptionalSimInfoParam=None, prestige_value:float=0, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    dynasty = services.dynasty_service().get_sim_dynasty(sim_info.id)
    if dynasty is None:
        sims4.commands.output('Sim {}, does not have a dynasty'.format(sim_info), _connection)
        return False
    dynasty.update_individual_prestige(sim_info, prestige_value, update_total_prestige=True)

@sims4.commands.Command('dynasty.show_members', command_type=sims4.commands.CommandType.Automation)
def show_members(dynasty_id:int=0, _connection=None):
    if dynasty_id == 0:
        dynasty = services.dynasty_service().get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = services.dynasty_service().get_dynasty(dynasty_id)
    if dynasty is None:
        log = 'DynastyMember; Status:NoDynasty'
        sims4.commands.automation_output(log, _connection)
        sims4.commands.cheat_output(log, _connection)
        return
    log = 'DynastyMember; Status:Begin'
    sims4.commands.automation_output(log, _connection)
    sims4.commands.cheat_output(log, _connection)
    for member_id in dynasty.get_members():
        sim_info = services.sim_info_manager().get(member_id)
        if sim_info is None:
            log = 'DynastyMember; Status:NoMember'
            sims4.commands.automation_output(log, _connection)
            sims4.commands.cheat_output(log, _connection)
        else:
            log = 'DynastyMember; Status:Data, SimName:{}, SimId:{}'.format(sim_info, sim_info.id)
            sims4.commands.automation_output(log, _connection)
            sims4.commands.cheat_output(log, _connection)
    log = 'DynastyMember; Status:End'
    sims4.commands.automation_output(log, _connection)
    sims4.commands.cheat_output(log, _connection)

@sims4.commands.Command('dynasty.add_value', command_type=CommandType.DebugOnly)
def add_value(dynasty_value_id:int=0, dynasty_id:int=0, _connection=None):
    if dynasty_id == 0:
        dynasty = services.dynasty_service().get_sim_dynasty(services.active_sim_info().id)
    else:
        dynasty = services.dynasty_service().get_dynasty(dynasty_id)
    if dynasty is None:
        sims4.commands.output('Enter a valid dynasty id', _connection)
        return
    snippet_manager = services.get_instance_manager(sims4.resources.Types.SNIPPET)
    dynasty_value = snippet_manager.get(dynasty_value_id)
    if dynasty_value is None:
        sims4.commands.output('Enter a valid dynasty value id', _connection)
        return
    dynasty.update_dynasty_values([dynasty_value_id], [])

@sims4.commands.Command('dynasty.remove_value', command_type=CommandType.DebugOnly)
def remove_value(dynasty_id:int=0, dynasty_value_id:int=0, _connection=None):
    if dynasty_id == 0:
        dynasty = services.dynasty_service().get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = services.dynasty_service().get_dynasty(dynasty_id)
    if dynasty is None:
        sims4.commands.output('Enter a valid dynasty id', _connection)
        return
    dynasty.update_dynasty_values([], [dynasty_value_id])

@sims4.commands.Command('dynasty.show_values', command_type=sims4.commands.CommandType.DebugOnly)
def show_values(dynasty_id:int=0, _connection=None):
    if dynasty_id == 0:
        dynasty = services.dynasty_service().get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = services.dynasty_service().get_dynasty(dynasty_id)
    if dynasty is None:
        sims4.commands.output('Enter a valid dynasty id', _connection)
        return
    for (dynasty_value_id, dynasty_value) in dynasty.get_values().items():
        sims4.commands.output('id:{}, {}'.format(dynasty_value_id, dynasty_value), _connection)

@sims4.commands.Command('dynasty.show_all_values', command_type=sims4.commands.CommandType.DebugOnly)
def show_all_values(_connection=None):
    for dynasty_value in services.snippet_manager().get_ordered_types(only_subclasses_of=DynastyValue):
        sims4.commands.output('id:{}, {}'.format(dynasty_value.guid64, dynasty_value), _connection)

@sims4.commands.Command('dynasty.add_alliance', command_type=sims4.commands.CommandType.Live)
def add_alliance(dynasty_id:int=0, dynasty_id_2:int=0, _connection=None):
    dynasty_service = services.dynasty_service()
    if dynasty_id == 0:
        dynasty = dynasty_service.get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = dynasty_service.get_dynasty(dynasty_id)
    if dynasty is None:
        sims4.commands.output('Enter a valid dynasty id for dynasty 1', _connection)
        return
    target_dynasty = dynasty_service.get_dynasty(dynasty_id_2)
    if target_dynasty is None:
        sims4.commands.output('Enter a valid dynasty id for dynasty 2', _connection)
        return
    dynasty_service.add_alliance(dynasty, target_dynasty)

@sims4.commands.Command('dynasty.add_rivalry', command_type=sims4.commands.CommandType.Live)
def add_rivalry(dynasty_id:int=0, dynasty_id_2:int=0, _connection=None):
    dynasty_service = services.dynasty_service()
    if dynasty_id == 0:
        dynasty = dynasty_service.get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = dynasty_service.get_dynasty(dynasty_id)
    if dynasty is None:
        sims4.commands.output('Enter a valid dynasty id for dynasty 1', _connection)
        return
    target_dynasty = dynasty_service.get_dynasty(dynasty_id_2)
    if target_dynasty is None:
        sims4.commands.output('Enter a valid dynasty id for dynasty 2', _connection)
        return
    dynasty_service.add_rivalry(dynasty, target_dynasty)

@sims4.commands.Command('dynasty.show_add_value_picker', command_type=sims4.commands.CommandType.Live)
def show_add_value_picker(is_skill_picker:bool=True, *excluded_values_ids:int, _connection=None):
    if is_skill_picker:
        dialog = DynastyTunables.DYNASTY_SKILL_PICKER(None)
    else:
        dialog = DynastyTunables.DYNASTY_IDEAL_PICKER(None)
    for dynasty_value in services.snippet_manager().get_ordered_types(only_subclasses_of=DynastyValue):
        if not dynasty_value.is_available():
            continue
        value = dynasty_value()
        if is_skill_picker:
            if dynasty_value.value_type == DynastyTunables.DYNASTY_SKILL_TYPE:
                if value.skill is None:
                    continue
                for row in value.create_row_value(excluded_values_ids):
                    dialog.add_row(row)
                if dynasty_value.value_type == DynastyTunables.DYNASTY_IDEAL_TYPE:
                    for row in value.create_row_value(excluded_values_ids):
                        dialog.add_row(row)
        elif dynasty_value.value_type == DynastyTunables.DYNASTY_IDEAL_TYPE:
            for row in value.create_row_value(excluded_values_ids):
                dialog.add_row(row)
    dialog.show_dialog()
    return True

@sims4.commands.Command('dynasty.set_heir', command_type=CommandType.Live)
def set_heir(opt_sim:OptionalSimInfoParam=None, dynasty_id:int=0, update_client:bool=False, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    dynasty_service = services.dynasty_service()
    if dynasty_id == 0:
        dynasty = dynasty_service.get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = dynasty_service.get_dynasty(dynasty_id)
    if dynasty is not None:
        dynasty.set_heir(sim_info.id, update_client)

@sims4.commands.Command('dynasty.remove_heir', command_type=CommandType.Live)
def remove_heir(dynasty_id:int=0, update_client:bool=False, _connection=None):
    dynasty_service = services.dynasty_service()
    if dynasty_id == 0:
        dynasty = dynasty_service.get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = dynasty_service.get_dynasty(dynasty_id)
    if dynasty is not None and dynasty.get_heir_sim_id() != 0:
        dynasty.set_heir(0, update_client)

@sims4.commands.Command('dynasty.set_head', command_type=CommandType.Live)
def set_head(opt_sim:OptionalSimInfoParam=None, dynasty_id:int=0, update_client:bool=False, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    dynasty_service = services.dynasty_service()
    if dynasty_id == 0:
        dynasty = dynasty_service.get_sim_dynasty(services.get_active_sim().id)
    else:
        dynasty = dynasty_service.get_dynasty(dynasty_id)
    if dynasty is not None:
        dynasty.set_head(sim_info.id, update_client=update_client)

@sims4.commands.Command('dynasty.set_black_sheep', command_type=CommandType.Live)
def set_black_sheep(opt_sim:OptionalSimInfoParam=None, update_client:bool=True, negate:bool=False, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        sims4.commands.output('Enter a valid sim', _connection)
        return False
    dynasty_service = services.dynasty_service()
    dynasty = dynasty_service.get_sim_dynasty(sim_info.sim_id)
    if dynasty is not None:
        dynasty.set_black_sheep(sim_info, negate, update_client)

@sims4.commands.Command('dynasty.verify_black_sheep_sim', command_type=CommandType.Automation)
def verify_black_sheep_sim(opt_sim:OptionalSimInfoParam=None, dynasty_id=None, _connection=None):
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        sims4.commands.output('Enter a valid sim', _connection)
        return False
    dynasty_service = services.dynasty_service()
    if dynasty_id is None:
        dynasty = dynasty_service.get_sim_dynasty(sim_info.sim_id)
    else:
        dynasty = dynasty_service.get_dynasty(int(dynasty_id))
    if dynasty is None:
        sims4.commands.output('The sim does not have a dynasty.', _connection)
        return True
    is_black_sheep = sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT)
    sims4.commands.automation_output('BlackSheepAvailable; Available:{}, DynastyId:{}, SimId:{}'.format(is_black_sheep, dynasty.id, sim_info.id), _connection)
    return True

@sims4.commands.Command('dynasty.verify_black_sheep_dynasty', command_type=CommandType.Automation)
def verify_black_sheep_dynasty(dynasty_id, _connection=None):
    dynasty_service = services.dynasty_service()
    dynasty = dynasty_service.get_dynasty(int(dynasty_id))
    if dynasty is None:
        sims4.commands.output('Enter a valid dynasty id.', _connection)
        return False
    black_sheep_found = False
    for member_id in dynasty.get_members():
        sim_info = services.sim_info_manager().get(member_id)
        if sim_info is not None and sim_info.has_trait(DynastyTunables.BLACK_SHEEP_TRAIT):
            sims4.commands.output('Sim:{} is a black sheep of dynasty:{}'.format(sim_info, dynasty.name), _connection)
            black_sheep_found = True
    if not black_sheep_found:
        sims4.commands.output('No black sheep found in dynasty:{}'.format(dynasty.name), _connection)
    return True

@sims4.commands.Command('dynasty.remove_dynasty', command_type=CommandType.Live)
def remove_dynasty(dynasty_id:int=0, update_client:bool=False, _connection=None):
    if dynasty_id == 0:
        return False
    dynasty_service = services.dynasty_service()
    dynasty = dynasty_service.get_dynasty(dynasty_id)
    if dynasty is not None:
        dynasty_service.remove_dynasty(dynasty)

@sims4.commands.Command('dynasty.head_step_down', command_type=CommandType.Live)
def head_step_down(heir_sim:OptionalSimInfoParam=None, _connection=None):
    sim_info = get_optional_target(heir_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        return False
    dynasty_service = services.dynasty_service()
    dynasty = dynasty_service.get_sim_dynasty(sim_info.id)
    if dynasty is not None:
        dynasty.set_head(sim_info.id, reason_step_down=True)
        dynasty.distribute_dynasty_msg(DynastyMessageType.UPDATE)

@sims4.commands.Command('dynasty.show_add_member_picker', command_type=sims4.commands.CommandType.Live)
def show_add_member_picker(is_heir_picker:bool=False, spouse_sim_id:int=0, *excluded_sim_ids:int, _connection=None):
    active_sim_info = services.active_sim_info()
    dialog = DynastyTunables.MEMBER_PICKER_DIALOG(active_sim_info)
    if spouse_sim_id != 0:
        dialog.title = DynastyTunables.DYNASTY_UI_TEXT.dynasty_select_head_title
        dialog.max_selectable = 1
        spouse_row = SimPickerRow(spouse_sim_id)
        spouse_row.is_enable = spouse_sim_id not in excluded_sim_ids
        dialog.add_row(spouse_row)
        actor_second_spouse_info = services.sim_info_manager().get(spouse_sim_id)
        actor_spouse_sim_id = actor_second_spouse_info.relationship_tracker.spouse_sim_id
        actor_spouse_row = SimPickerRow(actor_spouse_sim_id)
        actor_spouse_row.is_enable = actor_spouse_sim_id not in excluded_sim_ids
        dialog.add_row(actor_spouse_row)
    elif is_heir_picker:
        dialog.title = DynastyTunables.DYNASTY_UI_TEXT.dynasty_select_heir_title
        dialog.max_selectable = 1
        test = DynastyTunables.VALID_HEIR_TESTS
        for sim_id in excluded_sim_ids:
            sim_info = services.sim_info_manager().get(sim_id)
            resolver = DoubleSimResolver(sim_info, active_sim_info)
            if not test.run_tests(resolver):
                continue
            dialog.add_row(SimPickerRow(sim_id))
    else:
        valid_sim_infos = _generate_eligible_sims_list(excluded_sim_ids)
        for (sim_info, _) in sorted(valid_sim_infos, key=operator.itemgetter(1), reverse=True):
            dialog_row = SimPickerRow(sim_info.sim_id, tag=sim_info)
            resolver = DoubleSimResolver(active_sim_info, sim_info)
            is_enable = dialog_row.is_enable = DynastyTunables.MEMBER_PICKER_CELL_ENABLED_TESTS.run_tests(resolver)
            if not is_enable:
                if is_enable.tooltip is not None:
                    dialog_row.row_tooltip = lambda *_, t=is_enable.tooltip(active_sim_info, sim_info): t
            dialog.add_row(dialog_row)
    dialog.show_dialog()
    return True

@sims4.commands.Command('dynasty.request_show_dynasty_configurator', command_type=CommandType.Live)
def request_show_dynasty_configurator(sim_id:int=0, dynasty_id:int=0, view_my_dynasty_mode:bool=False, from_marriage:bool=False, _connection=None):
    msg = UI_pb2.ShowDynastyConfigurator()
    dynasty_service = services.dynasty_service()
    if dynasty_id == 0 and not view_my_dynasty_mode:
        dynasty = dynasty_service.get_sim_dynasty(sim_id)
        if dynasty:
            msg.view_type = DYNASTY_CREATION_BASED_OTHERS_MODE
            msg.first_spouse = sim_id
            msg.second_spouse = 0
            if from_marriage:
                actor_sim_info = services.sim_info_manager().get(sim_id)
                actor_spouse_sim_id = actor_sim_info.relationship_tracker.spouse_sim_id
                if actor_spouse_sim_id is not None:
                    msg.second_spouse = actor_spouse_sim_id
        else:
            msg.view_type = DYNASTY_CREATION_MODE
            predefined_members = list(_get_predefined_members(dynasty_service, sim_id))
            msg.predefined_members.append(sim_id)
            for member in predefined_members:
                msg.predefined_members.append(member)
    else:
        if view_my_dynasty_mode:
            dynasty = dynasty_service.get_sim_dynasty(sim_id)
            dynasty_id = dynasty.id
        else:
            dynasty = dynasty_service.get_dynasty(dynasty_id)
        if dynasty is None:
            logger.error('The dynasty does not exist.')
            return False
        msg.dynasty_id = dynasty_id
        if sim_id in dynasty.get_members():
            head_sim = dynasty.get_head_sim_info()
            if head_sim.id == sim_id:
                msg.view_type = DYNASTY_HEAD_VIEW_MODE
            else:
                msg.view_type = DYNASTY_MEMBER_VIEW_MODE
        else:
            dynasty.create_and_send_prestige_unity_stat_msg()
            msg.view_type = DYNASTY_NON_MEMBER_VIEW_MODE
    if hasattr(msg, 'raw_eligible_sim_count'):
        if dynasty is None:
            eligible_sims = _generate_eligible_sims_list([], True)
        else:
            eligible_sims = _generate_eligible_sims_list(list(dynasty.get_members()), True)
        msg.raw_eligible_sim_count = len(eligible_sims)
    op = shared_messages.create_message_op(msg, Consts_pb2.MSG_SHOW_DYNASTY_CONFIGURATOR)
    Distributor.instance().add_op_with_no_owner(op)

@sims4.commands.Command('dynasty.set_dynasty_child', command_type=CommandType.Live)
def set_dynasty_child(parent_sim_id:int, dynasty_id:int, _connection=None):
    dynasty_service = services.dynasty_service()
    if dynasty_service is None:
        return
    if dynasty_id == 0:
        return
    dynasty_service.select_dynasty_offspring(parent_sim_id, dynasty_id)

@sims4.commands.Command('dynasty.set_dynasty_name_description', command_type=CommandType.Live)
def set_dynasty_name_description(dynasty_id:int=0, dynasty_name:str='', dynasty_description:str='', _connection=None):
    if dynasty_id == 0:
        return
    dynasty_service = services.dynasty_service()
    if dynasty_service is None:
        return
    dynasty = dynasty_service.get_dynasty(dynasty_id)
    if dynasty is not None:
        dynasty.set_name_and_description(dynasty_name, dynasty_description)
        dynasty.distribute_dynasty_msg(DynastyMessageType.UPDATE)

@sims4.commands.Command('dynasty.invite_to_dynasty', command_type=CommandType.Live)
def invite_to_dynasty(sim_in_dynasty:OptionalSimInfoParam=None, sim_to_invite:OptionalSimInfoParam=None, _connection=None):
    sim_info = get_optional_target(sim_to_invite, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_in_dynasty == 0 or sim_info is None:
        return
    dynasty_service = services.dynasty_service()
    dynasty = dynasty_service.get_sim_dynasty(sim_in_dynasty)
    if dynasty is None:
        return
    dynasty_service.add_member_to_dynasty(dynasty.id, sim_info)

@sims4.commands.Command('dynasty.set_dynasty_prestige_decay_enabled', pack=Pack.EP21, command_type=CommandType.Live)
def set_dynasty_prestige_decay_enabled(enabled:bool=False, _connection=None):
    dynasty_service = services.dynasty_service()
    if dynasty_service is not None:
        dynasty_service.set_prestige_decay_enabled(enabled)

