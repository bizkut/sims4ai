# Decompiled with unpyc3
from event_testing.tests import TunableTestSet
from interactions import ParticipantType
from interactions.utils.interaction_elements import XevtTriggeredElement
from objects.gardening.gardening_tuning import GardeningTuning
from objects.slot_strategy import SlotStrategyVariant
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, OptionalTunable, Tunable, TunableLiteralOrRandomValue, TunableTuple
from tunable_utils.tunable_object_generator import TunableObjectGeneratorVariant
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
import build_buy
import random
import services
import sims4.log
logger = sims4.log.Logger('SlotElements', default_owner='rmccord')

class SlotObjectsFromInventory(XevtTriggeredElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
            Transfer particpant objects into the target object available slots
            of the tuned slot type. 
            """, 'slot_strategy': SlotStrategyVariant(description="""
            The slot strategy we want to use to place objects from the transfer
            source into slots on the target.
            """), 'slot_failure_notification': OptionalTunable(description="""
            If enabled, we will show a notification to the player when this
            element runs and no objects are successfully slotted.
            """, tunable=TunableUiDialogNotificationSnippet(description="""
                Notification to show if we fail to slot any objects.
                """))}

    def _do_behavior(self):
        slot_strategy = self.slot_strategy(self.interaction.get_resolver())
        if not slot_strategy.slot_objects() and self.slot_failure_notification is not None:
            dialog = self.slot_failure_notification(self.interaction.sim, resolver=self.interaction.get_resolver())
            dialog.show_dialog()
        return True

class SlotItemTransfer(XevtTriggeredElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'objects_to_transfer': TunableObjectGeneratorVariant(description="""
            The objects whose slots will be checked for objects to be gathered
            into the Sim's inventory.
            """, participant_default=ParticipantType.Object), 'object_tests': TunableTestSet(description="""
            Tests that will run on each object, and will harvest the object
            only if all the tests pass.
            
            The object will be the PickedObject participant type, so we can
            preserve the interaction resolver.
            """), 'fallback_to_household_inventory': Tunable(description="""
            If enabled, and we fail to add the object to the Sim's inventory,
            we will attempt to add it to the household inventory.
            """, tunable_type=bool, default=False), 'transfer_extra_objects': OptionalTunable(description="""
            If enabled, extra slot items will be transferred to the Sim's inventory
            from each object we gathered.
            
            For example: If we gathered 3 apple trees, and set count as 2, then we
            will harvest 3 * 2 = 6 extra apples from this interaction
            """, tunable=TunableTuple(count=TunableLiteralOrRandomValue(description="""
                    The number of extra items to be transferred.
                    """, tunable_type=int, default=1, minimum=0, maximum=10), tests=TunableTestSet(description="""
                    A set of tests that must pass in order for this extra transfer
                    to be applied.
                    """))), 'use_gardening_optimization': Tunable(description="""
            If enabled, we will precompact the objects prior to adding them
            to inventory if the tuning ID and quality are the same regardless
            of any other differences.
            """, tunable_type=bool, default=False), 'transfer_object_children': Tunable(description="""
            If checked, transfer the objects' children. If unchecked, transfer
            the objects themselves. 
            """, tunable_type=bool, default=True), 'always_to_household_inventory': Tunable(description="""
            If checked, transfer the object to the household inventory of the currently active lot instead of the Sim.
            If unchecked, perform the regular transfer.
            """, tunable_type=bool, default=False), 'use_part_owner_when_is_part': Tunable(description="""
            If checked:
                if object is_part then we will use the part's owner
                if object it's not a part, we will use the object
            If unchecked, will use whatever we receive
            """, tunable_type=bool, default=False)}

    def _do_behavior(self):
        objects = self.objects_to_transfer.get_objects(self.interaction)
        if not objects:
            return False
        transfer_extra = self.transfer_extra_objects
        should_transfer_extra = False
        if transfer_extra:
            resolver = self.interaction.get_resolver()
            if transfer_extra.tests.run_tests(resolver):
                should_transfer_extra = True
        objects_to_transfer = []
        num_extra_objects = 0
        for obj in objects:
            obj_to_check = obj if not (self.use_part_owner_when_is_part and obj.is_part) else obj.part_owner
            has_extra_to_transfer = False
            if self.transfer_object_children:
                potential_objects_to_transfer = obj_to_check.children
            else:
                potential_objects_to_transfer = (obj_to_check,)
            for potential_object in potential_objects_to_transfer:
                interaction_parameters = {'picked_item_ids': (potential_object.id,)}
                resolver = self.interaction.get_resolver(**interaction_parameters)
                if self.object_tests.run_tests(resolver):
                    objects_to_transfer.append(potential_object)
                    has_extra_to_transfer = True
            if should_transfer_extra and has_extra_to_transfer:
                num_extra_objects += transfer_extra.count.random_int()
        stacked_objects = self._stack_objects_transfer(objects_to_transfer, num_extra_objects)
        sim = self.interaction.sim
        sim_inventory = sim.inventory_component
        for (obj, _) in stacked_objects:
            obj.update_ownership(sim)
            if self.always_to_household_inventory:
                owning_household = services.owning_household_of_active_lot()
                if owning_household is not None:
                    for sim_info in owning_household.sim_info_gen():
                        if sim_info.is_instanced():
                            sim = sim_info.get_sim_instance()
                            break
                obj.set_household_owner_id(sim.household.id)
                build_buy.move_object_to_household_inventory(obj)
            elif sim_inventory.can_add(obj):
                if obj.live_drag_component is not None:
                    obj.live_drag_component.resolve_live_drag_household_permission()
                sim_inventory.player_try_add_object(obj)
            elif self.fallback_to_household_inventory:
                build_buy.move_object_to_household_inventory(obj)

    def _stack_objects_transfer(self, objects_to_harvest, num_extra_objects):
        obj_count = {}
        dupe_objects = []
        if self.use_gardening_optimization:
            unique_objects = []
            while objects_to_harvest:
                obj = objects_to_harvest.pop()
                quality_value = obj.get_state(GardeningTuning.QUALITY_STATE_VALUE) if obj.has_state(GardeningTuning.QUALITY_STATE_VALUE) else 0
                object_count_key = (obj.guid64, quality_value)
                curr_count = obj_count.get(object_count_key, 0)
                if curr_count == 0:
                    unique_objects.append((obj, quality_value))
                else:
                    dupe_objects.append(obj)
                curr_count = curr_count + 1
                obj_count[object_count_key] = curr_count
            for (obj, quality_value) in unique_objects:
                object_count_key = (obj.guid64, quality_value)
                curr_count = obj_count.get(object_count_key, 0)
                obj.set_stack_count(curr_count)
        else:
            unique_objects = [(obj, 0) for obj in objects_to_harvest]
        if unique_objects:
            while num_extra_objects > 0:
                (obj, _) = random.choice(unique_objects)
                obj.update_stack_count(1)
                num_extra_objects -= 1
        if dupe_objects:
            services.get_reset_and_delete_service().trigger_batch_destroy(dupe_objects)
        return unique_objects

