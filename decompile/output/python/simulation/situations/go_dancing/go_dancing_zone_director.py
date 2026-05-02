# Decompiled with unpyc3
import sims4
from sims4.tuning.tunable import TunableReference
from situations.situation import Situation
from venues.scheduling_zone_director import SchedulingZoneDirector
import services

class GoDancingZoneDirector(SchedulingZoneDirector):
    INSTANCE_TUNABLES = {'go_dancing_background_situation': TunableReference(description="""
            The situation that is always runnning at the Cafe to make sure any
            Sims that show up beyond the schedule tuning will get coffee. These
            could be Sims the player invites, the player themselves, and clique
            Sims. 
            
            Note, the situation that this points to will be a very
            generic situation that spins up a CafeGenericSimSituation for that
            individual Sim. This is so that Sims can get coffee on their own
            autonomy and be independent of one another.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), class_restrictions=('GoDancingBackgroundSituation',))}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._background_situation_id = None

    def create_situations_during_zone_spin_up(self):
        super().create_situations_during_zone_spin_up()
        situation_manager = services.get_zone_situation_manager()
        for situation in situation_manager:
            if type(situation) is self.go_dancing_background_situation:
                self._background_situation_id = situation.id
                break
        else:
            self._background_situation_id = situation_manager.create_situation(self.go_dancing_background_situation, user_facing=False, creation_source=self.instance_name)

