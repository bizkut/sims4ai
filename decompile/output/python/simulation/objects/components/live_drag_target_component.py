# Decompiled with unpyc3
from __future__ import annotations
import services
from event_testing.resolver import DoubleObjectResolver, SingleActorAndObjectResolver
from objects.components import Component
from objects.components.inventory_enums import InventoryType
from objects.components.types import LIVE_DRAG_TARGET_COMPONENT, OWNABLE_COMPONENT
from server.live_drag_tuning import TunableLiveDragTestSet, LiveDragLootActions
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableEnumEntry, TunableList, TunableTuple, Tunable, TunableReference
import sims4.log
from objects.components.inventory_type_tuning import InventoryTypeTuning
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.game_object import GameObject
logger = sims4.log.Logger('LiveDragTargetComponent', default_owner='rmccord')

class LiveDragTargetComponent(Component, HasTunableFactory, AutoFactoryInit, component_name=LIVE_DRAG_TARGET_COMPONENT):
    FACTORY_TUNABLES = {'description': """
            An object with this component can be a valid drop target for custom Live Drag operations.
            """, 'allow_objects_from_other_households': Tunable(description="""
            If enabled, overrides behavior preventing adding an object to 
            this inventory if the dragged object and this object do not share
            the same household ID.""", tunable_type=bool, default=False), 'drop_tests_and_actions': TunableList(description="""
            A list of TestSet/Loot Action pairs. The first test set that
            passes will run the appropriate action when an object is
            dropped onto this one. If no tests pass, then nothing will
            happen and the system will act as though the user canceled Live
            Drag. 
            
            Note: To order the tests, renumber the guids to the left
            of each entry in the order you want the tests to be run.
            """, tunable=TunableTuple(description="""
                TestSet/Action pairs. The test sets will run in the order
                they are loaded in. The first test set that passes will
                stop testing and execute the associated action. Common
                actions will be destroy the object, put the dragged object
                in the dropped object's inventory, modify commodities, etc.
                
                Note: To change the order of the tests, renumber the guid
                to the left, then refresh the page by looking at another
                tuning file, then coming back to this one.
                """, drop_type=TunableEnumEntry(description="""
                    Drop/Inventory Type that this object accepts. 
                    
                    You must also set the Inventory Type on the Inventory Item 
                    Component of the object you expect to be dropped on this 
                    Object.
                    """, tunable_type=InventoryType, default=InventoryType.UNDEFINED), test_set=TunableLiveDragTestSet(), actions=TunableList(description="""
                    A list of pre-defined loot operations that are run for the dragged/dropped object pairs.
                    
                    Typically these loot actions will delete the dragged
                    object, put it in the inventory of the dropped object,
                    etc.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LiveDragLootActions',), pack_safe=True)), destroy_live_drag_object=Tunable(description="""
                    If checked, the Live Drag Object dropped on this target
                    will be destroyed, provided the tests pass.
                    """, tunable_type=bool, default=False))), 'actions_to_run_on_target': TunableTuple(description="""
            Actions that will run on the live drag target object instead of
            the live dragged object
            """, insert_actions=TunableList(description="""
                Actions that will run on the live drag target object after live dragged object was inserted
                in this live drag target object
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LiveDragLootActions',), pack_safe=True)), remove_actions=TunableList(description="""
                Actions that will run on the live drag target object after live dragged object was removed
                from this live drag target object
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LiveDragLootActions',), pack_safe=True)))}

    def check_ownable_inventory_restrictions(self, live_drag_obj:'GameObject') -> 'bool':
        ownable_component = live_drag_obj.get_component(OWNABLE_COMPONENT)
        if ownable_component is not None and ownable_component.allow_only_owner_inventory and ownable_component.get_sim_owner_id() != self.owner.id:
            return False
        return True

    def test_inventory_addition(self, live_drag_obj):
        if self.owner.inventory_component is not None:
            live_drag_household_id = live_drag_obj.get_household_owner_id()
            owner_household_id = self.owner.get_household_owner_id() if not self.owner.is_sim else self.owner.household_id
            if not self.allow_objects_from_other_households and (owner_household_id is not None and live_drag_household_id is not None) and owner_household_id != live_drag_household_id:
                return False
            if not self.check_ownable_inventory_restrictions(live_drag_obj):
                return False
            else:
                return self.owner.inventory_component.can_add(live_drag_obj)
        return False

    def test_live_drag(self, live_drag_obj:'GameObject') -> 'Tuple[bool, Optional[Any]]':
        inventoryitem_component = live_drag_obj.inventoryitem_component
        if inventoryitem_component is None:
            return (False, None)
        resolver = DoubleObjectResolver(live_drag_obj, self.owner)
        can_add_to_inventory = self.test_inventory_addition(live_drag_obj)
        if inventoryitem_component.unique and not can_add_to_inventory and (inventoryitem_component.unique_exclusion_list is None or self.owner.inventory_component is None or self.owner.inventory_component.inventory_type not in inventoryitem_component.unique_exclusion_list):
            return (can_add_to_inventory, None)
        if not self.drop_tests_and_actions:
            return (can_add_to_inventory, None)
        for entry in self.drop_tests_and_actions:
            if inventoryitem_component.can_go_in_inventory_type(entry.drop_type) and entry.test_set.run_tests(resolver) and (entry.actions or entry.destroy_live_drag_object or can_add_to_inventory):
                return (True, entry)
        return (False, None)

    def remove_drag_object_and_add(self, drag_object, remove_entire_stack=False):
        next_object_id = None
        previous_inventory = drag_object.inventoryitem_component.get_inventory()
        if previous_inventory is None:
            added_to_new_inventory = self.owner.inventory_component.player_try_add_object(drag_object)
            return (added_to_new_inventory, next_object_id)
        stack_id = drag_object.inventoryitem_component.get_stack_id()
        if remove_entire_stack:
            self_inventory_component = self.owner.inventory_component
            max_inventory_size = InventoryTypeTuning.get_max_inventory_size_for_inventory_type(self_inventory_component.inventory_type)
            count_to_remove = drag_object.stack_count() if max_inventory_size is None else min(drag_object.stack_count(), max_inventory_size - len(self_inventory_component))
        else:
            count_to_remove = 1
        removed = previous_inventory.try_remove_object_by_id(drag_object.id, count=count_to_remove)
        stack_items = previous_inventory.get_stack_items(stack_id)
        if stack_items:
            next_object_id = stack_items[0].id
        self._add_drag_object_to_inventory(drag_object, previous_inventory, removed)
        if remove_entire_stack:
            next_object_id = None
            self_inventory_component = self.owner.inventory_component
            max_inventory_size = InventoryTypeTuning.get_max_inventory_size_for_inventory_type(self_inventory_component.inventory_type)
            for stack_item in stack_items:
                count_to_remove = stack_item.stack_count() if max_inventory_size is None else min(stack_item.stack_count(), max_inventory_size - len(self_inventory_component))
                if count_to_remove <= 0:
                    break
                removed = previous_inventory.try_remove_object_by_id(stack_item.id, count=count_to_remove)
                self._add_drag_object_to_inventory(stack_item, previous_inventory, removed)
        if removed:
            self.apply_live_drag_actions_on_target_object(previous_inventory)
        return (removed, next_object_id)

    def apply_live_drag_actions_on_target_object(self, previous_inventory):
        active_sim_info = services.active_sim_info()
        insert_actions = self.actions_to_run_on_target.insert_actions
        if insert_actions:
            resolver = SingleActorAndObjectResolver(actor_sim_info=active_sim_info, obj=self.owner, source=self)
            for action_entry in insert_actions:
                action_entry.apply_to_resolver(resolver)
        removed_from_live_drag_component = previous_inventory.owner.live_drag_target_component
        remove_actions = removed_from_live_drag_component.actions_to_run_on_target.remove_actions
        if remove_actions:
            resolver = SingleActorAndObjectResolver(actor_sim_info=active_sim_info, obj=previous_inventory.owner, source=self)
            for action_entry in remove_actions:
                action_entry.apply_to_resolver(resolver)

    def _add_drag_object_to_inventory(self, item_to_be_added, inventory, removed_from_previous_inventory):
        if inventory is None or removed_from_previous_inventory:
            added_to_new_inventory = self.owner.inventory_component.player_try_add_object(item_to_be_added)
            if removed_from_previous_inventory and not added_to_new_inventory:
                inventory.system_add_object(item_to_be_added)

    def drop_live_drag_object(self, live_drag_obj, is_stack):
        if not self.check_ownable_inventory_restrictions(live_drag_obj):
            return (True, None)
        success = False
        next_object_id = None
        (test_result, action_entry) = self.test_live_drag(live_drag_obj)
        if test_result:
            if action_entry is not None and (action_entry.actions or action_entry.destroy_live_drag_object):
                (success, next_object_id) = self.apply_live_drag_actions(live_drag_obj, action_entry)
            if self.owner.inventory_component is not None and live_drag_obj.inventoryitem_component is not None:
                (success, next_object_id) = self.remove_drag_object_and_add(live_drag_obj, remove_entire_stack=is_stack)
        return (success, next_object_id)

    def apply_live_drag_actions(self, live_drag_obj, action_entry=None):
        next_object_id = None
        if action_entry is None:
            (valid, entry) = self.test_live_drag(live_drag_obj)
        else:
            valid = True
            entry = action_entry
        if valid and entry is not None:
            resolver = DoubleObjectResolver(live_drag_obj, self.owner)
            for action in entry.actions:
                action.apply_to_resolver(resolver)
            if entry.destroy_live_drag_object:
                next_object_id = self._destroy_object(live_drag_obj)
        return (valid, next_object_id)

    def can_add(self, obj):
        (valid, _) = self.test_live_drag(obj)
        return valid

    def _destroy_object(self, obj_to_destroy):
        next_object_id = None
        if obj_to_destroy is None:
            return next_object_id
        if obj_to_destroy.is_in_inventory():
            inventory = obj_to_destroy.get_inventory()
            stack_id = obj_to_destroy.inventoryitem_component.get_stack_id()
            inventory.try_remove_object_by_id(obj_to_destroy.id)
            stack_items = inventory.get_stack_items(stack_id)
            if stack_items:
                next_object_id = stack_items[0].id
        else:
            obj_to_destroy.remove_from_client()
        obj_to_destroy.destroy(source=self, cause='Livedrag destroying object')
        return next_object_id

