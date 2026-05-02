# Decompiled with unpyc3
import services
import sims4
from event_testing.game_option_tests import TestableGameOptions
from event_testing.test_events import TestEvent
from server_commands.argument_helpers import TunableInstanceParam, OptionalTargetParam, get_optional_target
from sims.secrets.sim_secret_enums import SecretStatus, RelationshipSecretStatus, ScandalSecretMessageType, ScandalSecretOwnership
from sims.secrets.sim_secrets_service import SimSecretsService
from sims.secrets.tunable_sim_secret import SimSecret
from sims.sim_info import SimInfo
from sims4.common import Pack

def _get_sim_and_knowledge(opt_sim:OptionalTargetParam, target_sim_id, _connection):
    sim = get_optional_target(opt_sim, _connection)
    if sim is not None:
        return (sim, sim.relationship_tracker.get_knowledge(target_sim_id, initialize=True))

@sims4.commands.Command('sim_secrets.list', command_type=sims4.commands.CommandType.DebugOnly)
def list_secrets(target_sim_id:int, opt_sim:OptionalTargetParam=None, _connection=None):
    (sim, knowledge) = _get_sim_and_knowledge(opt_sim, target_sim_id, _connection)
    output = sims4.commands.Output(_connection)
    confronted_secrets_string = ''
    for secret in knowledge.get_confronted_secrets():
        confronted_secrets_string += '    {}:{}\n'.format(secret, secret.blackmailed)
    output("""Sim Secrets:
  - Unconfronted Secret:
    {}
  - Confronted secrets:
{}""".format(knowledge.get_unconfronted_secret() or '', confronted_secrets_string))

@sims4.commands.Command('sim_secrets.add', command_type=sims4.commands.CommandType.DebugOnly)
def add_secret(simsecret:TunableInstanceParam(sims4.resources.Types.SNIPPET), target_sim_id:int, opt_sim:OptionalTargetParam=None, _connection=None):
    (sim, knowledge) = _get_sim_and_knowledge(opt_sim, target_sim_id, _connection)
    secret_instance = simsecret()
    knowledge.set_unconfronted_secret(secret_instance)

@sims4.commands.Command('sim_secrets.confront', command_type=sims4.commands.CommandType.DebugOnly)
def confront_secret(target_sim_id:int, opt_sim:OptionalTargetParam=None, blackmailed:bool=True, _connection=None):
    (sim, knowledge) = _get_sim_and_knowledge(opt_sim, target_sim_id, _connection)
    knowledge.make_secret_known(blackmailed, notify_client=True)

