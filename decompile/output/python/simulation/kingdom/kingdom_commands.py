# Decompiled with unpyc3
import services
import sims4.commands
from google.protobuf import text_format
from kingdom.kingdom_tuning import KingdomTuning
from protocolbuffers import Kingdom_pb2
from server_commands.argument_helpers import OptionalSimInfoParam, get_optional_target
from sims4.commands import CommandType

@sims4.commands.Command('kingdom.send_available_decrees', command_type=CommandType.Live)
def send_available_decrees(_connection=None):
    kingdom_service = services.kingdom_service()
    zone = services.current_zone()
    return kingdom_service.send_available_decrees_message(zone.neighborhood_id)

@sims4.commands.Command('kingdom.set_enacted_decrees', command_type=CommandType.Live)
def set_enacted_decrees(enacted_decrees:str, _connection=None):
    kingdom_service = services.kingdom_service()
    zone = services.current_zone()
    sim_info = services.active_sim_info()
    return kingdom_service.set_enacted_decrees(sim_info, zone.neighborhood_id, enacted_decrees)

@sims4.commands.Command('kingdom.update_titles', command_type=CommandType.Live)
def update_titles(titles_message:str, _connection=None):
    titles = Kingdom_pb2.KingdomUpdatedTitles()
    text_format.Merge(titles_message, titles)
    kingdom_service = services.kingdom_service()
    kingdom_service.set_kingdom_titles(titles)

@sims4.commands.Command('kingdom.show_ballroom_ui', command_type=CommandType.Live)
def show_ballroom_ui(opt_sim:OptionalSimInfoParam, _connection=None):
    sim = get_optional_target(opt_sim, _connection, target_type=OptionalSimInfoParam)
    if sim is None:
        sims4.commands.output('Invalid sim: {} provided.'.format(opt_sim), _connection)
        return
    situation_manager = services.get_zone_situation_manager()
    situation_manager.send_situation_start_ui(sim, situations_available=[KingdomTuning.BALLROOM_SITUATION])

@sims4.commands.Command('kingdom.set_default_pronouns', command_type=CommandType.Live)
def set_default_pronouns(default_pronouns_message:str, _connection=None):
    data = Kingdom_pb2.KingdomRequestDefaultPronounsResponse()
    text_format.Merge(default_pronouns_message, data)
    kingdom_service = services.kingdom_service()
    kingdom_service.set_default_pronouns(data)

