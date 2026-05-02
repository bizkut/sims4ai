# Decompiled with unpyc3
import services
import sims4
from event_testing.tests import TunableTestSet
from filters.tunable import TunableSimFilter
from sims.bills_enums import AdditionalBillSource
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableTuple, TunableList, TunableRange, TunableReference, TunablePackSafeReference, TunableEnumEntry, TunablePercent
from sims4.tuning.tunable_base import ExportModes
from tunable_multiplier import TunableMultiplier
from tunable_time import TunableTimeOfDay, TunableTimeSpan
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet

class MultiUnitEventType(DynamicEnum):
    INVALID = 0

class MultiUnitTuning:
    DEFAULT_SIGNED_LEASE_LENGTH = TunableRange(description="""
        Default length of a unit's lease. 
        """, tunable_type=int, default=7, minimum=1, export_modes=ExportModes.ClientBinary)
    MAX_RENT = TunableTuple(description="""
        Properties used to calculate max rent for rental unit business.
        """, simolean_cost_per_tile=TunableRange(description="""
            The value used to calculated the maximum rental cost of the unit given tile amount.
            e.x. A 500-tile unit with 2 simolean_cost_per_tile will result in a 1000 simolean cost for unit.
            """, tunable_type=int, default=1, minimum=1), cost_modifiers=TunableMultiplier.TunableFactory(description="""
            The max rent modification multiplier.
            """), min_tile_count=TunableRange(description="""
            The minimum tile count of a rental unit. This amount should be above zero to avoid 0 max rent for a unit.
            """, tunable_type=int, default=1, minimum=1), initial_rent_percentage=TunablePercent(description="""\"
            The percentage of the max rent that the initial rent will be set to. 
            """, default=50))
    TAXES_PER_UNIT = TunableRange(description="""
        Amount of tax to pay per unit 
        """, tunable_type=int, default=100, minimum=0, export_modes=ExportModes.ClientBinary)
    TAXES_PER_UNIT_BILL_SOURCE = TunableEnumEntry(description="""
            The bill_source tied to the Taxes Per Rental Unit.
            This is used to identify which group to place the total taxes per unit into
            in the additional_bill_costs list""", tunable_type=AdditionalBillSource, default=AdditionalBillSource.Miscellaneous)
    ON_RENT_INCREASE_LOOT = TunableList(description="""
        A list of loots that will be applied when a rent increase happens to a occupied rental unit.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))
    GRACE_PERIOD = TunableTuple(description="""
        Grace period tuning        
        """, starting_time=TunableTimeOfDay(description="""
            Time at which the grace period starts on the day after the lease ends.  To be used to disable penalties
            when adjusting lease terms.
            """), duration=TunableTimeSpan(description="""
            How long the grace period lasts.
            """, default_days=1))
    TIME_BETWEEN_FILL_VACANCY_DATA_REFRESH = TunableTimeSpan(description="""
        The amount of time, in sim hours, between Fill Vacancy panel data refreshes.
        """, default_hours=12)
    NO_TENANT_LEFT_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        Notification that triggers when there are no tenants left in the tenant household.
        """)

class PropertyOwnerTuning:
    NPC_PROPERTY_OWNER_FILTER = TunablePackSafeReference(description="""
        The Sim Filter used to find/create an npc property owner in game.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))
    PROPERTY_OWNER_REL_BIT = TunablePackSafeReference(description="""
        The rel bit to add to the property owner on rel between every member of the
        property owner hh and tenant hh.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',))
    TENANT_REL_BIT = TunablePackSafeReference(description="""
        The rel bit to add to the tenant on rel between every member of the
        property owner hh and tenant hh.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',))
    PROPERTY_OWNER_SIM_TESTS = TunableTestSet(description="""
       Tests to run before applying the property owner rel bit to property owner hh sims.
       """)
    TENANT_SIM_TESTS = TunableTestSet(description="""
        Tests to run before applying the tenant rel bit to tenant hh sims.
       """)
    TENANT_EVICTION_AFFORDANCE = TunablePackSafeReference(description="""
        Interaction to apply to a tenant to evict the tenant's household from a rental unit
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    PROPERTY_OWNER_EVICTION_LOOT = TunableList(description="""
        A list of loots that will be applied to the property owner after an eviction
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))