@sims4.commands.Command('sim_secrets.determine_target', command_type=sims4.commands.CommandType.DebugOnly)
def determine_target(opt_sim:OptionalTargetParam=None, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    source_sim = get_optional_target(opt_sim, _connection)
    target_household_id = services.get_persistence_service().get_household_id_from_zone_id(services.current_zone_id())
    target = sim_secrets_service.determine_snooping_target(source_sim, target_household_id)
    output = sims4.commands.Output(_connection)
    output('{} [{}]'.format(target.full_name, target.id))

@sims4.commands.Command('sim_secrets.generate', command_type=sims4.commands.CommandType.DebugOnly)
def generate_secret(target_sim_id:int, opt_sim:OptionalTargetParam=None, _connection=None):
    sim = get_optional_target(opt_sim, _connection)
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    secret = sim_secrets_service.generate_secret_for_target_sim(sim, target_sim_id)
    output = sims4.commands.Output(_connection)
    output('{}'.format(secret))

@sims4.commands.Command('sim_secrets.get_sim_secrets')
def get_sim_secrets(target_sim_id:int, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    secret_list = sim_secrets_service.get_sim_secrets_scandals(target_sim_id)
    output = sims4.commands.Output(_connection)
    if secret_list is not None:
        secrets = ''
        for secret in secret_list:
            secrets += """
* Secret: {}
* Status: {}
""".format(secret.guid64, secret.secret_status)
        output('{}'.format(secrets))
    else:
        output("""This sim doesn't have any secrets yet.
""")

@sims4.commands.Command('sim_secrets.get_sim_scandals')
def get_sim_scandals(target_sim_id:int, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    secret_list = sim_secrets_service.get_sim_scandals(target_sim_id)
    output = sims4.commands.Output(_connection)
    if secret_list is not None:
        secrets = ''
        for secret in secret_list:
            secrets += """
* Scandal: {}
* Status: {}
""".format(secret.guid64, secret.secret_status)
        output('{}'.format(secrets))
    else:
        output("""This sim doesn't have any scandals yet.
""")

@sims4.commands.Command('sim_secrets.create_secret_scandal')
def create_secret_scandal(target_sim_id:int, secret_guid:int, secret_status:SecretStatus=None, complicit_sim_id:int=None, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    output = sims4.commands.Output(_connection)
    secret_created = sim_secrets_service.add_secret_for_sims(target_sim_id, secret_guid, secret_status, complicit_sim_id)
    if secret_created is not None:
        output('Secret {} created on sim {} '.format(secret_guid, target_sim_id))
    else:
        output("""The secret could not be created.
""")

@sims4.commands.Command('sim_secrets.discover_new_sim_secret_scandal')
def discover_new_secret_scandal(target_sim_id:int, discoverer_sim_id:int, secret_guid:int=None, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    discoverer_sim = services.sim_info_manager().get(discoverer_sim_id)
    sim_secrets_service.discover_sim_secret(discoverer_sim, target_sim_id, secret_guid=secret_guid, show_confirmation_dialog=False)

@sims4.commands.Command('sim_secrets.get_sim_known_secrets')
def get_sim_known_secrets(target_sim_id:int, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    known_secrets_list = sim_secrets_service.get_sim_known_secrets(target_sim_id)
    output = sims4.commands.Output(_connection)
    if known_secrets_list is not None:
        secrets = '\nKnown secrets:'
        for secret in known_secrets_list:
            secrets += """
* Secret: {}
* Secret keeper status: 
""".format(secret.guid64)
            for involved_sim in secret.complicit_sims:
                secret_keeper_id = sim_secrets_service.get_secret_keeper_key_tuple(target_sim_id, involved_sim)
                if secret_keeper_id in secret.secret_keepers:
                    secrets += """    - Involved sim: {} - {}
""".format(involved_sim, secret.secret_keepers[secret_keeper_id])
        output('{}'.format(secrets))
    else:
        output("""This sim doesn't know any secrets yet.
""")

@sims4.commands.Command('sim_secrets.update_secret_status')
def update_secret_status(secret_owner:int, secret_guid:int, secret_status:SecretStatus, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    output = sims4.commands.Output(_connection)
    secret = sim_secrets_service.get_sim_secret_by_type({secret_owner}, secret_guid)
    if secret is not None:
        if secret.secret_status == secret_status:
            output('Secret with id {} is already having the same status - {}'.format(secret.secret_id, secret_status))
            return False
        result = sim_secrets_service.update_secret_status(secret.secret_id, secret_status)
        if result and secret_status == SecretStatus.REVEALED:
            result = sim_secrets_service.reveal_secret(secret.secret_id)
        if result:
            output('Secret with id {} updated successfully.'.format(secret.guid64))
        else:
            output('No secrets with id {} found.'.format(secret.guid64))
    else:
        output("""This sim doesn't know any secrets yet.
""")

@sims4.commands.Command('sim_secrets.update_relationship_secret_status')
def update_relationship_secret_status(secret_keeper:int, secret_owner:int, secret_guid:int, secret_status:RelationshipSecretStatus, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    output = sims4.commands.Output(_connection)
    secret = sim_secrets_service.get_sim_secret_by_type({secret_owner}, secret_guid)
    if secret is not None:
        result = sim_secrets_service.update_relationship_secret_status(secret.secret_id, secret_owner, secret_keeper, secret_status)
        if result:
            output('Secret with id {} updated successfully.'.format(secret.guid64))
        else:
            output('No secrets with id {} found.'.format(secret.guid64))
    else:
        output("""This sim doesn't know any secrets yet.
""")

@sims4.commands.Command('sim_secrets.clear_all_secrets_scandals')
def clear_all_secrets_scandals(_connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    sim_secrets_service.clear_all_secrets_scandals()
    output = sims4.commands.Output(_connection)
    output("""All the secrets have been removed.
""")

@sims4.commands.Command('sim_secrets.remove_expired_secrets')
def remove_expired_secrets(_connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    sim_secrets_service.remove_expired_secrets()
    output = sims4.commands.Output(_connection)
    output("""All the expired secrets have been removed.
""")

@sims4.commands.Command('sim_secrets.set_blackmail_system_enabled', pack=Pack.EP21, command_type=sims4.commands.CommandType.Live)
def set_blackmail_system_enabled(enabled:bool=False, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    sim_secrets_service.set_npc_blackmail_system_enabled(enabled)
    services.get_event_manager().process_event(TestEvent.TestedGameOptionChanged, custom_keys=(TestableGameOptions.BALANCE_SYSTEM_ENABLED,))
    return True

@sims4.commands.Command('sim_secrets.set_scandal_system_enabled', pack=Pack.EP21, command_type=sims4.commands.CommandType.Live)
def set_scandal_system_enabled(enabled:bool=False, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    sim_secrets_service.set_scandal_system_enabled(enabled)
    services.get_event_manager().process_event(TestEvent.TestedGameOptionChanged, custom_keys=(TestableGameOptions.BALANCE_SYSTEM_ENABLED,))
    return True

@sims4.commands.Command('sim_secrets.add_multiple_secrets', pack=Pack.EP21, command_type=sims4.commands.CommandType.Automation)
def add_multiple_secrets(sim_id:int, number_of_secrets:int, secret_status:SecretStatus=SecretStatus.SECRET, _connection=None):
    output = sims4.commands.Output(_connection)
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    sim_info = services.sim_info_manager().get(sim_id)
    if sim_info is None:
        output("""The sim with the sim_id {} doesn't exist. 
""".format(sim_id))
        return False
    created_secrets = sim_secrets_service.add_multiple_secrets(sim_info, number_of_secrets, secret_status)
    output("""{} known secret(s) created. 
""".format(created_secrets))
    return True

@sims4.commands.Command('sim_secrets.add_multiple_known_secrets', pack=Pack.EP21, command_type=sims4.commands.CommandType.Automation)
def add_multiple_known_secrets(sim_id:int, number_of_secrets:int, secret_status:SecretStatus=SecretStatus.SECRET, _connection=None):
    output = sims4.commands.Output(_connection)
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    sim_info = services.sim_info_manager().get(sim_id)
    if sim_info is None:
        output("""The sim with the sim_id {} doesn't exist. 
""".format(sim_id))
        return False
    created_secrets = sim_secrets_service.add_multiple_known_secrets(sim_info, number_of_secrets, secret_status)
    output("""{} known secret(s) created. 
""".format(created_secrets))
    return True

@sims4.commands.Command('sim_secrets.recalculate_scandal_expiration_date', command_type=sims4.commands.CommandType.Live)
def recalculate_scandal_expiration_date(sim_id:int, _connection=None):
    sim_secrets_service = services.sim_secrets_service()
    if sim_secrets_service is None:
        return False
    sim_info = services.sim_info_manager().get(sim_id)
    if sim_info is None:
        return False
    for scandal in sim_secrets_service.get_sim_scandals(sim_id):
        sim_secrets_service.distribute_scandal_secret_msg(ScandalSecretMessageType.UPDATE, ScandalSecretOwnership.MY_SECRET, None, scandal)
    return True

