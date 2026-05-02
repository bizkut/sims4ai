# Decompiled with unpyc3
import services
from kingdom.kingdom_enums import DecreeType
from services import kingdom_service
from sims4.gsi.dispatcher import GsiHandler
from sims4.gsi.schema import GsiGridSchema, GsiFieldVisualizers
kingdom_schema = GsiGridSchema(label='Kingdom', sim_specific=False)
kingdom_schema.add_field('neighborhood', label='Neighborhood', unique_field=True)
with kingdom_schema.add_has_many('sims', GsiGridSchema, label='Sims') as sim_schema:
    sim_schema.add_field('sim', type=GsiFieldVisualizers.STRING, label='Sim', width=1)
    sim_schema.add_field('level', label='Level', type=GsiFieldVisualizers.INT, width=1)
    sim_schema.add_field('priority', label='Priority', type=GsiFieldVisualizers.INT, width=1)
    sim_schema.add_field('inheriting_sim', label='Inheriting Sim', type=GsiFieldVisualizers.STRING, width=1)
with kingdom_schema.add_has_many('decrees', GsiGridSchema, label='Decrees') as decree_schema:
    decree_schema.add_field('decree_type', label='Decree Type', type=GsiFieldVisualizers.STRING, width=1)
    decree_schema.add_field('buffs', label='Buffs', type=GsiFieldVisualizers.STRING, width=1)

@GsiHandler('kingdom', kingdom_schema)
def generate_kingdom_data():
    kingdom_data = []
    kingdom_manager = services.kingdom_service()
    if kingdom_manager is None:
        return kingdom_data
    sim_info_manager = services.sim_info_manager()
    persistence_service = services.get_persistence_service()
    for (neighborhood_id, kingdom_neighborhood_data) in kingdom_manager._kingdom_data.items():
        neighborhood_proto = persistence_service.get_neighborhood_proto_buff(neighborhood_id)
        sims_data = []
        for sim in kingdom_neighborhood_data.sims.values():
            sims_data.append({'sim': str(sim_info_manager.get(sim.sim_id)), 'level': sim.level, 'priority': sim.priority, 'inheriting_sim': str(sim_info_manager.get(sim.inheriting_sim_id)) if sim.inheriting_sim_id else 'None'})
        decrees_data = []
        for (decree_type, decree) in kingdom_manager.get_enacted_decrees(neighborhood_id).items():
            if decree_type != DecreeType.NONE:
                buffs = []
                for buff in decree.on_enact_region_buffs:
                    buffs.append(str(buff))
                decrees_data.append({'decree_type': str(decree_type.name), 'buffs': ', '.join(buffs) if buffs else 'None'})
        kingdom_data.append({'neighborhood': str(neighborhood_proto.name if neighborhood_proto else 'None'), 'sims': sims_data, 'decrees': decrees_data})
    return kingdom_data

