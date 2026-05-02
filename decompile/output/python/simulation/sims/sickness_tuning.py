# Decompiled with unpyc3
from sims4.tuning.tunable import TunableList, TunableReference
import services
import sims4.resources

class SicknessTuning:
    SICKNESS_BUFFS_PLAYER_FACED = TunableList(description="""
        List of buffs that define if a sim is sick from what the player can 
        see.  The way sickness work, a sim might be sick but it may not be 
        visible to the player, so on this list we should only tune the buff's
        that would make the sim sick on the players perspective.
        i.e. buffs that would make a child sim take a day of school.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True))
    LOOT_ACTIONS_ON_CHILD_CAREER_AUTO_SICK = TunableList(description="""
        Loot actions to test and apply on the event its time to go to work 
        and the child sim is sick.
        i.e. notification...  
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))

    @classmethod
    def is_child_sim_sick(cls, sim_info):
        if not sim_info.is_child:
            return False
        return any(sim_info.has_buff(buff_type) for buff_type in SicknessTuning.SICKNESS_BUFFS_PLAYER_FACED)

