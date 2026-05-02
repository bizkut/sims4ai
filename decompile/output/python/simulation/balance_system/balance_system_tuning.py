# Decompiled with unpyc3
import services
import sims4
from sims4.localization import TunableLocalizedStringFactory
from sims4.resources import CompoundTypes
from sims4.tuning.tunable import TunableReference, TunableList, TunableTuple, TunablePackSafeReference, Tunable, TunableResourceKey, TunablePackSafeResourceKey
from sims4.tuning.tunable_base import ExportModes

class BalanceSystemTuning:
    BALANCE_SYSTEM_COMMODITY = TunablePackSafeReference(description="""
        The commodity that tracks the current Balance System value for a given actor.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), export_modes=ExportModes.ClientBinary)
    BALANCE_MAX_VALUE = Tunable(description="""
        The maximum value in which the Balance System Commodity is in the Balance state.
        This should the the same as the maximum value of the Balance System Commodity.
        """, tunable_type=float, default=100, export_modes=ExportModes.ClientBinary)
    BALANCE_MIN_VALUE = Tunable(description="""
        The minimum value in which the Balance System Commodity is in the Balance state.
        """, tunable_type=float, default=50, export_modes=ExportModes.ClientBinary)
    MINOR_IMBALANCE_MIN_VALUE = Tunable(description="""
        The minimum value in which the Balance System Commodity is in the Minor Imbalance state.
        """, tunable_type=float, default=-50, export_modes=ExportModes.ClientBinary)
    MAJOR_IMBALANCE_MIN_VALUE = Tunable(description="""
        The minimum value in which the Balance System Commodity is in the Major Imbalance state.
        This should the the same as the minimum value of the Balance System Commodity.
        """, tunable_type=float, default=-100, export_modes=ExportModes.ClientBinary)
    VISIBILITY_UI_DESCRIPTIONS = TunableList(description="""
        The possible descriptions in the visibility UI for the Balance System.
        Descriptions are set when their associated buff is added to the actor.
        If the buff is later removed from the actor without another Balance
        System buff on the actor, the description will be set based on the
        current state of the Balance System Commodity.
        """, tunable=TunableTuple(buff_reference=TunableReference(description="""
                The buff associated with this description.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True, export_modes=ExportModes.ClientBinary), buff_description=TunableLocalizedStringFactory(description="""
                The description to show in the UI.
                """, export_modes=ExportModes.ClientBinary), export_class_name='TunableVisibilityUIDescription'), export_modes=ExportModes.ClientBinary)

