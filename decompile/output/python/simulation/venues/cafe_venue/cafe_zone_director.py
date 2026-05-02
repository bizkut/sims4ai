# Decompiled with unpyc3
import sims4
from sims4.tuning.tunable import TunableReference
from venues.scheduling_zone_director import SchedulingZoneDirector
import services

class CafeZoneDirector(SchedulingZoneDirector):
    INSTANCE_TUNABLES = {'cafe_generic_arrival_situation': TunableReference(description="""
            The situation that is always runnning at the Cafe to make sure any
            Sims that show up beyond the schedule tuning will get coffee. These
            could be Sims the player invites, the player themselves, and clique
            Sims. 
            
            Note, the situation that this points to will be a very
            generic situation that spins up a CafeGenericSimSituation for that
            individual Sim. This is so that Sims can get coffee on their own
            autonomy and be independent of one another.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), class_restrictions=('CafeGenericBackgroundSituation',))}

    def add_sim_info_into_arrival_situation(self, sim_info, during_spin_up=False):
        situation_manager = services.get_zone_situation_manager()
        situation = situation_manager.get_situation_by_type(self.cafe_generic_arrival_situation)
        if situation is None:
            situation_manager.create_situation(self.cafe_generic_arrival_situation, guest_list=None, user_facing=False, creation_source=self.instance_name)

    def create_situations_during_zone_spin_up(self):
        super().create_situations_during_zone_spin_up()
        situation_manager = services.get_zone_situation_manager()
        situation_manager.create_situation(self.cafe_generic_arrival_situation, guest_list=None, user_facing=False, creation_source=self.instance_name)

    def handle_sim_summon_request(self, sim_info, purpose):
        self.add_sim_info_into_arrival_situation(sim_info)

