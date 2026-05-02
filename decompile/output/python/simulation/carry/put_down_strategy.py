# Decompiled with unpyc3
from objects.components.inventory_enums import InventoryType
from sims.sim_info_types import Species
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable, Tunable, TunableList, TunableReference, TunableMapping, TunableEnumEntry, AutoFactoryInit, HasTunableSingletonFactory, TunableVariant, TunableRange
from singletons import DEFAULT
import services
import sims4.resources

class PutDownStrategyOverride(HasTunableSingletonFactory, AutoFactoryInit):

    class _TunablePutDownOverrideVariant(TunableVariant):

        def __init__(self, *args, **kwargs):
            super().__init__(*args, cost_override=TunableRange(description="""
                    A cost multiplier to apply to the generic cost. A multiplier
                    that's less than 1 makes the choice more optimal, while a
                    multiplier greater than 1 makes the choice less optimal.
                    """, tunable_type=float, minimum=0, default=1), locked_args={'dont_override': DEFAULT, 'disallow': None, 'heavily_discouraged': 100}, default='dont_override', **kwargs)

    FACTORY_TUNABLES = {'slot_cost_override': _TunablePutDownOverrideVariant(), 'object_inventory_cost_override': _TunablePutDownOverrideVariant()}

class PutDownStrategy(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.STRATEGY)):
    INSTANCE_TUNABLES = {'preferred_slot_cost': OptionalTunable(enabled_by_default=True, tunable=Tunable(description="""
                Base cost for a slot that this object prefers.
                """, tunable_type=float, default=0)), 'normal_slot_cost': OptionalTunable(enabled_by_default=True, tunable=Tunable(description="""
                Base score for a slot that this object does not prefer.
                """, tunable_type=float, default=1)), 'object_inventory_cost': OptionalTunable(enabled_by_default=True, tunable=Tunable(description="""
                Base cost for a sim putting the object in a valid object
                inventory.
                """, tunable_type=float, default=5)), 'floor_cost': OptionalTunable(enabled_by_default=True, tunable=Tunable(description="""
                The base cost used to compare putting an object on the ground
                with other options.
                """, tunable_type=float, default=15)), 'inventory_cost': OptionalTunable(enabled_by_default=True, tunable=Tunable(description="""
                Cost for how likely a sim puts the object in their inventory
                instead of putting it down.
                """, tunable_type=float, default=20)), 'affordances': TunableList(description="""
            A list of interactions that should be considered to be an
            alternative to putting the object down.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))), 'put_down_on_terrain_facing_sim': Tunable(description="""
            If true, the object will face the Sim when placing it on terrain.
            Guitars and violins will enable this so they don't pop 180 degrees
            after the Sim puts it down.
            """, tunable_type=bool, default=False), 'ideal_slot_type_set': OptionalTunable(tunable=TunableReference(description="""
                If specified, this set of slots will have the cost specified in
                the 'preferred_slot_cost' field in put_down_tuning.
                
                This allows us to tell Sims to weight specific slot types higher
                than others when considering where to put down this object.
                """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE_SET))), 'putdown_near_carry_cancellation_target': Tunable(description="""
            If true, the object will be put down near the carry cancellation target.
            For example, if we run \"take a shower\" interaction while holding an object,
            by default we put down the object near the carrier sim, but if this tuning
            is true, we will put the object near the shower stall. 
            """, tunable_type=bool, default=False), 'inventory_type_costs': TunableMapping(description="""
            Preferences for which inventory type to put this item down in.
            Can apply to sim or object inventories.
            Does not affect slot or world costs.
            
            Additive with other costs. Inventory costs may be positive
            (prefer this object less) or negative (prefer this object more).
            """, key_type=InventoryType, value_type=float)}

class TunablePutDownStrategySpeciesMapping(TunableMapping):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, key_type=TunableEnumEntry(description="""
                The Sim's species.
                """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STRATEGY), class_restrictions=('PutDownStrategy',)), **kwargs)

