# Decompiled with unpyc3
from bucks.bucks_enums import BucksType
from display_snippet_tuning import DisplaySnippet
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableEnumEntry, Tunable
import sims4.log
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType, GroupNames
logger = sims4.log.Logger('CurrencyBuck', default_owner='rrodgers')

class CurrencyBuck(DisplaySnippet):
    INSTANCE_TUNABLES = {'buck_type': TunableEnumEntry(description="""
            The buck type for this currency.
            """, tunable_type=BucksType, default=BucksType.INVALID, export_modes=ExportModes.ClientBinary, binary_type=EnumBinaryExportType.EnumUint32), 'value_string': TunableLocalizedString(description="""
            A string like \"{0.Money}\" that will be used in UI to display a
            value of this currency.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'gain_string': TunableLocalizedString(description="""
            A string like \"++{0.Money}\" that will be used in UI to display an
            increase in this currency.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'lose_string': TunableLocalizedString(description="""
            A string like \"--{0.Money}\" that will be used in UI to display a
            decrease in this currency.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'flyaway_gain_audio': Tunable(description="""
            Audio to use for the flyaway for this currency if currency is 
            gained.
            """, tunable_type=str, default='', allow_empty=True, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'flyaway_loss_audio': Tunable(description="""
            Audio to use for the flyaway for this currency if currency is 
            lost.
            """, tunable_type=str, default='', allow_empty=True, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary)}

