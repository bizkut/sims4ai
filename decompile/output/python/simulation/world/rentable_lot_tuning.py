# Decompiled with unpyc3
from sims4.tuning.tunable import TunableTuple, Tunable
from sims4.tuning.tunable_base import ExportModes

class RentableZoneTuning:
    PRICE_MODIFIERS = TunableTuple(description="""
        Global price modifiers for all rentable zones.
        """, add=Tunable(description="""
            Add modifier for the price to rent a lot.
            """, tunable_type=float, default=0.0), multiply=Tunable(description="""
            Multiplier for the price to rent a lot.
            """, tunable_type=float, default=1.0), export_class_name='TunablePriceModifiers', export_modes=ExportModes.All)
    GETAWAY_MODIFIERS = TunableTuple(description="""
        Global pricing modifiers for all getaway rentable zones.
        """, rent_add=Tunable(description="""
            Add modifier for the price to rent a lot.
            """, tunable_type=float, default=0.0), rent_multiply=Tunable(description="""
            Multiplier for the price to rent a lot.
            """, tunable_type=float, default=0.004), profit_add=Tunable(description="""
            Add modifier for the earnings from a lot.
            """, tunable_type=float, default=0.0), profit_multiply=Tunable(description="""
            Multiplier for the earnings from a lot.
            """, tunable_type=float, default=0.004), sim_count_multiplier=Tunable(description="""
            The profit multiplier we apply based on all participating npc sims.
            """, tunable_type=float, default=0.2), household_sim_count_multiplier=Tunable(description="""
            The cost multiplier we apply based on all participating household sims.
            """, tunable_type=float, default=0.1), npc_sim_count_multiplier=Tunable(description="""
            The cost multiplier we apply based on all participating npc sims.
            """, tunable_type=float, default=0.1), export_class_name='TunableGetawayPriceModifiers', export_modes=ExportModes.All)

