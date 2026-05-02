# Decompiled with unpyc3
from autonomy.autonomy_modifier import TunableAutonomyModifier
from event_testing.tests import TunableTestSet
from objects.components.inventory_enums import InventoryType, ObjectShareability
from sims4.tuning.tunable import TunableMapping, TunableTuple, Tunable, TunableRange, OptionalTunable, TunableEnumEntry, TunableList
from statistics.tunable import CommodityDecayModifierMapping
import services
import sims4.log
logger = sims4.log.Logger('InventoryTypeTuning')

class InventoryTypeTuning:
    INVENTORY_TYPE_DATA = TunableMapping(description="""
        A mapping of Inventory Type to any static information required by the
        client to display inventory data as well information about allowances
        for each InventoryType.
        """, key_type=InventoryType, value_type=TunableTuple(description="""
            Any information required by the client to display inventory data.
            """, skip_carry_pose_allowed=Tunable(description="""
                If checked, an object tuned to be put away in this inventory
                type will be allowed to skip the carry pose.  If unchecked, it
                will not be allowed to skip the carry pose.
                """, tunable_type=bool, default=False), put_away_allowed=Tunable(description="""
                If checked, objects can be manually \"put away\" in this
                inventory type. If unchecked, objects cannot be manually \"put
                away\" in this inventory type.
                """, tunable_type=bool, default=True), shared_between_objects=TunableEnumEntry(description="""
                If shareable, this inventory will be shared between all objects
                that have it. For example, if you put an item in one fridge,
                you would be able to remove it from a different fridge on the
                lot.""", tunable_type=ObjectShareability, default=ObjectShareability.SHARED), max_inventory_size=OptionalTunable(tunable=TunableRange(description="""
                    Max number of items inventory type can have
                    """, tunable_type=int, default=sims4.math.MAX_INT32, minimum=1, maximum=sims4.math.MAX_INT32), disabled_name='unbounded', enabled_name='fixed_size')))
    GAMEPLAY_MODIFIERS = TunableMapping(description="""
        A mapping of Inventory Type to the gameplay effects they provide. If an
        inventory does not affect contained objects, it is fine to leave that
        inventory's type out of this mapping.
        """, key_type=InventoryType, value_type=TunableTuple(description="""
            Gameplay modifiers.
            """, decay_modifiers=TunableList(description='\n                ', tunable=TunableTuple(description="""
                    """, modifier_mapping=CommodityDecayModifierMapping(description="""
                        Multiply the decay rate of specific commodities by a tunable
                        integer in order to speed up or slow down decay while the
                        object is contained within this inventory. This modifier will
                        be multiplied with other modifiers on the object, if it has
                        any.
                        """), decay_modifiers_tests=TunableTestSet(description="""
                        Set of tests that must be passed to apply decay modifier.
                        """), use_sim_owner=Tunable(description="""
                        If True, use the inventory object's sim owner as the sim resolver 
                        for the decay modifier tests. If the inventory object is a nested
                        object, will keep going up until it finds a sim or no more owners
                        inventories. If it can't find a sim, it uses the GlobalResolver.
                        """, tunable_type=bool, default=False))), autonomy_modifiers=TunableList(description="""
                Objects in the inventory of this object will have these
                autonomy modifiers applied to them.
                """, tunable=TunableAutonomyModifier(description="""
                    Autonomy modifiers for objects that are placed in this
                    inventory type.
                    """, locked_args={'relationship_multipliers': None}))))

    @classmethod
    def _verify_tuning_callback(cls):
        for inventory_type in set(InventoryType) - set(cls.INVENTORY_TYPE_DATA.keys()):
            logger.error('Inventory type {} has no tuned inventory type data. This can be fixed in the tuning for objects.components.inventory_enum.tuning -> InventoryTypeTuning -> Inventory Type Data.', inventory_type.name, owner='bhill')

    @staticmethod
    def get_inventory_type_data_tuning(inventory_type):
        return InventoryTypeTuning.INVENTORY_TYPE_DATA.get(inventory_type)

    @staticmethod
    def get_gameplay_effects_tuning(inventory_type):
        return InventoryTypeTuning.GAMEPLAY_MODIFIERS.get(inventory_type)

    @staticmethod
    def is_shared_between_objects(inventory_type):
        tuning = InventoryTypeTuning.get_inventory_type_data_tuning(inventory_type)
        if tuning is None or tuning.shared_between_objects == ObjectShareability.SHARED:
            return True
        if tuning.shared_between_objects == ObjectShareability.NOT_SHARED:
            return False
        elif tuning.shared_between_objects == ObjectShareability.SHARED_IF_NOT_IN_APARTMENT:
            return not services.get_plex_service().is_zone_an_apartment(services.current_zone_id(), consider_penthouse_an_apartment=False)
        return True

    @staticmethod
    def is_put_away_allowed_on_inventory_type(inventory_type):
        tuning = InventoryTypeTuning.get_inventory_type_data_tuning(inventory_type)
        return tuning is None or tuning.put_away_allowed

    @staticmethod
    def get_max_inventory_size_for_inventory_type(inventory_type):
        tuning = InventoryTypeTuning.get_inventory_type_data_tuning(inventory_type)
        if tuning is None:
            return sims4.math.MAX_UINT32
        return tuning.max_inventory_size

