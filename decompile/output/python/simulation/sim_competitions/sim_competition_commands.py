# Decompiled with unpyc3
import services
import sims4.commands
from server_commands.argument_helpers import RequiredTargetParam
from sims4.commands import output
from sim_competitions.sim_competition_service import TournamentType

@sims4.commands.Command('sim_competition.show_ui', command_type=sims4.commands.CommandType.Live)
def show_sim_competition_ui(category:str, participant_sim:RequiredTargetParam, _connection=None):
    category_type = TournamentType(category)
    if category_type is TournamentType.INVALID:
        return
    sim = participant_sim.get_target(manager=services.sim_info_manager())
    if sim is None:
        output('No sim given when trying to enroll in a competition.', _connection)
        return
    services.get_sim_competition_service().show_competition_selector_ui(category_type, sim)

@sims4.commands.Command('sim_competition.pick_new_assignee', command_type=sims4.commands.CommandType.Live)
def pick_new_assignee(current_competition_id:int, picked_object_id:int, _connection=None):
    services.get_sim_competition_service().pick_new_assignee(picked_object_id, current_competition_id)

@sims4.commands.Command('sim_competition.pick_new_object', command_type=sims4.commands.CommandType.Live)
def pick_new_object(current_competition_id:int, selected_sim:RequiredTargetParam, _connection=None):
    sim = selected_sim.get_target(manager=services.sim_info_manager())
    if sim is None:
        output('No sim given when trying to start a competition.', _connection)
        return False
    services.get_sim_competition_service().pick_new_object(sim, current_competition_id)

@sims4.commands.Command('sim_competition.start_competition', command_type=sims4.commands.CommandType.Live)
def start_competition(competition_id:int, selected_sim:RequiredTargetParam, selected_object_id:int=None, _connection=None):
    output('Running start command!', _connection)
    sim = selected_sim.get_target(manager=services.sim_info_manager())
    if sim is None:
        output('No sim given when trying to start a competition.', _connection)
        return False
    services.get_sim_competition_service().start_competition(competition_id, sim, selected_object_id)

@sims4.commands.Command('sim_competition.print_highest_placement_index')
def print_highest_placement_index(selected_sim:RequiredTargetParam, skip_not_participated=False, _connection=None):
    sim = selected_sim.get_target(manager=services.sim_info_manager())
    if sim is None:
        output('No sim given.', _connection)
        return False
    output(f'All placement indexes for sim {sim.full_name}:', _connection)
    sc_service = services.get_sim_competition_service()
    all_competitions = sc_service.get_all_competition_ids()
    for competition_id in all_competitions:
        competition = sc_service.try_get_competition_by_id(competition_id)
        highest_placement = sc_service.try_get_highest_placement(sim.sim_id, competition_id)
        if skip_not_participated and highest_placement is None:
            continue
        output(f'\t{competition}({competition_id}): {highest_placement}', _connection)
    return True

@sims4.commands.Command('sim_competition.print_available_competitions')
def print_unlocked_competitions(selected_sim:RequiredTargetParam, _connection=None):
    sim = selected_sim.get_target(manager=services.sim_info_manager())
    if sim is None:
        output('No sim given when trying to start a competition.', _connection)
        return False
    output('Unlocked competitions (name, guid):', _connection)
    competitions = services.get_sim_competition_service()._get_unlocked_competitions(sim)
    for competition in competitions:
        output(f'\t{competition}, {competition.guid64}', _connection)
    return True

