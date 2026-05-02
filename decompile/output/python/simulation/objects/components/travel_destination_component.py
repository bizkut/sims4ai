# Decompiled with unpyc3
from protocolbuffers import SimObjectAttributes_pb2
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit
from objects.components import Component, types
import services

class TravelDestinationComponent(Component, AutoFactoryInit, HasTunableFactory, component_name=types.TRAVEL_DESTINATION_COMPONENT, persistence_key=SimObjectAttributes_pb2.PersistenceMaster.PersistableData.TravelDestinationComponent):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.zone_id = None

    def on_add(self, *_, **__):
        plex_service = services.get_plex_service()
        is_zone_apartment = plex_service.is_zone_an_apartment(self.owner.zone_id)
        if is_zone_apartment:
            self.zone_id = self.owner.zone_id
        else:
            self.zone_id = 0

    def save(self, persistence_master_message, **kwargs):
        persistable_data = SimObjectAttributes_pb2.PersistenceMaster.PersistableData()
        persistable_data.type = SimObjectAttributes_pb2.PersistenceMaster.PersistableData.TravelDestinationComponent
        travel_component_data = persistable_data.Extensions[SimObjectAttributes_pb2.TravelDestinationComponent.persistable_data]
        travel_component_data.zone_id = self.zone_id
        persistence_master_message.data.extend([persistable_data])

