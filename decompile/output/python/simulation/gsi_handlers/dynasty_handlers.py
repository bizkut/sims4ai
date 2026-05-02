# Decompiled with unpyc3
from sims4.gsi.dispatcher import GsiHandler
from sims4.gsi.schema import GsiGridSchema, GsiFieldVisualizers
import services
dynasty_schema = GsiGridSchema(label='Dynasty Info')
dynasty_schema.add_field('name', label='Name', type=GsiFieldVisualizers.STRING)
dynasty_schema.add_field('dynasty_id', label='Dynasty ID', type=GsiFieldVisualizers.STRING, unique_field=True)
dynasty_schema.add_field('dynasty_prestige', label='Prestige Value', type=GsiFieldVisualizers.STRING)
dynasty_schema.add_field('dynasty_unity', label='Unity Value', type=GsiFieldVisualizers.STRING)
dynasty_schema.add_field('dynasty_values', label='Skills/Ideals', type=GsiFieldVisualizers.STRING, width=3)
with dynasty_schema.add_has_many('dynasty_members', GsiGridSchema, label='Dynasty Members') as sub_schema:
    sub_schema.add_field('sim_id', label='Sim ID', width=0.35)
    sub_schema.add_field('sim_name', label='Sim Name', width=0.4)
    sub_schema.add_field('rank', label='Dynasty Rank')
    sub_schema.add_field('is_head', label='Is Head')
    sub_schema.add_field('is_heir', label='Is Heir')
    sub_schema.add_field('prestige', label='Current Day Prestige')
    sub_schema.add_field('unity', label='Current Day Unity')

@GsiHandler('dynasties', dynasty_schema)
def generate_dynasty_data():
    dynasty_service = services.dynasty_service()
    if dynasty_service is None:
        return
    sim_info_manager = services.sim_info_manager()
    dynasty_info = []
    for dynasty in dynasty_service.get_all_dynasties().values():
        dynasty_values = []
        for dynasty_value in dynasty.get_values().values():
            dynasty_values.append(type(dynasty_value).__name__)
        entry = {'name': str(dynasty.name), 'dynasty_id': str(dynasty.id), 'dynasty_prestige': str(dynasty.get_prestige_value()), 'dynasty_unity': str(dynasty.get_unity_value()), 'dynasty_values': ','.join(dynasty_values)}
        members_info = []
        entry['dynasty_members'] = members_info
        for (member_id, member_data) in dynasty.get_members_data().items():
            sim_info = sim_info_manager.get(member_id)
            group_members_entry = {'sim_id': str(member_id), 'sim_name': str(sim_info), 'rank': str(member_data.dynasty_rank), 'is_head': 'Yes' if member_id == dynasty.get_head_sim_id() else 'No', 'is_heir': 'Yes' if member_id == dynasty.get_heir_sim_id() else 'No', 'prestige': str(member_data.get_current_day_prestige())}
            members_info.append(group_members_entry)
        dynasty_info.append(entry)
    return dynasty_info

