# Decompiled with unpyc3
from sims.aging.aging_data import AgingData
from sims.sim_info_types import Species
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, Tunable, TunableSimMinute
from sims4.tuning.tunable_base import EnumBinaryExportType
from sims.aging.aging_enums import AgeSpeeds

class AgingTuning:
    AGING_DATA = TunableMapping(description="""
        On a per-species level, define all age-related data.
        """, key_type=TunableEnumEntry(description="""
            The species this aging data applies to.
            """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,), binary_type=EnumBinaryExportType.EnumUint32), value_type=AgingData.TunableFactory(), tuple_name='AgingDataMapping')
    AGING_SAVE_LOCK_TOOLTIP = TunableLocalizedStringFactory(description="""
        The tooltip to show in situations where save-lock during Age Up is
        necessary, i.e. when babies or non-NPC Sims age up.
        
        This tooltip is provided one token: the Sim that is aging up.
        """)
    AGE_SPEED_SETTING = TunableEnumEntry(description="""
        The speed at which all Sims (human, cat, dog, fox) age. Specific values tuned on aging_transition.
        """, tunable_type=AgeSpeeds, default=AgeSpeeds.NORMAL)
    AGE_PROGRESS_UPDATE_TIME = Tunable(description="""
        The update rate, in Sim Days, of age progression in the UI.
        """, tunable_type=float, default=0.2)
    AGE_SUPPRESSION_ALARM_TIME = TunableSimMinute(description="""
        Amount of time in sim seconds to suppress aging.
        """, default=5, minimum=1)

    @classmethod
    def get_aging_data(cls, species):
        return cls.AGING_DATA[species]

    @classmethod
    def get_age_speed(cls):
        return cls.AGE_SPEED_SETTING

