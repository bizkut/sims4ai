# Decompiled with unpyc3
from sims4.tuning.tunable import TunablePackSafeReference, Tunable, TunableReference
import services
import sims4.resources

class ChefTuning:
    CHEF_STATION_POT_OBJECT = TunablePackSafeReference(description="""
        The pot object to create at the chef's station.
        """, manager=services.definition_manager())
    CHEF_STATION_PAN_OBJECT = TunablePackSafeReference(description="""
        The pan object to create at the chef's station.
        """, manager=services.definition_manager())
    CHEF_STATION_CUTTING_BOARD_OBJECT = TunablePackSafeReference(description="""
        The cutting board object to create at the chef's station.
        """, manager=services.definition_manager())
    CHEF_STATION_PAN_SLOT = Tunable(description="""
        The name of the slot in which the pan object should be placed.
        """, tunable_type=str, default='_ctnm_SimInteraction_1')
    CHEF_STATION_POT_SLOT = Tunable(description="""
        The name of the slot in which the pot object should be placed.
        """, tunable_type=str, default='_ctnm_SimInteraction_2')
    CHEF_STATION_CUTTING_BOARD_SLOT = Tunable(description="""
        The name of the slot in which the cutting board object should be placed.
        """, tunable_type=str, default='_ctnm_SimInteraction_4')
    CHEF_STATION_SERVE_SLOT_TYPE = TunableReference(description="""
        The slot type of the serve slots on the chef station.
        """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE))
    CHEF_STATION_SERVING_PLATTER_OBJECT = TunablePackSafeReference(description="""
        The serving platter object the chef will create and place when they're
        done cooking an order.
        """, manager=services.definition_manager())
    CHEF_HAS_ORDER_BUFF = TunablePackSafeReference(description="""
        The buff a chef should get when they have an order. This should drive
        them to do the active cooking animations.
        """, manager=services.get_instance_manager(sims4.resources.Types.BUFF))
    CHEF_COMPLIMENT_LOOT = TunablePackSafeReference(description="""
        The loot action to trigger when a customer compliments a chef. This
        won't happen until the waitstaff deliver the compliment.
        
        The customer Sim will be the Actor and the Chef will be TargetSim.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))
    CHEF_INSULT_LOOT = TunablePackSafeReference(description="""
        The loot action to trigger when a customer insults a chef. This won't
        happen until the waitstaff deliver the insult.
        
        The customer Sim will be the Actor and the Chef will be TargetSim.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))
    PICK_UP_ORDER_INTERACTION = TunablePackSafeReference(description="""
        The interaction the sim will run when they pick their order up from the
        Chef Station. This is only used when a Sim places an order directly at
        the chef station.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))

