# Decompiled with unpyc3
from sims4.tuning.tunable import TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes
import services
import sims4.resources

class ReputationTunables:
    REPUTATION_RANKED_STATISTIC = TunablePackSafeReference(description="""
        The ranked statistic that is to be used for tracking reputation progress.
        
        This should not need to be tuned at all. If you think you need to tune
        this please speak with a GPE before doing so.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=(ExportModes.ClientBinary,))

