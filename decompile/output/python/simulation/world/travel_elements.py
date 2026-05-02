# Decompiled with unpyc3
from clock import ClockSpeedMode
from interactions import ParticipantType, ParticipantTypeSingleSim
from interactions.utils.interaction_elements import XevtTriggeredElement
from protocolbuffers import Consts_pb2
from protocolbuffers.InteractionOps_pb2 import TravelSimsToZone
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableEnumEntry
import distributor
import services

class TravelToObject(XevtTriggeredElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            Travelling sim.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), 'target_participant': TunableEnumEntry(description="""
            The participant to travel to.
            """, tunable_type=ParticipantType, default=ParticipantType.SavedActor1)}

    def _travel_to_object(self, sim_id:int, zone_id:int, object_id:int) -> None:
        travel_info = TravelSimsToZone()
        travel_info.zone_id = zone_id
        travel_info.spawn_object_id = object_id
        travel_info.sim_ids.append(sim_id)
        sim_info = services.sim_info_manager().get(sim_id)
        sim_info.spawn_object_id = object_id
        sim_info.save_sim()
        distributor.system.Distributor.instance().add_event(Consts_pb2.MSG_TRAVEL_SIMS_TO_ZONE, travel_info)
        services.game_clock_service().set_clock_speed(ClockSpeedMode.PAUSED)

    def _do_behavior(self):
        object_id = self.interaction.get_participant(participant_type=self.target_participant)
        if object_id is None:
            return False
        sim = self.interaction.get_participant(participant_type=self.participant)
        if sim is None:
            return False
        known_object_service = services.get_global_sim_object_relationship_service()
        travel_zone_id = known_object_service.get_object_travel_destination_zone_id(object_id)
        if travel_zone_id == 0:
            travel_zone_id = known_object_service.get_object_zone_id(object_id)
        if sim.zone_id != travel_zone_id:
            self._travel_to_object(sim.id, travel_zone_id, object_id)
        return True

