# Decompiled with unpyc3
import services
import sims4
from sims.secrets.sim_secret_enums import RelationshipSecretStatus, SecretStatus, SecretSeverity
from sims4.gsi.dispatcher import GsiHandler
from sims4.gsi.schema import GsiGridSchema, GsiFieldVisualizers
secret_schema = GsiGridSchema(label='Secrets Scandals')
secret_schema.add_field('name', label='Name', type=GsiFieldVisualizers.STRING)
secret_schema.add_field('secret_id', label='Secret ID', type=GsiFieldVisualizers.STRING, unique_field=True, width=0.35)
secret_schema.add_field('secret_guid', label='Secret GUID', type=GsiFieldVisualizers.STRING, width=0.25)
secret_schema.add_field('owners', label='Secret Owners', type=GsiFieldVisualizers.STRING, width=0.6)
secret_schema.add_field('status', label='Status', type=GsiFieldVisualizers.STRING)
with secret_schema.add_has_many('secret_details', GsiGridSchema, label='Secret Details') as sub_schema:
    sub_schema.add_field('key', label='Data Name', width=0.5)
    sub_schema.add_field('value', label='Data Value')

@GsiHandler('secrets_scandals', secret_schema)
def generate_secret_data():
    secrets_data = []
    sim_secret_service = services.sim_secrets_service()
    sim_info_manager = services.sim_info_manager()
    all_secrets = sim_secret_service.get_all_secrets()
    for secret in all_secrets:
        complicit_sims = list(secret.complicit_sims)
        owners = []
        for owner_sim_id in complicit_sims:
            owners.append('{} - {}'.format(sim_info_manager.get(owner_sim_id), owner_sim_id))
        discoveries = []
        for (sim_ids, relation_status) in secret.secret_keepers.items():
            discoverer_text = ''
            for sim_id in sim_ids:
                discoverer_text += '{} - {}'.format(sim_info_manager.get(sim_id), sim_id)
                discoverer_text += ' - '
            discoverer_text += str(RelationshipSecretStatus(relation_status))
            discoveries.append(discoverer_text)
        secret_entry = {'name': str(secret), 'secret_id': str(secret.secret_id), 'secret_guid': str(secret.guid64), 'owners': str(', '.join(owners)), 'status': str(SecretStatus(secret.secret_status))}
        details_data = [{'key': 'discoverer_sims', 'value': str('\n'.join(discoveries)) if len(discoveries) > 0 else 'None'}, {'key': 'remaining_time', 'value': str('{} seconds'.format(str(secret.remaining_expiration_time)))}, {'key': 'severity', 'value': str(SecretSeverity(secret.secret_severity))}, {'key': 'notebook_status', 'value': str(secret.notebook_status)}]
        secret_entry['secret_details'] = details_data
        secrets_data.append(secret_entry)
    return secrets_data

