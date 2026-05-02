# Decompiled with unpyc3
from __future__ import annotations
from objects.gardening.gardening_component_base_plant import _GardeningBasePlantComponent
from protocolbuffers import SimObjectAttributes_pb2 as protocols
import random
from objects.components import types, componentmethod_with_fallback
from objects.components.spawner_component_enums import SpawnerType
from objects.gardening.gardening_tuning import GardeningTuning
from sims4.tuning.tunable import TunableReference, TunableSet, TunableTuple
import objects.components.types
import placement
import services
import sims4.log
from sims4.tuning.tunable_hash import TunableStringHash32
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    import string
    from objects.game_object import GameObject
logger = sims4.log.Logger('Gardening', default_owner='swhitehurst')

class TunableProhibitedFruitSpawnSlots(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(prohibited_fruit_spawn_slots=TunableSet(description="""
                The list of slots that are prohibited from spawning fruit if the plant is on
                the plant container object.
                """, tunable=TunableStringHash32(description="""
                    The hashed name of the slot.
                    """, default='_ctnm_spawn_1')))

class GardeningPlantComponent(_GardeningBasePlantComponent, component_name=objects.components.types.GARDENING_COMPONENT, persistence_key=protocols.PersistenceMaster.PersistableData.GardeningComponent):
    FACTORY_TUNABLES = {'shoot_definition': TunableReference(description="""
            The object definition to use when creating Shoot objects for the
            splicing system.
            """, manager=services.definition_manager()), 'prohibited_fruit_spawn_slot_data': TunableTuple(description="""
            The Plant's Prohibited Fruit Spawn Slot Data for when the plant is slotted
            into a plant container object that results in a model change that has fewer
            spawn slots.
            """, medium_pot_data=TunableProhibitedFruitSpawnSlots(), vertical_garden_data=TunableProhibitedFruitSpawnSlots())}

    def on_add(self, *args, **kwargs) -> 'None':
        animal_service = services.animal_service()
        if animal_service is not None:
            animal_service.add_weed_eligible_plant(self.owner)
        self.owner.register_for_on_model_changed_callback(self._on_model_changed)
        return super().on_add(*args, **kwargs)

    def on_remove(self, *args, **kwargs) -> 'None':
        animal_service = services.animal_service()
        if animal_service is not None:
            animal_service.remove_weed_eligible_plant(self.owner)
        self.owner.unregister_for_on_model_changed_callback(self._on_model_changed)
        super().on_remove(*args, **kwargs)

    def on_finalize_load(self):
        super().on_finalize_load()
        self._refresh_fruit_states()

    def on_location_changed(self, old_location):
        super().on_location_changed(old_location)
        zone = services.current_zone()
        if not zone.is_zone_loading:
            self._refresh_prohibited_spawn_slots()

    def _on_model_changed(self, owner:'GameObject', old_model_key:'sims4.resources.Key', new_model_key:'sims4.resources.Key') -> 'None':
        for fruit in self.owner.children:
            slot = fruit.parent_slot.slot_name_hash
            if self.owner.has_slot(slot):
                fruit.set_parent(self.owner, joint_name_or_hash=slot)

    def _refresh_prohibited_spawn_slots(self) -> 'None':
        plant = self.owner
        plant_parent = plant.parent
        fruits = tuple(self.owner.children)
        destroyed_fruit = False
        for fruit in fruits:
            gardening_component = fruit.get_component(types.GARDENING_COMPONENT)
            if gardening_component is None:
                continue
            if self.is_prohibited_spawn_slot(fruit.location.slot_hash, plant_parent):
                fruit.destroy()
                destroyed_fruit = True
        if destroyed_fruit or not fruits:
            return
        empty_slot_count = 0
        for runtime_slot in plant.get_runtime_slots_gen():
            if runtime_slot.empty and not self.is_prohibited_spawn_slot(runtime_slot.slot_name_hash, plant_parent):
                empty_slot_count += 1
        plant.force_spawn_object(spawn_type=SpawnerType.SLOT, ignore_firemeter=True, create_slot_obj_count=empty_slot_count)

    def _refresh_fruit_states(self):
        for fruit_state in GardeningTuning.FRUIT_STATES:
            if self.owner.has_state(fruit_state):
                fruit_state_value = self.owner.get_state(fruit_state)
                self._on_fruit_support_state_changed(fruit_state, None, fruit_state_value)

    def _on_fruit_fall_to_ground(self, fruit):
        plant = self.owner
        if fruit.parent is not plant:
            return False
        if not plant.is_on_active_lot():
            return False
        starting_location = placement.create_starting_location(position=plant.position, routing_surface=plant.routing_surface)
        fgl_context = placement.create_fgl_context_for_object(starting_location, fruit, ignored_object_ids=(fruit.id,))
        (position, orientation, _) = fgl_context.find_good_location()
        if position is None or orientation is None:
            return False
        fruit.move_to(parent=None, translation=position, orientation=orientation, routing_surface=plant.routing_surface)
        owner = plant.get_household_owner_id()
        if owner is not None:
            fruit.set_household_owner_id(owner)
        decay_commodity = GardeningTuning.FRUIT_DECAY_COMMODITY
        fruit.set_stat_value(decay_commodity, GardeningTuning.FRUIT_DECAY_COMMODITY_DROPPED_VALUE)
        return True

    def _on_fruit_support_state_changed(self, state, old_value, new_value):
        if state not in GardeningTuning.FRUIT_STATES:
            return
        fruit_state_data = GardeningTuning.FRUIT_STATES[state]
        if new_value in fruit_state_data.states:
            return
        objs_to_destroy = []
        fruit_state_behavior = fruit_state_data.behavior
        for fruit in tuple(self.owner.children):
            gardening_component = fruit.get_component(types.GARDENING_COMPONENT)
            if gardening_component is None:
                continue
            if not gardening_component.is_on_tree:
                continue
            if fruit_state_behavior is not None and random.random() < fruit_state_behavior and self._on_fruit_fall_to_ground(fruit):
                gardening_component.update_hovertip()
            else:
                objs_to_destroy.append(fruit)
        if objs_to_destroy:
            services.get_reset_and_delete_service().trigger_batch_destroy(objs_to_destroy)

    def on_state_changed(self, state, old_value, new_value, from_init):
        self._on_fruit_support_state_changed(state, old_value, new_value)
        super().on_state_changed(state, old_value, new_value, from_init)

    def is_prohibited_spawn_slot(self, slot:'string', plant_parent:'GameObject') -> 'bool':
        if plant_parent is None:
            return False
        is_in_vertical_garden = GardeningTuning.is_slotted_in_vertical_garden(self.owner)
        is_in_medium_pot = GardeningTuning.is_slotted_in_medium_pot(self.owner)
        if not is_in_vertical_garden and not is_in_medium_pot:
            return False
        if is_in_vertical_garden and slot in self.vertical_garden_prohibited_spawn_slots:
            return True
        elif is_in_medium_pot and slot in self.medium_pot_prohibited_spawn_slots:
            return True
        return False

    def add_fruit(self, fruit, sprouted_from=False):
        gardening_component = fruit.get_component(types.GARDENING_COMPONENT)
        if sprouted_from:
            state = GardeningTuning.INHERITED_STATE
            state_value = fruit.get_state(state)
            self.owner.set_state(state, state_value)
        else:
            splicing_recipies = self.root_stock_gardening_tuning.splicing_recipies
            if gardening_component.root_stock.main_spawner in splicing_recipies:
                new_fruit = splicing_recipies[gardening_component.root_stock.main_spawner]
                self._add_spawner(new_fruit)
        if gardening_component.is_shoot:
            self._add_spawner(gardening_component.root_stock.main_spawner)
        else:
            self._add_spawner(fruit.definition)
        self.update_hovertip()

    def create_shoot(self):
        root_stock = self._get_root_stock()
        if root_stock is None:
            return
        shoot = self.root_stock.create_spawned_object(self.owner, self.shoot_definition)
        gardening_component = shoot.get_component(types.GARDENING_COMPONENT)
        gardening_component.fruit_spawner_data = root_stock
        gardening_component._fruit_spawners.append(root_stock)
        gardening_component.update_hovertip()
        return shoot

    def _get_root_stock(self):
        if self.root_stock is None:
            for spawn_obj_def in self.owner.slot_spawner_definitions():
                self._add_spawner(spawn_obj_def[0])
        return self.root_stock

    def can_splice_with(self, shoot:'GameObject') -> 'bool':
        gardening_component = shoot.get_component(types.GARDENING_COMPONENT)
        if gardening_component is not None:
            return gardening_component.is_shoot
        return False

    @componentmethod_with_fallback(lambda : None)
    def get_notebook_information(self, reference_notebook_entry, notebook_sub_entries):
        root_stock = self._get_root_stock()
        if root_stock is None:
            return ()
        fruit_definition = root_stock.main_spawner
        notebook_entry = reference_notebook_entry(fruit_definition.id)
        return (notebook_entry,)

    @property
    def vertical_garden_prohibited_spawn_slots(self) -> 'List[str]':
        return self.prohibited_fruit_spawn_slot_data.vertical_garden_data.prohibited_fruit_spawn_slots

    @property
    def medium_pot_prohibited_spawn_slots(self) -> 'List[str]':
        return self.prohibited_fruit_spawn_slot_data.medium_pot_data.prohibited_fruit_spawn_slots

