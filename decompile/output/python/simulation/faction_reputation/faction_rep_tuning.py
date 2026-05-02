# Decompiled with unpyc3
from sims4.tuning.tunable import TunablePackSafeReference, TunableColor
from sims4.tuning.tunable_base import ExportModes
import services
import sims4.resources

class FactionRepModuleTuning:
    FIRST_ORDER_REPUTATION = TunablePackSafeReference(description="""
        Ranked statistic for first order reputation.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=ExportModes.All)
    RESISTANCE_REPUTATION = TunablePackSafeReference(description="""
        Ranked statistic for resistance reputation.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=ExportModes.All)
    SCOUNDREL_REPUTATION = TunablePackSafeReference(description="""
        Ranked statistic for scoundrel reputation.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=ExportModes.All)

