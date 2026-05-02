# Decompiled with unpyc3
from interactions.utils.loot_basic_op import BaseTargetedLootOperation
import interactions
import sims4.log
logger = sims4.log.Logger('LootOperations')

class InventoryLoot(BaseTargetedLootOperation):
    FACTORY_TUNABLES = {'description': """
            Loot option for transfering an object from an owner Sim to a 
            target Sim.
            
            If objects are in the inventory it will try to do a transfer 
            from inventory-inventory.
            If not it will try to mail the gift to other Sim
            
            e.g. Give gift interaction, you want to give an object from sim A 
            inventory to Sim B
            """}

    @staticmethod
    def tuning_loaded_callback(instance_class, tunable_name, source, value):
        pass

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if target is None:
            logger.error('{} has no participant {} which is required in the InventoryLoot as the object to switch in between inventories', resolver, self.target_participant_type)
            return False
        current_inventory = target.get_inventory()
        if current_inventory is not None and not current_inventory.try_remove_object_by_id(target.id):
            logger.error('{} fail to remove object {} from inventory {}', resolver, target, current_inventory)
            return False
        if subject is None:
            logger.error('{} has no participant {} which is required in the InventoryLoot as the object to switch in between inventories', resolver, self.target_participant_type)
            return False
        if subject.is_sim:
            subject = subject.get_sim_instance()
        if subject is None or subject.inventory_component is None:
            logger.error('{} InventoryLoot fail. {} has no inventory', resolver, subject)
            return False
        return subject.inventory_component.player_try_add_object(target)

