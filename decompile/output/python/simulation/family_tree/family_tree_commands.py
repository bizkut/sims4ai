# Decompiled with unpyc3
import services
import sims4
from family_tree.family_tree_data_structures import FamilyRelationBitFlags, FamilyTreeNode
from server_commands.argument_helpers import OptionalSimInfoParam, get_optional_target, OptionalTargetParam
from sims4 import log
from sims4.commands import CommandType
logger = log.Logger('Family Tree', default_owner='sersanchez')

@sims4.commands.Command('family_tree.add_sim_as_node')
def add_node_from_sim(opt_sim:OptionalSimInfoParam=None, _connection=None):
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    sim_info = get_optional_target(opt_sim, target_type=OptionalSimInfoParam, _connection=_connection)
    if sim_info is None:
        sims4.commands.output('Could not obtain the Sim Info.', _connection)
        return False
    if family_tree_service.is_sim_id_in_graph(sim_info.id):
        sims4.commands.output('A node already exists with the Sim Id of the Sim Info provided.', _connection)
        return False
    family_tree_service.add_sim_as_node(sim_info)
    return True

@sims4.commands.Command('family_tree.add_node')
def add_node(sim_id:int=None, _connection=None):
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    if sim_id is None:
        sims4.commands.output('No Sim Id provided.', _connection)
        return False
    if family_tree_service.is_sim_id_in_graph(sim_id):
        sims4.commands.output("Couldn't add a Node to the Family Tree with sim_id = {} since it is already present".format(sim_id), _connection)
        return False
    family_tree_service.add_node(FamilyTreeNode(sim_id=sim_id))
    sims4.commands.output('Added a new Node to the Family Tree with sim_id = {}'.format(sim_id), _connection)
    return True

@sims4.commands.Command('family_tree.set_adjacent_relationship')
def set_adjacent_relationship(src_sim_id:int=None, dst_sim_id:int=None, relationship=None, update_relbits:bool=False, _connection=None):
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    if not (family_tree_service.is_sim_id_in_graph(src_sim_id) and family_tree_service.is_sim_id_in_graph(dst_sim_id)):
        sims4.commands.output('Could not find the sims in the graph', _connection)
        return False
    items = FamilyRelationBitFlags.items()
    relationship_enum = None
    if relationship is not None:
        relationship_enum = next((x[1] for x in items if x[0] == relationship), None)
    if relationship_enum is None:
        names = list(map(lambda x: x[0], items))
        sims4.commands.output('No relationship value provided. Provide one out of these possibilities: {}'.format(names), _connection)
        return
    family_tree_service.set_family_relation(src_sim_id, dst_sim_id, relationship_enum)
    if update_relbits:
        sim_info_manager = services.sim_info_manager()
        involved_sim_infos = [sim_info_manager.get(src_sim_id), sim_info_manager.get(dst_sim_id)]
        family_tree_service.set_genealogy_bits(involved_sim_infos)
    return True

@sims4.commands.Command('family_tree.debug_setup')
def debug_setup(_connection=None):
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    family_tree_service.call_debug_setup()

@sims4.commands.Command('family_tree.print_immediate_family_debug')
def print_immediate_family_debug(sim_id:int=1, _connection=None):
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    sims4.commands.output(f'SimId {sim_id}"s Immediate Family:"', _connection)
    for family_member_id in family_tree_service.get_immediate_family_sim_ids_gen(sim_id):
        sims4.commands.output(f'\t{family_member_id}', _connection)

@sims4.commands.Command('family_tree.print_immediate_family')
def print_immediate_family(sim_id:OptionalTargetParam=None, _connection=None):
    sim_info = None
    if sim_id is None:
        sim_info = services.get_active_sim()
        sim_id = sim_info.id
    else:
        sim_info = services.sim_info_manager().get(sim_id)
    if sim_id is None:
        sims4.commands.output('Invalid Sim ID!', _connection)
    if sim_info is None:
        sims4.commands.output('Invalid Sim Info!', _connection)
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    sims4.commands.output(f'{sim_info.first_name}"s Immediate Family:"', _connection)
    for family_member in family_tree_service.get_immediate_family_sim_infos_gen(sim_id):
        sims4.commands.output(f'\t{family_member.full_name}', _connection)

@sims4.commands.Command('family_tree.show_family_tree', command_type=sims4.commands.CommandType.Live)
def family_tree_show_family_tree(sim_id:int, pov_sim_id:int=None, _connection=None):
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    if sim_id is None:
        active_sim_info = services.active_sim_info()
        if active_sim_info:
            sim_id = active_sim_info.id
            sims4.commands.output(f'Invalid Sim Id provided, replacing by the active sim id {sim_id}...', _connection)
        else:
            sims4.commands.output("Invalid Sim Id provided, couldn't find active sim id. Aborting...", _connection)
            return False
    family_tree_service.show_family_tree(sim_id, pov_sim_id)

@sims4.commands.Command('family_tree.populate_family_tree_ui', command_type=sims4.commands.CommandType.Live)
def family_tree_populate_ui(sim_id:int, pov_sim_id:int=None, _connection=None):
    family_tree_service = services.family_tree_service()
    if family_tree_service is None:
        sims4.commands.output('Could not fetch the Family Tree Service.', _connection)
        return False
    family_tree_service.populate_family_tree_ui(sim_id, pov_sim_id)

