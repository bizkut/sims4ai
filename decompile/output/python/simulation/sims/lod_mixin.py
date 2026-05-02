# Decompiled with unpyc3
from sims.sim_info_lod import SimInfoLODLevel
from sims4.tuning.tunable import TunableEnumEntry

class HasTunableLodMixin:
    INSTANCE_TUNABLES = {'min_lod_value': TunableEnumEntry(description="""
            The minimum Sim info LOD necessary for this information to persist
            on the sim info. e.g. A statistic tuned to FULL will not persist on
            sims that are lower than FULL. LOD order, high to low, is FULL, INTERACTED,
            BASE, BACKGROUND, MINIMUM.
            """, tunable_type=SimInfoLODLevel, default=SimInfoLODLevel.BACKGROUND)}

